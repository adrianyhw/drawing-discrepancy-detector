"""
API Routes
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Optional

import aiofiles
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.engine.discrepancy_engine import DiscrepancyEngine
from app.models.schemas import (
    AnalysisConfig, AnalysisResult, UpdateDiscrepancyRequest,
)

router = APIRouter(prefix="/api")

UPLOAD_DIR = Path("uploads")
SNAPSHOTS_DIR = Path("snapshots")
UPLOAD_DIR.mkdir(exist_ok=True)
SNAPSHOTS_DIR.mkdir(exist_ok=True)

engine = DiscrepancyEngine(snapshots_dir=SNAPSHOTS_DIR)

# In-memory job store (use Redis/DB in production)
_jobs: dict[str, AnalysisResult] = {}


@router.post("/analyze")
async def analyze_drawings(
    archi_pdf: UploadFile = File(..., description="Architectural drawing PDF"),
    cs_pdf: UploadFile = File(..., description="Civil & Structural drawing PDF"),
    config_json: Optional[str] = Form(default=None),
):
    """Upload two PDFs and trigger discrepancy analysis."""
    if not archi_pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "archi_pdf must be a PDF file")
    if not cs_pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "cs_pdf must be a PDF file")

    job_id = uuid.uuid4().hex

    # Save uploaded files
    path_a = UPLOAD_DIR / f"{job_id}_archi.pdf"
    path_b = UPLOAD_DIR / f"{job_id}_cs.pdf"

    async with aiofiles.open(path_a, "wb") as f:
        await f.write(await archi_pdf.read())
    async with aiofiles.open(path_b, "wb") as f:
        await f.write(await cs_pdf.read())

    # Parse config
    config = AnalysisConfig()
    if config_json:
        try:
            config_data = json.loads(config_json)
            config = AnalysisConfig(**config_data)
        except Exception:
            pass  # use defaults

    # Store placeholder job
    _jobs[job_id] = AnalysisResult(job_id=job_id, status="processing")

    # Run analysis (async background)
    result = await engine.analyze(path_a, path_b, config)
    result.job_id = job_id
    _jobs[job_id] = result

    return {"job_id": job_id, "status": result.status}


@router.get("/jobs/{job_id}")
async def get_job_status(job_id: str):
    """Poll job status."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return {
        "job_id": job.job_id,
        "status": job.status,
        "page_count_archi": job.page_count_archi,
        "page_count_cs": job.page_count_cs,
        "error_message": job.error_message,
        "discrepancy_count": len(job.discrepancies),
    }


@router.get("/jobs/{job_id}/discrepancies")
async def get_discrepancies(job_id: str):
    """Return full discrepancy list for a job."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job.status != "done":
        raise HTTPException(409, f"Job status is '{job.status}', not 'done'")
    return {
        "job_id": job_id,
        "discrepancies": [d.model_dump() for d in job.discrepancies],
        "elements_archi": [e.model_dump() for e in job.elements_archi],
        "elements_cs": [e.model_dump() for e in job.elements_cs],
        "config": job.config,
    }


@router.patch("/discrepancies/{job_id}/{disc_id}")
async def update_discrepancy(
    job_id: str, disc_id: str, body: UpdateDiscrepancyRequest
):
    """Mark a discrepancy as false positive or add an annotation."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    for disc in job.discrepancies:
        if disc.id == disc_id:
            if body.is_false_positive is not None:
                disc.is_false_positive = body.is_false_positive
            if body.annotation is not None:
                disc.annotation = body.annotation
            return disc.model_dump()
    raise HTTPException(404, "Discrepancy not found")


@router.get("/snapshots/{filename}")
async def get_snapshot(filename: str):
    """Serve a clash snapshot PNG."""
    path = SNAPSHOTS_DIR / filename
    if not path.exists():
        raise HTTPException(404, "Snapshot not found")
    return FileResponse(str(path), media_type="image/png")


@router.get("/jobs/{job_id}/report")
async def export_report(job_id: str):
    """Export structured JSON report."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job.model_dump()
