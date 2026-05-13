import { useEffect, useRef, useState } from 'react'
import * as pdfjsLib from 'pdfjs-dist'
import { useAppStore } from '../../store/useAppStore'
import type { Discrepancy } from '../../types'

pdfjsLib.GlobalWorkerOptions.workerSrc = `https://cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjsLib.version}/pdf.worker.min.mjs`

const SEVERITY_COLOR: Record<string, string> = {
  Critical: '#ef4444',
  Major: '#f97316',
  Minor: '#eab308',
}

function DiscrepancyPin({
  disc,
  scaleX,
  scaleY,
  isSelected,
  onClick,
}: {
  disc: Discrepancy
  scaleX: number
  scaleY: number
  isSelected: boolean
  onClick: () => void
}) {
  const x = disc.location.x * scaleX
  const y = disc.location.y * scaleY
  const color = SEVERITY_COLOR[disc.severity] || '#999'

  return (
    <div
      onClick={onClick}
      style={{ left: x, top: y, position: 'absolute', transform: 'translate(-50%, -50%)', zIndex: 10 }}
      className="cursor-pointer"
      title={disc.description}
    >
      <div
        style={{
          width: isSelected ? 18 : 12,
          height: isSelected ? 18 : 12,
          borderRadius: '50%',
          background: color,
          border: `2px solid ${isSelected ? '#1d4ed8' : 'white'}`,
          boxShadow: '0 1px 4px rgba(0,0,0,0.4)',
          transition: 'all 0.15s',
        }}
      />
    </div>
  )
}

function PdfCanvas({
  file,
  alpha = 1,
  tint,
  width,
  onSize,
}: {
  file: File | null
  alpha?: number
  tint?: 'blue' | 'red'
  width: number
  onSize?: (w: number, h: number) => void
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    if (!file || !canvasRef.current) return
    const url = URL.createObjectURL(file)
    pdfjsLib.getDocument(url).promise.then(async (doc) => {
      const page = await doc.getPage(1)
      const vp = page.getViewport({ scale: 1 })
      const scale = width / vp.width
      const viewport = page.getViewport({ scale })
      const canvas = canvasRef.current!
      canvas.width = viewport.width
      canvas.height = viewport.height
      onSize?.(viewport.width, viewport.height)
      const ctx = canvas.getContext('2d')!
      await page.render({ canvasContext: ctx, viewport }).promise

      if (tint) {
        ctx.globalCompositeOperation = 'multiply'
        ctx.fillStyle = tint === 'blue' ? 'rgba(100,160,255,0.25)' : 'rgba(255,100,80,0.25)'
        ctx.fillRect(0, 0, canvas.width, canvas.height)
        ctx.globalCompositeOperation = 'source-over'
      }
    })
    return () => URL.revokeObjectURL(url)
  }, [file, width]) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <canvas
      ref={canvasRef}
      style={{ opacity: alpha, position: 'absolute', top: 0, left: 0, display: 'block' }}
    />
  )
}

export function DrawingCanvas() {
  const {
    archiFile, csFile, canvasMode, setCanvasMode,
    discrepancies, selectedDiscrepancyId, setSelectedDiscrepancyId,
    showFalsePositives,
  } = useAppStore()

  const containerRef = useRef<HTMLDivElement>(null)
  const [canvasSize, setCanvasSize] = useState({ w: 800, h: 600 })
  const [pdfPageSize, setPdfPageSize] = useState({ w: 800, h: 600 })

  const canvasWidth = canvasSize.w || 800

  const scaleX = canvasWidth / pdfPageSize.w
  const scaleY = (canvasSize.h || 600) / pdfPageSize.h

  useEffect(() => {
    const obs = new ResizeObserver((entries) => {
      const { width, height } = entries[0].contentRect
      setCanvasSize({ w: width, h: height })
    })
    if (containerRef.current) obs.observe(containerRef.current)
    return () => obs.disconnect()
  }, [])

  const visibleDiscs = discrepancies.filter(
    (d) => showFalsePositives || !d.is_false_positive
  )

  const modes: { key: typeof canvasMode; label: string }[] = [
    { key: 'overlay', label: 'Overlay' },
    { key: 'side-by-side', label: 'Side by Side' },
    { key: 'archi-only', label: 'Archi Only' },
    { key: 'cs-only', label: 'C&S Only' },
  ]

  if (!archiFile && !csFile) {
    return (
      <div className="flex items-center justify-center h-full text-gray-400 text-sm">
        Upload drawings to see them here
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full">
      {/* Toolbar */}
      <div className="flex items-center gap-2 px-3 py-2 border-b border-gray-200 bg-gray-50">
        {modes.map((m) => (
          <button
            key={m.key}
            onClick={() => setCanvasMode(m.key)}
            className={`px-3 py-1 rounded-full text-xs font-medium transition-colors
              ${canvasMode === m.key ? 'bg-blue-600 text-white' : 'bg-white text-gray-600 border border-gray-300 hover:bg-gray-100'}`}
          >
            {m.label}
          </button>
        ))}
        <div className="ml-auto flex items-center gap-3 text-xs text-gray-500">
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded-full bg-blue-400 inline-block" /> Archi
          </span>
          <span className="flex items-center gap-1">
            <span className="w-3 h-3 rounded-full bg-red-400 inline-block" /> C&S
          </span>
        </div>
      </div>

      {/* Canvas area */}
      <div className="flex-1 overflow-auto bg-gray-100 p-4">
        {canvasMode === 'side-by-side' ? (
          <div className="flex gap-4">
            <div className="flex-1">
              <p className="text-xs text-center text-blue-600 font-medium mb-1">Architectural</p>
              <div className="relative bg-white shadow rounded-lg overflow-hidden" style={{ minHeight: 400 }}>
                <PdfCanvas file={archiFile} width={canvasWidth / 2 - 20} tint="blue" />
              </div>
            </div>
            <div className="flex-1">
              <p className="text-xs text-center text-red-500 font-medium mb-1">C&S</p>
              <div className="relative bg-white shadow rounded-lg overflow-hidden" style={{ minHeight: 400 }}>
                <PdfCanvas file={csFile} width={canvasWidth / 2 - 20} tint="red" />
              </div>
            </div>
          </div>
        ) : (
          <div
            ref={containerRef}
            className="relative bg-white shadow rounded-lg overflow-hidden"
            style={{ width: '100%', height: pdfPageSize.h > 0 ? pdfPageSize.h : 600 }}
          >
            {/* Archi layer */}
            {(canvasMode === 'overlay' || canvasMode === 'archi-only') && (
              <PdfCanvas
                file={archiFile}
                alpha={canvasMode === 'overlay' ? 0.7 : 1}
                tint={canvasMode === 'overlay' ? 'blue' : undefined}
                width={canvasWidth}
                onSize={(w, h) => setPdfPageSize({ w, h })}
              />
            )}
            {/* C&S layer */}
            {(canvasMode === 'overlay' || canvasMode === 'cs-only') && (
              <PdfCanvas
                file={csFile}
                alpha={canvasMode === 'overlay' ? 0.6 : 1}
                tint={canvasMode === 'overlay' ? 'red' : undefined}
                width={canvasWidth}
              />
            )}
            {/* Discrepancy pins */}
            {visibleDiscs.map((disc) => (
              <DiscrepancyPin
                key={disc.id}
                disc={disc}
                scaleX={scaleX}
                scaleY={scaleY}
                isSelected={selectedDiscrepancyId === disc.id}
                onClick={() => setSelectedDiscrepancyId(
                  selectedDiscrepancyId === disc.id ? null : disc.id
                )}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
