"""
Discrepancy Engine — orchestrates the full analysis pipeline.
"""
from __future__ import annotations

import asyncio
import uuid
from pathlib import Path
from typing import Any

from app.models.schemas import (
    AnalysisConfig, AnalysisResult, Discrepancy, DrawingElement,
)
from app.processors.pdf_extractor import PDFExtractor
from app.processors.element_classifier import ElementClassifier
from app.processors.geometry_normalizer import GeometryNormalizer
from app.detectors.wall_alignment import WallAlignmentDetector
from app.detectors.opening_detector import OpeningDetector
from app.detectors.structural_clash import StructuralClashDetector
from app.detectors.level_checker import LevelChecker
from app.detectors.grid_checker import GridChecker
from app.snapshots.snapshot_generator import SnapshotGenerator


class DiscrepancyEngine:
    def __init__(self, snapshots_dir: str | Path):
        self.snapshots_dir = Path(snapshots_dir)
        self.classifier = ElementClassifier()
        self.normalizer = GeometryNormalizer()
        self.wall_detector = WallAlignmentDetector()
        self.opening_detector = OpeningDetector()
        self.structural_detector = StructuralClashDetector()
        self.level_detector = LevelChecker()
        self.grid_detector = GridChecker()
        self.snapshot_gen = SnapshotGenerator(snapshots_dir)

    async def analyze(
        self,
        pdf_path_a: Path,
        pdf_path_b: Path,
        config: AnalysisConfig,
    ) -> AnalysisResult:
        job_id = str(uuid.uuid4())

        try:
            # Run extraction in thread pool (CPU-bound)
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                self._run_sync,
                pdf_path_a,
                pdf_path_b,
                config,
                job_id,
            )
            return result

        except Exception as exc:
            return AnalysisResult(
                job_id=job_id,
                status="error",
                error_message=str(exc),
            )

    def _run_sync(
        self,
        pdf_path_a: Path,
        pdf_path_b: Path,
        config: AnalysisConfig,
        job_id: str,
    ) -> AnalysisResult:
        # 1. Extract PDF content
        extractor_a = PDFExtractor(pdf_path_a)
        extractor_b = PDFExtractor(pdf_path_b)

        page_data_a = extractor_a.extract_page(0)
        page_data_b = extractor_b.extract_page(0)

        page_count_a = extractor_a.page_count
        page_count_b = extractor_b.page_count

        extractor_a.close()
        extractor_b.close()

        # 2. Classify elements
        elements_a = self.classifier.classify(
            paths=page_data_a["paths"],
            text_blocks=page_data_a["text_blocks"],
            source="archi",
            page_width=page_data_a["page_width"],
            page_height=page_data_a["page_height"],
        )
        for el in elements_a:
            el.source = "archi"

        elements_b_raw = self.classifier.classify(
            paths=page_data_b["paths"],
            text_blocks=page_data_b["text_blocks"],
            source="cs",
            page_width=page_data_b["page_width"],
            page_height=page_data_b["page_height"],
        )
        for el in elements_b_raw:
            el.source = "cs"

        # 3. Normalize geometry (align B to A coordinate space)
        transform = self.normalizer.compute_transform(
            elements_a=elements_a,
            elements_b=elements_b_raw,
            page_width_a=page_data_a["page_width"],
            page_height_a=page_data_a["page_height"],
            page_width_b=page_data_b["page_width"],
            page_height_b=page_data_b["page_height"],
        )
        elements_b = self.normalizer.apply_transform(elements_b_raw, transform)

        residual_error = self.normalizer.compute_residual_error(elements_a, elements_b)

        # 4. Run all detectors
        all_discrepancies: list[Discrepancy] = []

        grid_discs = self.grid_detector.detect(
            elements_a, elements_b, config, residual_error
        )
        all_discrepancies.extend(grid_discs)

        wall_discs = self.wall_detector.detect(elements_a, elements_b, config)
        all_discrepancies.extend(wall_discs)

        opening_discs = self.opening_detector.detect(elements_a, elements_b, config)
        all_discrepancies.extend(opening_discs)

        structural_discs = self.structural_detector.detect(elements_a, elements_b, config)
        all_discrepancies.extend(structural_discs)

        level_discs = self.level_detector.detect(elements_a, elements_b, config)
        all_discrepancies.extend(level_discs)

        # 5. Generate snapshots
        for disc in all_discrepancies:
            try:
                filename = self.snapshot_gen.generate(
                    pdf_path_a=pdf_path_a,
                    pdf_path_b=pdf_path_b,
                    location=disc.location,
                    page_index=0,
                    dpi=config.snapshot_dpi,
                    padding_pct=config.snapshot_padding_pct,
                )
                disc.snapshot_filename = filename
            except Exception:
                pass  # snapshot generation is non-critical

        # 6. Sort by severity
        severity_order = {"Critical": 0, "Major": 1, "Minor": 2}
        all_discrepancies.sort(key=lambda d: severity_order.get(d.severity, 3))

        return AnalysisResult(
            job_id=job_id,
            status="done",
            page_count_archi=page_count_a,
            page_count_cs=page_count_b,
            discrepancies=all_discrepancies,
            elements_archi=elements_a,
            elements_cs=elements_b,
            config=config.model_dump(),
        )
