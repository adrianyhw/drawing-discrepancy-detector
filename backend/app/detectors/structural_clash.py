"""
Structural Clash Detector — detects columns/beams clashing with walls/openings.
"""
from __future__ import annotations

import uuid

from shapely.geometry import box, LineString, Polygon

from app.models.schemas import (
    Discrepancy, DiscrepancyType, Severity, BBox, DrawingElement, ElementType, AnalysisConfig,
)


def _bbox_to_polygon(bbox: BBox) -> Polygon:
    return box(bbox.x, bbox.y, bbox.x + bbox.width, bbox.y + bbox.height)


def _mm_to_pts(mm: float, scale: float = 100.0) -> float:
    return mm / ((25.4 / 72) * scale)


class StructuralClashDetector:
    def detect(
        self,
        elements_a: list[DrawingElement],
        elements_b: list[DrawingElement],
        config: AnalysisConfig,
    ) -> list[Discrepancy]:
        discrepancies: list[Discrepancy] = []
        scale = config.drawing_scale_denominator
        tol = _mm_to_pts(config.column_clash_tolerance_mm, scale)

        columns_b = [el for el in elements_b if el.element_type == ElementType.COLUMN]
        beams_b = [el for el in elements_b if el.element_type == ElementType.BEAM]
        walls_a = [el for el in elements_a if el.element_type == ElementType.WALL]
        openings_a = [
            el for el in elements_a
            if el.element_type in {ElementType.DOOR, ElementType.WINDOW, ElementType.PENETRATION}
        ]

        # Column vs wall clash
        wall_polys = [(el, _bbox_to_polygon(el.bbox)) for el in walls_a]

        for col in columns_b:
            col_poly = _bbox_to_polygon(col.bbox)
            col_buffered = col_poly.buffer(tol)

            inside_wall = False
            partial_clash = False

            for wall_el, wall_poly in wall_polys:
                if col_poly.within(wall_poly):
                    inside_wall = True
                    break
                overlap = col_poly.intersection(wall_poly)
                if not overlap.is_empty and overlap.area > 0:
                    partial_clash = True
                    d = Discrepancy(
                        id=str(uuid.uuid4()),
                        discrepancy_type=DiscrepancyType.STRUCTURAL_CLASH,
                        severity=Severity.CRITICAL,
                        location=col.bbox,
                        description="Column partially overlaps architectural wall — clash detected.",
                        suggested_action=(
                            "Coordinate column position with architectural wall layout. "
                            "Column should be fully within or clearly outside the wall boundary."
                        ),
                        drawing_a_element_id=wall_el.id,
                        drawing_b_element_id=col.id,
                    )
                    discrepancies.append(d)
                    break

            if not inside_wall and not partial_clash:
                # Check if column is near a wall but outside (might indicate misaligned grid)
                near_wall = any(
                    col_buffered.intersects(wp)
                    for _, wp in wall_polys
                )
                if not near_wall and walls_a:  # column is far from any wall
                    d = Discrepancy(
                        id=str(uuid.uuid4()),
                        discrepancy_type=DiscrepancyType.COLUMN_OUTSIDE_WALL,
                        severity=Severity.MAJOR,
                        location=col.bbox,
                        description="Structural column is not aligned with any architectural wall.",
                        suggested_action=(
                            "Verify column is correctly positioned. Consider if architectural drawing "
                            "is missing the corresponding wall or if grids are misaligned."
                        ),
                        drawing_b_element_id=col.id,
                    )
                    discrepancies.append(d)

        # Beam vs opening clash
        for beam in beams_b:
            if len(beam.coords) < 2:
                continue
            beam_line = LineString(beam.coords[:2])
            for opening in openings_a:
                opening_poly = _bbox_to_polygon(opening.bbox)
                if beam_line.intersects(opening_poly):
                    d = Discrepancy(
                        id=str(uuid.uuid4()),
                        discrepancy_type=DiscrepancyType.BEAM_OPENING_CLASH,
                        severity=Severity.CRITICAL,
                        location=opening.bbox,
                        description=(
                            f"Structural beam passes through architectural "
                            f"{opening.element_type.value} opening."
                        ),
                        suggested_action=(
                            "Beam routing conflicts with opening. Coordinate with structural and "
                            "architectural teams to resolve beam path or relocate opening."
                        ),
                        drawing_a_element_id=opening.id,
                        drawing_b_element_id=beam.id,
                    )
                    discrepancies.append(d)

        return discrepancies
