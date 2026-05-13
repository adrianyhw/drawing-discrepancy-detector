import { useState } from 'react'
import { useAppStore } from '../../store/useAppStore'
import type { AnalysisConfig } from '../../types'

type ConfigKey = keyof AnalysisConfig

const FIELDS: { key: ConfigKey; label: string; unit: string; min: number; max: number; step: number }[] = [
  { key: 'wall_offset_tolerance_mm', label: 'Wall Offset Tolerance', unit: 'mm', min: 1, max: 500, step: 1 },
  { key: 'opening_position_tolerance_mm', label: 'Opening Position Tolerance', unit: 'mm', min: 1, max: 500, step: 1 },
  { key: 'opening_size_tolerance_pct', label: 'Opening Size Tolerance', unit: '%', min: 0, max: 50, step: 0.5 },
  { key: 'column_clash_tolerance_mm', label: 'Column Clash Tolerance', unit: 'mm', min: 1, max: 200, step: 1 },
  { key: 'elevation_tolerance_mm', label: 'Elevation Tolerance', unit: 'mm', min: 1, max: 500, step: 1 },
  { key: 'grid_alignment_tolerance_mm', label: 'Grid Alignment Tolerance', unit: 'mm', min: 1, max: 200, step: 1 },
  { key: 'drawing_scale_denominator', label: 'Drawing Scale (1:N)', unit: '', min: 1, max: 1000, step: 1 },
  { key: 'snapshot_dpi', label: 'Snapshot DPI', unit: '', min: 72, max: 300, step: 1 },
]

export function SettingsPanel() {
  const { config, setConfig } = useAppStore()
  const [open, setOpen] = useState(false)

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-gray-200">
      <button
        onClick={() => setOpen((p) => !p)}
        className="w-full flex items-center justify-between px-4 py-3 text-sm font-semibold text-gray-700"
      >
        <span>Analysis Settings</span>
        <span className="text-gray-400 text-xs">{open ? '▲' : '▼'}</span>
      </button>

      {open && (
        <div className="px-4 pb-4 space-y-3 border-t border-gray-100 pt-3">
          {FIELDS.map((f) => (
            <div key={f.key} className="flex items-center justify-between gap-3">
              <label className="text-xs text-gray-600 flex-1">{f.label}</label>
              <div className="flex items-center gap-1">
                <input
                  type="number"
                  min={f.min}
                  max={f.max}
                  step={f.step}
                  value={config[f.key] as number}
                  onChange={(e) => setConfig({ [f.key]: parseFloat(e.target.value) })}
                  className="w-20 text-xs border border-gray-200 rounded-lg px-2 py-1 text-right"
                />
                {f.unit && <span className="text-xs text-gray-400 w-6">{f.unit}</span>}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
