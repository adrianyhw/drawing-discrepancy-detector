"""
Opening Detector — finds door/window/penetration position and size mismatches.
"""
from __future__ import annotations

import math
import uuid

from shapely.geometry import Point

from app.models.schemas import (
    Discrepancy, DiscrepancyType, Severity, BBox, DrawingElement, ElementType, AnalysisConfig,
)


def _bbox_center(bbox: BBox) -> tuple[float, float]:
    return bbox.x + bbox.width / 2, bbox.y + bbox.height / 2


def _mm_to_pts(mm: float, scale: float = 100.0) -> float:
    return mm / ((25.4 / 72) * scale)


def _pts_to_mm(pts: float, scale: float = 100.0) -> float:
    return pts * (25.4 / 72) * scale


_OPENING_TYPES = {ElementType.DOOR, ElementType.WINDOW, ElementType.PENETRATION}


class OpeningDetector:
    def detect(
        self,
        elements_a: list[DrawingElement],
        elements_b: list[DrawingElement],
        config: AnalysisConfig,
    ) -> list[Discrepancy]:
        discrepancies: list[Discrepancy] = []
        scale = config.drawing_scale_denominator
        pos_tol = _mm_to_pts(config.opening_position_tolerance_mm, scale)
        size_tol_pct = config.opening_size_tolerance_pct / 100.0

        openings_a = [el for el in elements_a if el.element_type in _OPENING_TYPES]
        openings_b = [el for el in elements_b if el.element_type in _OPENING_TYPES]

        matched_b_ids: set[str] = set()

        for el_a in openings_a:
            cx_a, cy_a = _bbox_center(el_a.bbox)
            pt_a = Point(cx_a, cy_a)

            best_dist = float("inf")
            best_el_b = None

            for el_b in openings_b:
                if el_b.id in matched_b_ids:
                    continue
                cx_b, cy_b = _bbox_center(el_b.bbox)
                dist = math.hypot(cx_a - cx_b, cy_a - cy_b)
                if dist < best_dist:
                    best_dist = dist
                    best_el_b = el_b

            if best_el_b is None or best_dist > pos_tol * 3:
                severity = (
                    Severity.CRITICAL
                    if el_a.element_type == ElementType.PENETRATION
                    else Severity.MAJOR
                )
                d = Discrepancy(
                    id=str(uuid.uuid4()),
                    discrepancy_type=DiscrepancyType.MISSING_OPENING,
                    severity=severity,
                    location=el_a.bbox,
                    description=f"{el_a.element_type.value.capitalize()} in Architectural drawing is absent from C&S drawing.",
                    suggested_action="Coordinate with structural engineer to confirm penetration/opening is captured in C&S drawings.",
                    drawing_a_element_id=el_a.id,
                )
                discrepancies.append(d)
                continue

            matched_b_ids.add(best_el_b.id)

            offset_mm = _pts_to_mm(best_dist, scale)
            if best_dist > pos_tol:
                severity = Severity.MAJOR if offset_mm > 100 else Severity.MINOR
                d = Discrepancy(
                    id=str(uuid.uuid4()),
                    discrepancy_type=DiscrepancyType.OPENING_POSITION_SHIFT,
                    severity=severity,
                    location=BBox(
                        x=min(el_a.bbox.x, best_el_b.bbox.x),
                        y=min(el_a.bbox.y, best_el_b.bbox.y),
                        width=max(el_a.bbox.x + el_a.bbox.width, best_el_b.bbox.x + best_el_b.bbox.width) - min(el_a.bbox.x, best_el_b.bbox.x),
                        height=max(el_a.bbox.y + el_a.bbox.height, best_el_b.bbox.y + best_el_b.bbox.height) - min(el_a.bbox.y, best_el_b.bbox.y),
                    ),
                    description=f"{el_a.element_type.value.capitalize()} position offset of {offset_mm:.0f}mm between drawings.",
                    suggested_action=f"Check opening centreline position. Tolerance is {config.opening_position_tolerance_mm}mm.",
                    drawing_a_element_id=el_a.id,
                    drawing_b_element_id=best_el_b.id,
                )
                discrepancies.append(d)

            # Check size mismatch
            w_a, h_a = el_a.bbox.width, el_a.bbox.height
            w_b, h_b = best_el_b.bbox.width, best_el_b.bbox.height
            if w_a > 0 and h_a > 0:
                w_diff = abs(w_a - w_b) / w_a
                h_diff = abs(h_a - h_b) / h_a if h_a > 0 else 0
                if w_diff > size_tol_pct or h_diff > size_tol_pct:
                    max_diff = max(w_diff, h_diff)
                    severity = (
                        Severity.MAJOR if max_diff > 0.2 else Severity.MINOR
                    )
                    d = Discrepancy(
                        id=str(uuid.uuid4()),
                        discrepancy_type=DiscrepancyType.OPENING_SIZE_MISMATCH,
                        severity=severity,
                        location=el_a.bbox,
                        description=(
                            f"{el_a.element_type.value.capitalize()} size mismatch: "
                            f"Archi {_pts_to_mm(w_a, scale):.0f}x{_pts_to_mm(h_a, scale):.0f}mm vs "
                            f"C&S {_pts_to_mm(w_b, scale):.0f}x{_pts_to_mm(h_b, scale):.0f}mm."
                        ),
                        suggested_action="Reconcile opening dimensions between Architectural and C&S drawings.",
                        drawing_a_element_id=el_a.id,
                        drawing_b_element_id=best_el_b.id,
                    )
                    discrepancies.append(d)

        return discrepancies
