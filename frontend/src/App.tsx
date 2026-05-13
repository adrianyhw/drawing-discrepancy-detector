import { UploadPanel } from './components/UploadPanel'
import { DrawingCanvas } from './components/DrawingCanvas'
import { DiscrepancyList } from './components/DiscrepancyList'
import { SettingsPanel } from './components/SettingsPanel'
import { ReportExporter } from './components/ReportExporter'
import { useAppStore } from './store/useAppStore'

export default function App() {
  const { reset, jobStatus } = useAppStore()

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-6 py-3 flex items-center justify-between shadow-sm">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center text-white font-bold text-sm">
            D
          </div>
          <div>
            <h1 className="text-sm font-bold text-gray-900">Drawing Discrepancy Detector</h1>
            <p className="text-xs text-gray-400">Architectural vs Civil & Structural</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {jobStatus?.status === 'done' && (
            <span className="text-xs bg-green-100 text-green-700 border border-green-200 px-3 py-1 rounded-full font-medium">
              Analysis complete
            </span>
          )}
          {jobStatus?.status === 'processing' && (
            <span className="text-xs bg-blue-100 text-blue-700 border border-blue-200 px-3 py-1 rounded-full font-medium animate-pulse">
              Processing...
            </span>
          )}
          {jobStatus && (
            <button
              onClick={reset}
              className="text-xs text-gray-500 hover:text-gray-800 border border-gray-200 px-3 py-1 rounded-full hover:bg-gray-50 transition-colors"
            >
              New Analysis
            </button>
          )}
        </div>
      </header>

      {/* Main layout */}
      <div className="flex flex-1 overflow-hidden">
        {/* Left sidebar */}
        <aside className="w-80 flex-shrink-0 flex flex-col gap-3 p-3 border-r border-gray-200 bg-white overflow-y-auto">
          <UploadPanel />
          <SettingsPanel />
          <ReportExporter />
        </aside>

        {/* Canvas */}
        <main className="flex-1 overflow-hidden bg-gray-100">
          <DrawingCanvas />
        </main>

        {/* Right sidebar */}
        <aside className="w-80 flex-shrink-0 bg-white border-l border-gray-200 overflow-hidden flex flex-col">
          <div className="px-4 py-3 border-b border-gray-200">
            <h2 className="text-sm font-bold text-gray-800">Discrepancies</h2>
          </div>
          <div className="flex-1 overflow-hidden">
            <DiscrepancyList />
          </div>
        </aside>
      </div>
    </div>
  )
}
