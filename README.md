# Drawing Discrepancy Detector

A web-based engine for detecting clashes and inconsistencies between Architectural and Civil & Structural (C&S) construction drawings.

## Features

- Upload PDF drawings (Architectural + C&S) via drag-and-drop
- Automatic PDF vector path extraction using PyMuPDF
- Geometric alignment via grid-line-based affine transform
- Five detection algorithms:
  - Wall alignment & length mismatch
  - Opening position/size discrepancies
  - Structural clashes (column/beam vs walls/openings)
  - Elevation/level mismatches
  - Grid line misalignment
- Visual overlay canvas (Overlay / Side-by-Side / Single discipline)
- Discrepancy pins on canvas linked to report cards
- Snapshot crops of each clash area
- False-positive marking and annotation
- Export to JSON or CSV

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TypeScript + Vite + Tailwind CSS |
| Canvas | pdf.js (rendering) + Konva.js (overlays) |
| State | Zustand |
| Backend | Python 3.11 + FastAPI + uvicorn |
| PDF Extraction | PyMuPDF (fitz) |
| Geometry | Shapely + NumPy + SciPy |
| Snapshots | Pillow |
| Container | Docker + Docker Compose |

## Getting Started

### Without Docker (development)

**Backend**
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend**
```bash
cd frontend
npm install
npm run dev
# Opens at http://localhost:5173
```

### With Docker

```bash
docker compose up --build
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000/docs
```

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/analyze` | Upload PDFs + trigger analysis |
| GET | `/api/jobs/{id}` | Poll job status |
| GET | `/api/jobs/{id}/discrepancies` | Get full results |
| PATCH | `/api/discrepancies/{job_id}/{disc_id}` | Mark false positive / add note |
| GET | `/api/snapshots/{filename}` | Serve clash snapshot PNG |
| GET | `/api/jobs/{id}/report` | Export full JSON report |

Interactive docs: `http://localhost:8000/docs`

## Configuration

Analysis tolerances are configurable from the Settings panel in the UI or via `config_json` in the API:

```json
{
  "wall_offset_tolerance_mm": 25,
  "opening_position_tolerance_mm": 50,
  "opening_size_tolerance_pct": 5,
  "column_clash_tolerance_mm": 10,
  "elevation_tolerance_mm": 25,
  "grid_alignment_tolerance_mm": 10,
  "drawing_scale_denominator": 100
}
```

## Severity Matrix

| Type | Critical | Major | Minor |
|------|----------|-------|-------|
| Wall offset | >200mm | 50–200mm | <50mm |
| Missing wall | — | All | — |
| Missing opening (penetration) | Yes | Door/Window | — |
| Opening size diff | >20% | 5–20% | <5% |
| Column–wall clash | Partial overlap | Outside wall zone | — |
| Beam–opening clash | Any | — | — |
| Elevation mismatch | >100mm | 25–100mm | <25mm |
| Grid misalignment | All | — | — |

## Extending to DWG/DXF

Install `ezdxf` and add a `dxf_extractor.py` in `backend/app/processors/` mirroring the same interface as `pdf_extractor.py`. The element classifier and all detectors are format-agnostic.
