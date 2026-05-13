"""
Geometry Normalizer — aligns two drawings to a common coordinate space
using matched grid lines as control points.
"""
from __future__ import annotations

import math
from typing import Optional

import numpy as np

from app.models.schemas import DrawingElement, ElementType, BBox


def _bbox_center(bbox: BBox) -> tuple[float, float]:
    return bbox.x + bbox.width / 2, bbox.y + bbox.height / 2


class GeometryNormalizer:
    """
    Compute an affine transform (scale + rotation + translation) that maps
    Drawing B (C&S) coordinates into Drawing A (Archi) coordinate space.

    Strategy:
    1. Extract grid lines from both drawings.
    2. Match grid lines by label.
    3. Compute transform via least-squares from matched grid intersections.
    4. If fewer than 2 matches, fall back to bounding-box centre alignment.
    """

    def compute_transform(
        self,
        elements_a: list[DrawingElement],
        elements_b: list[DrawingElement],
        page_width_a: float,
        page_height_a: float,
        page_width_b: float,
        page_height_b: float,
    ) -> np.ndarray:
        """
        Returns a 3x3 affine matrix M such that:
            p_a ≈ M @ [x_b, y_b, 1]^T
        """
        grid_a = {el.label: el for el in elements_a if el.element_type == ElementType.GRID_LINE and el.label}
        grid_b = {el.label: el for el in elements_b if el.element_type == ElementType.GRID_LINE and el.label}

        matched_labels = set(grid_a.keys()) & set(grid_b.keys())

        if len(matched_labels) >= 2:
            src_pts = []
            dst_pts = []
            for label in sorted(matched_labels):
                cx_b, cy_b = _bbox_center(grid_b[label].bbox)
                cx_a, cy_a = _bbox_center(grid_a[label].bbox)
                src_pts.append([cx_b, cy_b])
                dst_pts.append([cx_a, cy_a])

            M = self._least_squares_affine(
                np.array(src_pts, dtype=float),
                np.array(dst_pts, dtype=float),
            )
            return M

        # Fallback: centre-to-centre translation only
        cx_a = page_width_a / 2
        cy_a = page_height_a / 2
        cx_b = page_width_b / 2
        cy_b = page_height_b / 2
        M = np.eye(3, dtype=float)
        M[0, 2] = cx_a - cx_b
        M[1, 2] = cy_a - cy_b
        return M

    def apply_transform(
        self, elements: list[DrawingElement], M: np.ndarray
    ) -> list[DrawingElement]:
        """Return new DrawingElement list with transformed coordinates."""
        transformed = []
        for el in elements:
            new_coords = self._transform_coords(el.coords, M)
            new_bbox = self._coords_to_bbox(new_coords) if new_coords else el.bbox
            transformed.append(el.model_copy(update={"coords": new_coords, "bbox": new_bbox}))
        return transformed

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _least_squares_affine(self, src: np.ndarray, dst: np.ndarray) -> np.ndarray:
        """
        Fit scale + rotation + translation (4 DOF similarity transform).
        Returns 3x3 affine matrix.
        """
        n = src.shape[0]
        # Build system A x = b for [a, b, tx, ty] where transform is:
        #   x' = a*x - b*y + tx
        #   y' = b*x + a*y + ty
        A = np.zeros((2 * n, 4))
        b_vec = np.zeros(2 * n)

        for i in range(n):
            x, y = src[i]
            A[2 * i] = [x, -y, 1, 0]
            A[2 * i + 1] = [y, x, 0, 1]
            b_vec[2 * i] = dst[i, 0]
            b_vec[2 * i + 1] = dst[i, 1]

        params, _, _, _ = np.linalg.lstsq(A, b_vec, rcond=None)
        a, b_param, tx, ty = params

        M = np.array([
            [a, -b_param, tx],
            [b_param, a, ty],
            [0, 0, 1],
        ])
        return M

    def _transform_coords(
        self, coords: list[list[float]], M: np.ndarray
    ) -> list[list[float]]:
        if not coords:
            return coords
        pts = np.array(coords, dtype=float)
        ones = np.ones((pts.shape[0], 1))
        pts_h = np.hstack([pts, ones])  # homogeneous
        transformed = (M @ pts_h.T).T
        return transformed[:, :2].tolist()

    def _coords_to_bbox(self, coords: list[list[float]]) -> BBox:
        if not coords:
            return BBox(x=0, y=0, width=1, height=1)
        xs = [c[0] for c in coords]
        ys = [c[1] for c in coords]
        x0, y0 = min(xs), min(ys)
        x1, y1 = max(xs), max(ys)
        return BBox(x=x0, y=y0, width=max(x1 - x0, 0.1), height=max(y1 - y0, 0.1))

    def compute_residual_error(
        self,
        elements_a: list[DrawingElement],
        elements_b_transformed: list[DrawingElement],
    ) -> float:
        """
        Compute mean grid-line centre offset after transformation.
        Used to detect grid misalignment discrepancies.
        """
        grid_a = {el.label: el for el in elements_a if el.element_type == ElementType.GRID_LINE and el.label}
        grid_b = {el.label: el for el in elements_b_transformed if el.element_type == ElementType.GRID_LINE and el.label}
        matched = set(grid_a.keys()) & set(grid_b.keys())
        if not matched:
            return 0.0

        errors = []
        for label in matched:
            cx_a, cy_a = _bbox_center(grid_a[label].bbox)
            cx_b, cy_b = _bbox_center(grid_b[label].bbox)
            errors.append(math.hypot(cx_a - cx_b, cy_a - cy_b))

        return float(np.mean(errors)) if errors else 0.0
