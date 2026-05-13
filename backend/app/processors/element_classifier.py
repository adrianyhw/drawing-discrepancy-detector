"""
Element Classifier — converts raw PDF paths and text into semantic construction elements.
"""
from __future__ import annotations

import math
import re
import uuid
from typing import Any

from app.models.schemas import DrawingElement, ElementType, BBox

# Regex for elevation/level markers like +3.600, -0.150, FL 450, RL 12.500
_ELEVATION_RE = re.compile(
    r"^[+-]?\d+\.?\d*$|^(?:FL|RL|GL|FFL|SSL)\s*[+-]?\d+\.?\d*$",
    re.IGNORECASE,
)
# Single char or digit grid label
_GRID_LABEL_RE = re.compile(r"^[A-Z0-9]{1,2}$")


def _bbox_from_coords(coords: list[list[float]]) -> BBox:
    if not coords:
        return BBox(x=0, y=0, width=0, height=0)
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    return BBox(x=x0, y=y0, width=max(x1 - x0, 0.1), height=max(y1 - y0, 0.1))


def _line_length(coords: list[list[float]]) -> float:
    if len(coords) < 2:
        return 0.0
    dx = coords[-1][0] - coords[0][0]
    dy = coords[-1][1] - coords[0][1]
    return math.hypot(dx, dy)


def _aspect_ratio(bbox: BBox) -> float:
    if bbox.height == 0:
        return float("inf")
    return bbox.width / bbox.height


