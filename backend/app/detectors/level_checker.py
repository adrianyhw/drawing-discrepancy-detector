"""
Level / Height Checker — compares elevation markers between drawings.
"""
from __future__ import annotations

import math
import uuid

from app.models.schemas import (
    Discrepancy, DiscrepancyType, Severity, BBox, DrawingElement, ElementType, AnalysisConfig,
)


def _bbox_center(bbox: BBox) -> tuple[float, float]:
    return bbox.x + bbox.width / 2, bbox.y + bbox.height / 2


class LevelChecker:
    def detect(
        self,
        elements_a: list[DrawingElement],
        elements_b: list[DrawingElement],
        config: AnalysisConfig,
    ) -> list[Discrepancy]:
        discrepancies: list[Discrepancy] = []
        scale = config.drawing_scale_denominator
        tol_mm = config.elevation_tolerance_mm

        elevations_a = [
            el for el in elements_a
            if el.element_type == ElementType.ELEVATION_MARKER and el.value is not None
        ]
        elevations_b = [
            el for el in elements_b
            if el.element_type == ElementType.ELEVATION_MARKER and el.value is not None
        ]

        if not elevations_a or not elevations_b:
            return discrepancies

        # Spatial match: find nearest elevation marker in B for each in A
        match_radius_pts = 50.0  # search within 50 pts in drawing space

        matched_b: set[str] = set()

        for el_a in elevations_a:
            cx_a, cy_a = _bbox_center(el_a.bbox)
            best_dist = float("inf")
            best_el_b = None

            for el_b in elevations_b:
                if el_b.id in matched_b:
                    continue
                cx_b, cy_b = _bbox_center(el_b.bbox)
                dist = math.hypot(cx_a - cx_b, cy_a - cy_b)
                if dist < best_dist:
                    best_dist = dist
                    best_el_b = el_b

            if best_el_b is None or best_dist > match_radius_pts:
                continue

            matched_b.add(best_el_b.id)

            # Compare values — values may be in metres or mm depending on drawing convention
            val_a = el_a.value
            val_b = best_el_b.value

            # Detect unit: if value > 100, assume mm; else assume metres → convert to mm
            val_a_mm = val_a if abs(val_a) > 100 else val_a * 1000
            val_b_mm = val_b if abs(val_b) > 100 else val_b * 1000

            diff_mm = abs(val_a_mm - val_b_mm)

            if diff_mm > tol_mm:
                severity = (
                    Severity.CRITICAL if diff_mm > 100
                    else Severity.MAJOR if diff_mm > 25
                    else Severity.MINOR
                )
                d = Discrepancy(
                    id=str(uuid.uuid4()),
                    discrepancy_type=DiscrepancyType.ELEVATION_MISMATCH,
                    severity=severity,
                    location=BBox(
                        x=min(el_a.bbox.x, best_el_b.bbox.x),
                        y=min(el_a.bbox.y, best_el_b.bbox.y),
                        width=max(el_a.bbox.width, best_el_b.bbox.width),
                        height=max(el_a.bbox.height, best_el_b.bbox.height),
                    ),
                    description=(
                        f"Elevation mismatch: Archi={el_a.label} vs C&S={best_el_b.label} "
                        f"(difference: {diff_mm:.0f}mm)."
                    ),
                    suggested_action=(
                        f"Reconcile floor/slab level. Tolerance is {tol_mm}mm. "
                        "Check if drawings are at different revision stages."
                    ),
                    drawing_a_element_id=el_a.id,
                    drawing_b_element_id=best_el_b.id,
                )
                discrepancies.append(d)

        return discrepancies
