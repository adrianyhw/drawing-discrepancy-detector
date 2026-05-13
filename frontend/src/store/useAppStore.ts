import { create } from 'zustand'
import type {
  Discrepancy,
  DrawingElement,
  CanvasMode,
  FilterSeverity,
  AnalysisConfig,
  JobStatus,
} from '../types'

const DEFAULT_CONFIG: AnalysisConfig = {
  wall_offset_tolerance_mm: 25,
  opening_position_tolerance_mm: 50,
  opening_size_tolerance_pct: 5,
  column_clash_tolerance_mm: 10,
  elevation_tolerance_mm: 25,
  grid_alignment_tolerance_mm: 10,
  drawing_scale_denominator: 100,
  snapshot_dpi: 150,
  snapshot_padding_pct: 20,
}

interface AppState {
  // Upload state
  archiFile: File | null
  csFile: File | null
  setArchiFile: (file: File | null) => void
  setCsFile: (file: File | null) => void

  // Job state
  jobId: string | null
  jobStatus: JobStatus | null
  setJobId: (id: string | null) => void
  setJobStatus: (status: JobStatus | null) => void

  // Analysis results
  discrepancies: Discrepancy[]
  elementsArchi: DrawingElement[]
  elementsCs: DrawingElement[]
  setResults: (disc: Discrepancy[], elA: DrawingElement[], elB: DrawingElement[]) => void
  updateDiscrepancy: (id: string, patch: Partial<Discrepancy>) => void

  // UI state
  selectedDiscrepancyId: string | null
  setSelectedDiscrepancyId: (id: string | null) => void
  canvasMode: CanvasMode
  setCanvasMode: (mode: CanvasMode) => void
  filterSeverity: FilterSeverity
  setFilterSeverity: (f: FilterSeverity) => void
  filterType: string
  setFilterType: (t: string) => void
  showFalsePositives: boolean
  setShowFalsePositives: (v: boolean) => void

  // Config
  config: AnalysisConfig
  setConfig: (cfg: Partial<AnalysisConfig>) => void

  // Reset
  reset: () => void
}

export const useAppStore = create<AppState>((set) => ({
  archiFile: null,
  csFile: null,
  setArchiFile: (file) => set({ archiFile: file }),
  setCsFile: (file) => set({ csFile: file }),

  jobId: null,
  jobStatus: null,
  setJobId: (id) => set({ jobId: id }),
  setJobStatus: (status) => set({ jobStatus: status }),

  discrepancies: [],
  elementsArchi: [],
  elementsCs: [],
  setResults: (disc, elA, elB) =>
    set({ discrepancies: disc, elementsArchi: elA, elementsCs: elB }),
  updateDiscrepancy: (id, patch) =>
    set((state) => ({
      discrepancies: state.discrepancies.map((d) =>
        d.id === id ? { ...d, ...patch } : d
      ),
    })),

  selectedDiscrepancyId: null,
  setSelectedDiscrepancyId: (id) => set({ selectedDiscrepancyId: id }),
  canvasMode: 'overlay',
  setCanvasMode: (mode) => set({ canvasMode: mode }),
  filterSeverity: 'all',
  setFilterSeverity: (f) => set({ filterSeverity: f }),
  filterType: 'all',
  setFilterType: (t) => set({ filterType: t }),
  showFalsePositives: false,
  setShowFalsePositives: (v) => set({ showFalsePositives: v }),

  config: DEFAULT_CONFIG,
  setConfig: (cfg) =>
    set((state) => ({ config: { ...state.config, ...cfg } })),

  reset: () =>
    set({
      archiFile: null,
      csFile: null,
      jobId: null,
      jobStatus: null,
      discrepancies: [],
      elementsArchi: [],
      elementsCs: [],
      selectedDiscrepancyId: null,
    }),
}))
