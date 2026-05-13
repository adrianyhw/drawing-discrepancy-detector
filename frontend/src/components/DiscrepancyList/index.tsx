import { api } from '../../services/api'
import { useAppStore } from '../../store/useAppStore'
import type { Discrepancy } from '../../types'

const SEVERITY_STYLES: Record<string, string> = {
  Critical: 'bg-red-100 text-red-700 border border-red-200',
  Major: 'bg-orange-100 text-orange-700 border border-orange-200',
  Minor: 'bg-yellow-100 text-yellow-700 border border-yellow-200',
}

const TYPE_ICONS: Record<string, string> = {
  'Wall Offset': '⟺',
  'Wall Length Mismatch': '↔',
  'Missing Wall': '▣',
  'Opening Position Shift': '↕',
  'Opening Size Mismatch': '◱',
  'Missing Opening': '◻',
  'Structural Clash': '✕',
  'Column Outside Wall': '◫',
  'Beam-Opening Clash': '⊠',
  'Elevation Mismatch': '▲',
  'Grid Misalignment': '#',
}

function DiscrepancyCard({ disc }: { disc: Discrepancy }) {
  const { selectedDiscrepancyId, setSelectedDiscrepancyId, jobId, updateDiscrepancy } = useAppStore()
  const isSelected = selectedDiscrepancyId === disc.id

  const toggleFP = async (e: React.MouseEvent) => {
    e.stopPropagation()
    if (!jobId) return
    const updated = await api.updateDiscrepancy(jobId, disc.id, {
      is_false_positive: !disc.is_false_positive,
    })
    updateDiscrepancy(disc.id, { is_false_positive: updated.is_false_positive })
  }

  return (
    <div
      onClick={() => setSelectedDiscrepancyId(isSelected ? null : disc.id)}
      className={`rounded-xl border cursor-pointer transition-all mb-2
        ${isSelected ? 'border-blue-400 bg-blue-50 shadow-sm' : 'border-gray-200 bg-white hover:border-gray-300'}
        ${disc.is_false_positive ? 'opacity-50' : ''}`}
    >
      <div className="px-3 py-2">
        <div className="flex items-start justify-between gap-2 mb-1">
          <div className="flex items-center gap-2 min-w-0">
            <span className="text-base shrink-0">{TYPE_ICONS[disc.discrepancy_type] || '!'}</span>
            <span className="text-xs font-semibold text-gray-700 truncate">{disc.discrepancy_type}</span>
          </div>
          <span className={`text-xs px-2 py-0.5 rounded-full font-medium shrink-0 ${SEVERITY_STYLES[disc.severity]}`}>
            {disc.severity}
          </span>
        </div>

        <p className="text-xs text-gray-600 leading-relaxed mb-2">{disc.description}</p>

        <div className="text-xs text-gray-400 mb-2">
          Location: ({disc.location.x.toFixed(0)}, {disc.location.y.toFixed(0)}) +
          {disc.location.width.toFixed(0)}×{disc.location.height.toFixed(0)}
        </div>

        {isSelected && (
          <div className="mt-2 space-y-2">
            {disc.snapshot_filename && (
              <img
                src={api.snapshotUrl(disc.snapshot_filename)}
                alt="Clash area"
                className="w-full rounded-lg border border-gray-200 object-cover max-h-40"
              />
            )}
            <div className="text-xs text-blue-700 bg-blue-50 rounded-lg px-2 py-1.5 leading-relaxed">
              <span className="font-medium">Suggested action:</span> {disc.suggested_action}
            </div>
            {disc.annotation && (
              <div className="text-xs text-gray-600 bg-gray-50 rounded-lg px-2 py-1.5">
                <span className="font-medium">Note:</span> {disc.annotation}
              </div>
            )}
          </div>
        )}

        <div className="flex items-center justify-between mt-2">
          <button
            onClick={toggleFP}
            className={`text-xs px-2 py-0.5 rounded-full border transition-colors
              ${disc.is_false_positive
                ? 'bg-gray-200 text-gray-500 border-gray-300'
                : 'bg-white text-gray-400 border-gray-200 hover:border-gray-400 hover:text-gray-600'}`}
          >
            {disc.is_false_positive ? 'Restore' : 'False Positive'}
          </button>
        </div>
      </div>
    </div>
  )
}

export function DiscrepancyList() {
  const {
    discrepancies, filterSeverity, setFilterSeverity,
    filterType, setFilterType, showFalsePositives, setShowFalsePositives,
  } = useAppStore()

  const severities = ['all', 'Critical', 'Major', 'Minor'] as const
  const allTypes = Array.from(new Set(discrepancies.map((d) => d.discrepancy_type)))

  const filtered = discrepancies.filter((d) => {
    if (!showFalsePositives && d.is_false_positive) return false
    if (filterSeverity !== 'all' && d.severity !== filterSeverity) return false
    if (filterType !== 'all' && d.discrepancy_type !== filterType) return false
    return true
  })

  const counts = {
    Critical: discrepancies.filter((d) => d.severity === 'Critical' && !d.is_false_positive).length,
    Major: discrepancies.filter((d) => d.severity === 'Major' && !d.is_false_positive).length,
    Minor: discrepancies.filter((d) => d.severity === 'Minor' && !d.is_false_positive).length,
  }

  if (discrepancies.length === 0) {
    return (
      <div className="h-full flex items-center justify-center text-gray-400 text-sm p-4 text-center">
        Discrepancies will appear here after analysis.
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full">
      {/* Summary badges */}
      <div className="flex gap-2 px-3 py-2 border-b border-gray-200 bg-gray-50">
        <div className="flex gap-1.5">
          {(['Critical', 'Major', 'Minor'] as const).map((sev) => (
            <span
              key={sev}
              className={`text-xs px-2 py-0.5 rounded-full font-medium ${SEVERITY_STYLES[sev]}`}
            >
              {counts[sev]} {sev}
            </span>
          ))}
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-col gap-2 px-3 py-2 border-b border-gray-200">
        <div className="flex gap-1 flex-wrap">
          {severities.map((s) => (
            <button
              key={s}
              onClick={() => setFilterSeverity(s)}
              className={`text-xs px-2 py-0.5 rounded-full border transition-colors
                ${filterSeverity === s ? 'bg-gray-800 text-white border-gray-800' : 'border-gray-300 text-gray-600 hover:border-gray-500'}`}
            >
              {s === 'all' ? 'All Severities' : s}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="text-xs border border-gray-200 rounded-lg px-2 py-1 text-gray-600 bg-white flex-1"
          >
            <option value="all">All Types</option>
            {allTypes.map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
          <label className="flex items-center gap-1 text-xs text-gray-500 cursor-pointer">
            <input
              type="checkbox"
              checked={showFalsePositives}
              onChange={(e) => setShowFalsePositives(e.target.checked)}
              className="rounded"
            />
            Show FP
          </label>
        </div>
      </div>

      {/* List */}
      <div className="flex-1 overflow-y-auto px-3 py-2">
        <p className="text-xs text-gray-400 mb-2">{filtered.length} discrepanc{filtered.length === 1 ? 'y' : 'ies'} shown</p>
        {filtered.map((disc) => (
          <DiscrepancyCard key={disc.id} disc={disc} />
        ))}
      </div>
    </div>
  )
}