class ElementClassifier:
    """
    Classify raw path/text data into semantic DrawingElement objects.

    Heuristics (all thresholds relative to PDF points, which are 1/72 inch):
    - Grid line: very long straight line (>300pt) + nearby single-char label
    - Wall: paired parallel lines OR long line with stroke_width > 1.5pt
    - Column: filled square/rect, aspect ratio 0.5–2.0, area within column size range
    - Beam: heavy single line connecting two column-like positions
    - Door: arc (curve) inside/near a wall gap
    - Window: 2+ parallel thin lines across a wall gap
    - Penetration: small circle or rectangle within a wall
    - Elevation marker: text matching elevation regex
    """

    # Tunable thresholds (PDF points)
    GRID_MIN_LENGTH = 300.0
    WALL_MIN_LENGTH = 20.0
    WALL_STROKE_WIDTH_THRESHOLD = 0.5
    COLUMN_MIN_AREA = 25.0
    COLUMN_MAX_AREA = 10000.0
    COLUMN_ASPECT_RATIO_MIN = 0.4
    COLUMN_ASPECT_RATIO_MAX = 2.5

    def classify(
        self,
        paths: list[dict[str, Any]],
        text_blocks: list[dict[str, Any]],
        source: str,
        page_width: float,
        page_height: float,
    ) -> list[DrawingElement]:
        elements: list[DrawingElement] = []

        # First pass: identify grid lines and elevation markers from text
        grid_labels = self._find_grid_labels(text_blocks)
        elevation_texts = self._find_elevation_texts(text_blocks)
        elements.extend(elevation_texts)

        # Second pass: classify paths
        long_lines = []
        for path in paths:
            el = self._classify_path(path, grid_labels, source, page_width, page_height)
            if el is not None:
                elements.append(el)
                if el.element_type == ElementType.GRID_LINE:
                    long_lines.append(el)

        return elements

    # ------------------------------------------------------------------
    # Text classification
    # ------------------------------------------------------------------

    def _find_grid_labels(self, text_blocks: list[dict]) -> list[dict]:
        """Return text blocks that look like grid bubble labels."""
        return [tb for tb in text_blocks if _GRID_LABEL_RE.match(tb["text"])]

    def _find_elevation_texts(self, text_blocks: list[dict]) -> list[DrawingElement]:
        elements = []
        for tb in text_blocks:
            if _ELEVATION_RE.match(tb["text"].replace(" ", "")):
                bbox_raw = tb["bbox"]
                bbox = BBox(
                    x=bbox_raw[0],
                    y=bbox_raw[1],
                    width=max(bbox_raw[2] - bbox_raw[0], 1.0),
                    height=max(bbox_raw[3] - bbox_raw[1], 1.0),
                )
                # Extract numeric value
                num_str = re.sub(r"[^0-9.+-]", "", tb["text"])
                try:
                    value = float(num_str)
                except ValueError:
                    value = None

                elements.append(DrawingElement(
                    id=str(uuid.uuid4()),
                    element_type=ElementType.ELEVATION_MARKER,
                    bbox=bbox,
                    coords=[[bbox.x, bbox.y]],
                    label=tb["text"],
                    value=value,
                    source="",
                ))
        return elements

    # ------------------------------------------------------------------
    # Path classification
    # ------------------------------------------------------------------

    def _classify_path(
        self,
        path: dict[str, Any],
        grid_labels: list[dict],
        source: str,
        page_width: float,
        page_height: float,
    ) -> DrawingElement | None:
        coords = path.get("coords", [])
        if len(coords) < 2:
            return None

        bbox = _bbox_from_coords(coords)
        path_type = path.get("path_type", "unknown")
        stroke_w = path.get("stroke_width", 0) or 0
        is_filled = path.get("is_filled", False)
        length = _line_length(coords)
        aspect = _aspect_ratio(bbox)
        area = bbox.width * bbox.height

        # --- Grid line: very long straight line ---
        if path_type == "line" and length >= self.GRID_MIN_LENGTH:
            nearby_label = self._nearest_label(bbox, grid_labels, max_dist=30.0)
            if nearby_label:
                return DrawingElement(
                    id=str(uuid.uuid4()),
                    element_type=ElementType.GRID_LINE,
                    bbox=bbox,
                    coords=coords,
                    label=nearby_label,
                    source=source,
                )

        # --- Column: filled square/rect at grid intersection ---
        if (is_filled and path_type in ("rect", "polygon")
                and self.COLUMN_MIN_AREA <= area <= self.COLUMN_MAX_AREA
                and self.COLUMN_ASPECT_RATIO_MIN <= aspect <= self.COLUMN_ASPECT_RATIO_MAX):
            return DrawingElement(
                id=str(uuid.uuid4()),
                element_type=ElementType.COLUMN,
                bbox=bbox,
                coords=coords,
                source=source,
            )

        # --- Door: curve path (arc) ---
        if path_type == "curve" and length < self.GRID_MIN_LENGTH:
            return DrawingElement(
                id=str(uuid.uuid4()),
                element_type=ElementType.DOOR,
                bbox=bbox,
                coords=coords,
                source=source,
            )

        # --- Wall: long line or thick stroke ---
        if path_type in ("line", "polygon") and length >= self.WALL_MIN_LENGTH:
            return DrawingElement(
                id=str(uuid.uuid4()),
                element_type=ElementType.WALL,
                bbox=bbox,
                coords=coords,
                source=source,
            )

        # --- Beam: heavy line (stroke width > 2) ---
        if path_type == "line" and stroke_w > 2.0 and length >= self.WALL_MIN_LENGTH:
            return DrawingElement(
                id=str(uuid.uuid4()),
                element_type=ElementType.BEAM,
                bbox=bbox,
                coords=coords,
                source=source,
            )

        # --- Window: thin rect spanning a wall ---
        if path_type == "rect" and not is_filled and aspect > 3.0:
            return DrawingElement(
                id=str(uuid.uuid4()),
                element_type=ElementType.WINDOW,
                bbox=bbox,
                coords=coords,
                source=source,
            )

        return None

    def _nearest_label(
        self, bbox: BBox, labels: list[dict], max_dist: float
    ) -> str | None:
        """Find the closest grid label text within max_dist of the bbox."""
        cx = bbox.x + bbox.width / 2
        cy = bbox.y + bbox.height / 2
        best_label = None
        best_dist = float("inf")
        for tb in labels:
            b = tb["bbox"]
            lx = (b[0] + b[2]) / 2
            ly = (b[1] + b[3]) / 2
            dist = math.hypot(cx - lx, cy - ly)
            if dist < best_dist and dist <= max_dist:
                best_dist = dist
                best_label = tb["text"]
        return best_label
