from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class Severity(str, Enum):
    CRITICAL = "Critical"
    MAJOR = "Major"
    MINOR = "Minor"


class DiscrepancyType(str, Enum):
    WALL_OFFSET = "Wall Offset"
    WALL_LENGTH_MISMATCH = "Wall Length Mismatch"
    MISSING_WALL = "Missing Wall"
    OPENING_POSITION_SHIFT = "Opening Position Shift"
    OPENING_SIZE_MISMATCH = "Opening Size Mismatch"
    MISSING_OPENING = "Missing Opening"
    STRUCTURAL_CLASH = "Structural Clash"
    COLUMN_OUTSIDE_WALL = "Column Outside Wall"
    BEAM_OPENING_CLASH = "Beam-Opening Clash"
    ELEVATION_MISMATCH = "Elevation Mismatch"
    GRID_MISALIGNMENT = "Grid Misalignment"


class ElementType(str, Enum):
    WALL = "wall"
    COLUMN = "column"
    BEAM = "beam"
    DOOR = "door"
    WINDOW = "window"
    PENETRATION = "penetration"
    GRID_LINE = "grid_line"
    ELEVATION_MARKER = "elevation_marker"
    UNKNOWN = "unknown"


class BBox(BaseModel):
    x: float
    y: float
    width: float
    height: float


class DrawingElement(BaseModel):
    id: str
    element_type: ElementType
    bbox: BBox
    coords: List[List[float]]  # list of [x, y] points
    label: Optional[str] = None
    value: Optional[float] = None  # for elevation markers
    source: str  # "archi" | "cs"


class Discrepancy(BaseModel):
    id: str
    discrepancy_type: DiscrepancyType
    severity: Severity
    location: BBox
    description: str
    suggested_action: str
    snapshot_filename: Optional[str] = None
    drawing_a_element_id: Optional[str] = None
    drawing_b_element_id: Optional[str] = None
    is_false_positive: bool = False
    annotation: Optional[str] = None


class AnalysisResult(BaseModel):
    job_id: str
    status: str  # queued | processing | done | error
    page_count_archi: Optional[int] = None
    page_count_cs: Optional[int] = None
    discrepancies: List[Discrepancy] = []
    elements_archi: List[DrawingElement] = []
    elements_cs: List[DrawingElement] = []
    error_message: Optional[str] = None
    config: Optional[dict] = None


class UpdateDiscrepancyRequest(BaseModel):
    is_false_positive: Optional[bool] = None
    annotation: Optional[str] = None


class AnalysisConfig(BaseModel):
    wall_offset_tolerance_mm: float = 25.0
    opening_position_tolerance_mm: float = 50.0
    opening_size_tolerance_pct: float = 5.0
    column_clash_tolerance_mm: float = 10.0
    elevation_tolerance_mm: float = 25.0
    grid_alignment_tolerance_mm: float = 10.0
    drawing_scale_denominator: float = 100.0  # e.g. 100 for 1:100
    snapshot_dpi: int = 150
    snapshot_padding_pct: float = 20.0
