"""
PDF Extractor — uses PyMuPDF (fitz) to extract vector paths and text from PDFs.
Returns raw geometric data per page.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF


class PDFExtractor:
    """Extract vector paths, text blocks, and raster images from a PDF page."""

    def __init__(self, pdf_path: str | Path):
        self.pdf_path = Path(pdf_path)
        self.doc = fitz.open(str(self.pdf_path))

    @property
    def page_count(self) -> int:
        return len(self.doc)

    def extract_page(self, page_index: int = 0) -> dict[str, Any]:
        """
        Extract all geometric data from a single page.
        Returns:
            {
              "page_width": float,
              "page_height": float,
              "paths": [...],       # raw vector paths
              "text_blocks": [...], # text with bounding boxes
            }
        """
        page = self.doc[page_index]
        rect = page.rect

        paths = self._extract_paths(page)
        text_blocks = self._extract_text(page)

        return {
            "page_index": page_index,
            "page_width": rect.width,
            "page_height": rect.height,
            "paths": paths,
            "text_blocks": text_blocks,
        }

    def _extract_paths(self, page: fitz.Page) -> list[dict]:
        """Extract all vector drawing paths from the page."""
        results = []
        drawings = page.get_drawings()

        for drawing in drawings:
            path_type = self._classify_path_shape(drawing)
            coords = self._get_path_coords(drawing)
            if not coords:
                continue

            results.append({
                "id": str(uuid.uuid4()),
                "path_type": path_type,  # "line" | "rect" | "curve" | "polygon"
                "coords": coords,
                "bbox": list(drawing.get("rect", [0, 0, 0, 0])),
                "stroke_width": drawing.get("width", 0),
                "stroke_color": drawing.get("color"),
                "fill_color": drawing.get("fill"),
                "is_filled": drawing.get("fill") is not None,
            })

        return results

    def _classify_path_shape(self, drawing: dict) -> str:
        items = drawing.get("items", [])
        if not items:
            return "unknown"
        types = {item[0] for item in items}
        if types == {"l"}:
            return "line"
        if types == {"re"}:
            return "rect"
        if "c" in types:
            return "curve"
        return "polygon"

    def _get_path_coords(self, drawing: dict) -> list[list[float]]:
        """Flatten all point coordinates from path items."""
        coords = []
        for item in drawing.get("items", []):
            kind = item[0]
            if kind == "l":  # line: ("l", p1, p2)
                coords.append([item[1].x, item[1].y])
                coords.append([item[2].x, item[2].y])
            elif kind == "re":  # rect: ("re", rect)
                r = item[1]
                coords.extend([
                    [r.x0, r.y0], [r.x1, r.y0],
                    [r.x1, r.y1], [r.x0, r.y1],
                ])
            elif kind == "c":  # curve: ("c", p1, p2, p3, p4)
                for pt in item[1:]:
                    coords.append([pt.x, pt.y])
            elif kind == "m":  # move: ("m", point)
                coords.append([item[1].x, item[1].y])
        return coords

    def _extract_text(self, page: fitz.Page) -> list[dict]:
        """Extract text blocks with bounding boxes."""
        results = []
        blocks = page.get_text("dict").get("blocks", [])

        for block in blocks:
            if block.get("type") != 0:  # type 0 = text
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    text = span.get("text", "").strip()
                    if not text:
                        continue
                    bbox = span.get("bbox", [0, 0, 0, 0])
                    results.append({
                        "id": str(uuid.uuid4()),
                        "text": text,
                        "bbox": list(bbox),  # [x0, y0, x1, y1]
                        "font_size": span.get("size", 0),
                        "font": span.get("font", ""),
                        "origin": list(span.get("origin", [0, 0])),
                    })

        return results

    def get_page_pixmap(self, page_index: int = 0, dpi: int = 150) -> fitz.Pixmap:
        """Rasterize a page at the given DPI."""
        page = self.doc[page_index]
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        return page.get_pixmap(matrix=mat, alpha=False)

    def close(self):
        self.doc.close()
