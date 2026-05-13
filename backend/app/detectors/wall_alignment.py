"""
Wall Alignment Detector
"""
from __future__ import annotations

import math
import uuid

from shapely.geometry import LineString
from shapely.strtree import STRtree

from app.models.schemas import (
    Discrepancy, DiscrepancyType, Severity, BBox, DrawingElement, ElementType, AnalysisConfig,
)


def _wall_centerline(el: DrawingElement) -> LineString | None:
    coords = el.coords
    if len(coords) < 2:
        return None
    return LineString(coords[:2])  # use first two unique points


def _line_length(line: LineString) -> float:
    return line.length


def _bbox_union(b1: BBox, b2: BBox) -> BBox:
    x0 = min(b1.x, b2.x)
    y0 = min(b1.y, b2.y)
    x1 = max(b1.x + b1.width, b2.x + b2.width)
    y1 = max(b1.y + b1.height, b2.y + b2.height)
    return BBox(x=x0, y=y0, width=x1 - x0, height=y1 - y0)


# PDF points to mm at 1:100 scale: 1 pt = 1/72 inch = 0.353 mm → at 1:100 → 35.3 mm per pt
_PT_TO_MM_AT_100 = (25.4 / 72) * 100  # ~35.28


def _pts_to_mm(pts: float, scale: float = 100.0) -> float:
    return pts * (25.4 / 72) * scale


def _mm_to_pts(mm: float, scale: float = 100.0) -> float:
    return mm / ((25.4 / 72) * scale)


class WallAlignmentDetector:
    def detect(
        self,
        elements_a: list[DrawingElement],
        elements_b: list[DrawingElement],
        config: AnalysisConfig,
    ) -> list[Discrepancy]:
        discrepancies: list[Discrepancy] = []
        scale = config.drawing_scale_denominator
        tol_pts = _mm_to_pts(config.wall_offset_tolerance_mm, scale)

        walls_a = [el for el in elements_a if el.element_type == ElementType.WALL]
        walls_b = [el for el in elements_b if el.element_type == ElementType.WALL]

        if not walls_a or not walls_b:
            return discrepancies

        # Build spatial index on C&S walls
        lines_b = []
        valid_b = []
        for el in walls_b:
            line = _wall_centerline(el)
            if line and not line.is_empty:
                lines_b.append(line)
                valid_b.append(el)

        if not lines_b:
            return discrepancies

        tree_b = STRtree(lines_b)

        search_radius = tol_pts * 3  # search wider than tolerance

        for el_a in walls_a:
            line_a = _wall_centerline(el_a)
            if not line_a or line_a.is_empty:
                continue

            # Find nearby walls in C&S
            buffered = line_a.buffer(search_radius)
            candidate_indices = tree_b.query(buffered)

            best_offset = float("inf")
            best_el_b = None
            best_line_b = None

            for idx in candidate_indices:
                line_b = lines_b[idx]
                offset = line_a.distance(line_b)
                if offset < best_offset:
                    best_offset = offset
                    best_el_b = valid_b[idx]
                    best_line_b = line_b

            if best_el_b is None:
                # No match found — missing wall
                d = Discrepancy(
                    id=str(uuid.uuid4()),
                    discrepancy_type=DiscrepancyType.MISSING_WALL,
                    severity=Severity.MAJOR,
                    location=el_a.bbox,
                    description=f"Wall in Architectural drawing has no corresponding wall in C&S drawing.",
                    suggested_action="Verify if this wall is non-structural and intentionally absent from C&S drawings, or add to C&S.",
                    drawing_a_element_id=el_a.id,
                )
                discrepancies.append(d)
                continue

            offset_mm = _pts_to_mm(best_offset, scale)

            if best_offset > tol_pts:
                severity = (
                    Severity.CRITICAL if offset_mm > 200
                    else Severity.MAJOR if offset_mm > 50
                    else Severity.MINOR
                )
                d = Discrepancy(
                    id=str(uuid.uuid4()),
                    discrepancy_type=DiscrepancyType.WALL_OFFSET,
                    severity=severity,
                    location=_bbox_union(el_a.bbox, best_el_b.bbox),
                    description=f"Wall offset of {offset_mm:.0f}mm detected between Architectural and C&S drawings.",
                    suggested_action=f"Check wall centreline coordinates. Offset exceeds tolerance of {config.wall_offset_tolerance_mm}mm.",
                    drawing_a_element_id=el_a.id,
                    drawing_b_element_id=best_el_b.id,
                )
                discrepancies.append(d)

            else:
                # Check length mismatch
                len_a = _line_length(line_a)
                len_b = _line_length(best_line_b)
                if len_a > 0:
                    ratio = abs(len_a - len_b) / len_a
                    if ratio > 0.10:
                        len_a_mm = _pts_to_mm(len_a, scale)
                        len_b_mm = _pts_to_mm(len_b, scale)
                        d = Discrepancy(
                            id=str(uuid.uuid4()),
                            discrepancy_type=DiscrepancyType.WALL_LENGTH_MISMATCH,
                            severity=Severity.MAJOR,
                            location=_bbox_union(el_a.bbox, best_el_b.bbox),
                            description=f"Wall length mismatch: Archi={len_a_mm:.0f}mm, C&S={len_b_mm:.0f}mm ({ratio*100:.0f}% difference).",
                            suggested_action="Verify wall extent termination points in both drawings.",
                            drawing_a_element_id=el_a.id,
                            drawing_b_element_id=best_el_b.id,
                        )
                        discrepancies.append(d)

        return discrepancies
