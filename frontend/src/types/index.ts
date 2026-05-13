export type Severity = 'Critical' | 'Major' | 'Minor'

export type DiscrepancyType =
  | 'Wall Offset'
  | 'Wall Length Mismatch'
  | 'Missing Wall'
  | 'Opening Position Shift'
  | 'Opening Size Mismatch'
  | 'Missing Opening'
  | 'Structural Clash'
  | 'Column Outside Wall'
  | 'Beam-Opening Clash'
  | 'Elevation Mismatch'
  | 'Grid Misalignment'

export type ElementType =
  | 'wall'
  | 'column'
  | 'beam'
  | 'door'
  | 'window'
  | 'penetration'
  | 'grid_line'
  | 'elevation_marker'
  | 'unknown'

export interface BBox {
  x: number
  y: number
  width: number
  height: number
}

export interface DrawingElement {
  id: string
  element_type: ElementType
  bbox: BBox
  coords: number[][]
  label?: string
  value?: number
  source: 'archi' | 'cs'
}

export interface Discrepancy {
  id: string
  discrepancy_type: DiscrepancyType
  severity: Severity
  location: BBox
  description: string
  suggested_action: string
  snapshot_filename?: string
  drawing_a_element_id?: string
  drawing_b_element_id?: string
  is_false_positive: boolean
  annotation?: string
}

export interface AnalysisConfig {
  wall_offset_tolerance_mm: number
  opening_position_tolerance_mm: number
  opening_size_tolerance_pct: number
  column_clash_tolerance_mm: number
  elevation_tolerance_mm: number
  grid_alignment_tolerance_mm: number
  drawing_scale_denominator: number
  snapshot_dpi: number
  snapshot_padding_pct: number
}

export interface JobStatus {
  job_id: string
  status: 'processing' | 'done' | 'error'
  page_count_archi?: number
  page_count_cs?: number
  discrepancy_count?: number
  error_message?: string
}

export interface AnalysisResults {
  job_id: string
  discrepancies: Discrepancy[]
  elements_archi: DrawingElement[]
  elements_cs: DrawingElement[]
  config: AnalysisConfig
}

export type CanvasMode = 'side-by-side' | 'overlay' | 'archi-only' | 'cs-only'
export type FilterSeverity = 'all' | Severity
