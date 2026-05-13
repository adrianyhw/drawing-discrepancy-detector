"""
Grid Line Checker — detects grid misalignment residual after normalization.
"""
from __future__ import annotations

import math
import uuid

from app.models.schemas import (
    Discrepancy, DiscrepancyType, Severity, BBox, DrawingElement, ElementType, AnalysisConfig,
)


def _bbox_center(bbox: BBox) -> tuple[float, float]:
    return bbox.x + bbox.width / 2, bbox.y + bbox.height / 2


def _pts_to_mm(pts: float, scale: float = 100.0) -> float:
    return pts * (25.4 / 72) * scale


class GridChecker:
    def detect(
        self,
        elements_a: list[DrawingElement],
        elements_b_transformed: list[DrawingElement],
        config: AnalysisConfig,
        residual_error_pts: float = 0.0,
    ) -> list[Discrepancy]:
        discrepancies: list[Discrepancy] = []
        scale = config.drawing_scale_denominator
        tol_mm = config.grid_alignment_tolerance_mm
        tol_pts = tol_mm / ((25.4 / 72) * scale)

        grid_a = {
            el.label: el
            for el in elements_a
            if el.element_type == ElementType.GRID_LINE and el.label
        }
        grid_b = {
            el.label: el
            for el in elements_b_transformed
            if el.element_type == ElementType.GRID_LINE and el.label
        }

        matched_labels = set(grid_a.keys()) & set(grid_b.keys())

        for label in sorted(matched_labels):
            el_a = grid_a[label]
            el_b = grid_b[label]
            cx_a, cy_a = _bbox_center(el_a.bbox)
            cx_b, cy_b = _bbox_center(el_b.bbox)
            dist = math.hypot(cx_a - cx_b, cy_a - cy_b)
            dist_mm = _pts_to_mm(dist, scale)

            if dist > tol_pts:
                severity = Severity.CRITICAL  # grid misalignment invalidates all other checks
                d = Discrepancy(
                    id=str(uuid.uuid4()),
                    discrepancy_type=DiscrepancyType.GRID_MISALIGNMENT,
                    severity=severity,
                    location=BBox(
                        x=min(el_a.bbox.x, el_b.bbox.x),
                        y=min(el_a.bbox.y, el_b.bbox.y),
                        width=max(el_a.bbox.x + el_a.bbox.width, el_b.bbox.x + el_b.bbox.width) - min(el_a.bbox.x, el_b.bbox.x),
                        height=max(el_a.bbox.y + el_a.bbox.height, el_b.bbox.y + el_b.bbox.height) - min(el_a.bbox.y, el_b.bbox.y),
                    ),
                    description=(
                        f"Grid line '{label}' is misaligned by {dist_mm:.1f}mm after normalisation. "
                        "This may affect the accuracy of all other discrepancy checks."
                    ),
                    suggested_action=(
                        "Verify grid bubble positions on both drawings. Ensure both are drawn to the same "
                        "grid reference and have not been accidentally shifted or rescaled."
                    ),
                    drawing_a_element_id=el_a.id,
                    drawing_b_element_id=el_b.id,
                )
                discrepancies.append(d)

        return discrepancies
