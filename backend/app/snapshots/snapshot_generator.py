"""
Snapshot Generator — crops clash areas from rasterized PDF pages.
"""
from __future__ import annotations

import io
import os
import uuid
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image, ImageDraw

from app.models.schemas import BBox


class SnapshotGenerator:
    def __init__(self, snapshots_dir: str | Path):
        self.snapshots_dir = Path(snapshots_dir)
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        pdf_path_a: str | Path,
        pdf_path_b: str | Path,
        location: BBox,
        page_index: int = 0,
        dpi: int = 150,
        padding_pct: float = 20.0,
    ) -> str:
        """
        Composite both drawings and crop the discrepancy area.
        Returns the saved snapshot filename.
        """
        img_a = self._rasterize(pdf_path_a, page_index, dpi)
        img_b = self._rasterize(pdf_path_b, page_index, dpi)

        # Resize B to match A dimensions
        if img_a.size != img_b.size:
            img_b = img_b.resize(img_a.size, Image.LANCZOS)

        # Create composite: A=blue tint, B=red tint
        composite = self._composite(img_a, img_b)

        # Scale bbox from PDF points to pixel coords
        scale_x = img_a.width / self._get_page_width(pdf_path_a, page_index)
        scale_y = img_a.height / self._get_page_height(pdf_path_a, page_index)

        x0 = location.x * scale_x
        y0 = location.y * scale_y
        x1 = (location.x + location.width) * scale_x
        y1 = (location.y + location.height) * scale_y

        # Add padding
        pad_x = (x1 - x0) * padding_pct / 100.0
        pad_y = (y1 - y0) * padding_pct / 100.0
        x0 = max(0, x0 - pad_x)
        y0 = max(0, y0 - pad_y)
        x1 = min(img_a.width, x1 + pad_x)
        y1 = min(img_a.height, y1 + pad_y)

        # Ensure minimum crop size
        if x1 - x0 < 20:
            x0 = max(0, x0 - 50)
            x1 = min(img_a.width, x1 + 50)
        if y1 - y0 < 20:
            y0 = max(0, y0 - 50)
            y1 = min(img_a.height, y1 + 50)

        cropped = composite.crop((int(x0), int(y0), int(x1), int(y1)))

        # Draw highlight rectangle
        draw = ImageDraw.Draw(cropped)
        cx = (x1 - x0) / 2
        cy = (y1 - y0) / 2
        rw = (x1 - x0) * (1 - 2 * padding_pct / 100.0 / 2) / 2
        rh = (y1 - y0) * (1 - 2 * padding_pct / 100.0 / 2) / 2
        draw.rectangle(
            [cx - rw, cy - rh, cx + rw, cy + rh],
            outline=(255, 50, 50),
            width=3,
        )

        filename = f"snapshot_{uuid.uuid4().hex[:8]}.png"
        save_path = self.snapshots_dir / filename
        cropped.save(str(save_path), "PNG")
        return filename

    def _rasterize(self, pdf_path: str | Path, page_index: int, dpi: int) -> Image.Image:
        doc = fitz.open(str(pdf_path))
        page = doc[page_index]
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        doc.close()
        return img

    def _get_page_width(self, pdf_path: str | Path, page_index: int) -> float:
        doc = fitz.open(str(pdf_path))
        w = doc[page_index].rect.width
        doc.close()
        return w

    def _get_page_height(self, pdf_path: str | Path, page_index: int) -> float:
        doc = fitz.open(str(pdf_path))
        h = doc[page_index].rect.height
        doc.close()
        return h

    def _composite(self, img_a: Image.Image, img_b: Image.Image) -> Image.Image:
        """Blend img_a (blue) and img_b (red) at 50% each."""
        a_arr = img_a.convert("RGBA")
        b_arr = img_b.convert("RGBA")

        # Tint A blue, B red
        a_tinted = self._tint(a_arr, (0, 80, 255, 180))
        b_tinted = self._tint(b_arr, (255, 60, 0, 180))

        base = Image.new("RGBA", img_a.size, (255, 255, 255, 255))
        base = Image.alpha_composite(base, a_tinted)
        base = Image.alpha_composite(base, b_tinted)
        return base.convert("RGB")

    def _tint(self, img: Image.Image, color: tuple) -> Image.Image:
        overlay = Image.new("RGBA", img.size, color)
        return Image.blend(img, overlay, alpha=0.25)
