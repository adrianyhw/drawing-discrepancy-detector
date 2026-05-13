from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.api.routes import router

app = FastAPI(
    title="Drawing Discrepancy Detector API",
    description="Compare Architectural and C&S construction drawings to detect clashes.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

# Serve snapshots statically
snapshots_dir = Path("snapshots")
snapshots_dir.mkdir(exist_ok=True)
