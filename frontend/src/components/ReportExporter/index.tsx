import { api } from '../../services/api'
import { useAppStore } from '../../store/useAppStore'

export function ReportExporter() {
  const { jobId, discrepancies, jobStatus } = useAppStore()

  if (!jobId || jobStatus?.status !== 'done') return null

  const downloadJson = async () => {
    const data = await api.exportReport(jobId)
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `discrepancy_report_${jobId.slice(0, 8)}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  const downloadCsv = () => {
    const headers = ['Type', 'Severity', 'Description', 'X', 'Y', 'Width', 'Height', 'False Positive', 'Annotation']
    const rows = discrepancies.map((d) => [
      d.discrepancy_type,
      d.severity,
      `"${d.description.replace(/"/g, '""')}"`,
      d.location.x.toFixed(1),
      d.location.y.toFixed(1),
      d.location.width.toFixed(1),
      d.location.height.toFixed(1),
      d.is_false_positive ? 'Yes' : 'No',
      `"${(d.annotation || '').replace(/"/g, '""')}"`,
    ])
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `discrepancy_report_${jobId.slice(0, 8)}.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  const critCount = discrepancies.filter((d) => d.severity === 'Critical' && !d.is_false_positive).length
  const majCount = discrepancies.filter((d) => d.severity === 'Major' && !d.is_false_positive).length
  const minCount = discrepancies.filter((d) => d.severity === 'Minor' && !d.is_false_positive).length

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-4">
      <h3 className="text-sm font-bold text-gray-800 mb-3">Export Report</h3>

      <div className="grid grid-cols-3 gap-2 mb-4 text-center">
        <div className="bg-red-50 rounded-xl py-2">
          <p className="text-2xl font-bold text-red-600">{critCount}</p>
          <p className="text-xs text-red-500">Critical</p>
        </div>
        <div className="bg-orange-50 rounded-xl py-2">
          <p className="text-2xl font-bold text-orange-500">{majCount}</p>
          <p className="text-xs text-orange-500">Major</p>
        </div>
        <div className="bg-yellow-50 rounded-xl py-2">
          <p className="text-2xl font-bold text-yellow-500">{minCount}</p>
          <p className="text-xs text-yellow-500">Minor</p>
        </div>
      </div>

      <div className="flex gap-2">
        <button
          onClick={downloadJson}
          className="flex-1 py-2 text-xs font-medium rounded-xl bg-gray-800 text-white hover:bg-gray-700 transition-colors"
        >
          Export JSON
        </button>
        <button
          onClick={downloadCsv}
          className="flex-1 py-2 text-xs font-medium rounded-xl bg-white text-gray-700 border border-gray-300 hover:bg-gray-50 transition-colors"
        >
          Export CSV
        </button>
      </div>
    </div>
  )
}
