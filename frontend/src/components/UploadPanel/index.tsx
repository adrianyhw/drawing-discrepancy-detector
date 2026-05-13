import { useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { useAppStore } from '../../store/useAppStore'
import { useDrawingAnalysis } from '../../hooks/useDrawingAnalysis'

function DropZone({
  label,
  file,
  onDrop,
  accent,
}: {
  label: string
  file: File | null
  onDrop: (files: File[]) => void
  accent: string
}) {
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxFiles: 1,
  })

  return (
    <div
      {...getRootProps()}
      className={`flex flex-col items-center justify-center border-2 border-dashed rounded-xl p-8 cursor-pointer transition-colors min-h-[180px]
        ${isDragActive ? `border-${accent}-400 bg-${accent}-50` : 'border-gray-300 hover:border-gray-400 bg-gray-50'}`}
    >
      <input {...getInputProps()} />
      <div className={`text-4xl mb-3 ${file ? 'text-green-500' : 'text-gray-400'}`}>
        {file ? '✓' : '↑'}
      </div>
      <p className="font-semibold text-gray-700 text-sm">{label}</p>
      {file ? (
        <p className="text-xs text-green-600 mt-1 truncate max-w-[200px]">{file.name}</p>
      ) : (
        <p className="text-xs text-gray-400 mt-1">Drop PDF here or click to browse</p>
      )}
    </div>
  )
}

export function UploadPanel() {
  const { archiFile, csFile, setArchiFile, setCsFile } = useAppStore()
  const { runAnalysis, isLoading, error } = useDrawingAnalysis()

  const handleArchi = useCallback(
    (files: File[]) => { if (files[0]) setArchiFile(files[0]) },
    [setArchiFile]
  )
  const handleCs = useCallback(
    (files: File[]) => { if (files[0]) setCsFile(files[0]) },
    [setCsFile]
  )

  const canRun = !!archiFile && !!csFile && !isLoading

  return (
    <div className="bg-white rounded-2xl shadow-sm border border-gray-200 p-6">
      <h2 className="text-lg font-bold text-gray-800 mb-1">Upload Drawings</h2>
      <p className="text-xs text-gray-500 mb-4">Upload one PDF for each discipline to begin analysis.</p>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <DropZone
          label="Architectural Drawing (Archi)"
          file={archiFile}
          onDrop={handleArchi}
          accent="blue"
        />
        <DropZone
          label="Civil & Structural Drawing (C&S)"
          file={csFile}
          onDrop={handleCs}
          accent="orange"
        />
      </div>

      {error && (
        <div className="mb-3 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
          {error}
        </div>
      )}

      <button
        onClick={runAnalysis}
        disabled={!canRun}
        className={`w-full py-3 rounded-xl font-semibold text-sm transition-all
          ${canRun
            ? 'bg-blue-600 hover:bg-blue-700 text-white shadow-sm'
            : 'bg-gray-100 text-gray-400 cursor-not-allowed'}`}
      >
        {isLoading ? (
          <span className="flex items-center justify-center gap-2">
            <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
            </svg>
            Analysing...
          </span>
        ) : (
          'Run Discrepancy Analysis'
        )}
      </button>
    </div>
  )
}
