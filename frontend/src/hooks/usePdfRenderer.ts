import { useCallback, useEffect, useRef, useState } from 'react'
import * as pdfjsLib from 'pdfjs-dist'

pdfjsLib.GlobalWorkerOptions.workerSrc = `https://cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjsLib.version}/pdf.worker.min.mjs`

/**
 * usePdfRenderer — low-level hook for rendering a single PDF file to a <canvas>.
 * Used by components that need direct page-by-page control.
 */
export function usePdfRenderer(
  file: File | null,
  canvasRef: React.RefObject<HTMLCanvasElement>,
  initialScale = 1.0
) {
  const [pageCount, setPageCount] = useState(0)
  const [currentPage, setCurrentPage] = useState(1)
  const [scale, setScale] = useState(initialScale)
  const docRef = useRef<pdfjsLib.PDFDocumentProxy | null>(null)

  const renderPage = useCallback(
    async (
      doc: pdfjsLib.PDFDocumentProxy,
      pageNum: number,
      sc: number,
      ref: React.RefObject<HTMLCanvasElement>
    ) => {
      const page = await doc.getPage(pageNum)
      const viewport = page.getViewport({ scale: sc })
      const canvas = ref.current
      if (!canvas) return
      canvas.width = viewport.width
      canvas.height = viewport.height
      const ctx = canvas.getContext('2d')!
      await page.render({ canvasContext: ctx, viewport }).promise
    },
    []
  )

  useEffect(() => {
    if (!file) return
    const url = URL.createObjectURL(file)
    pdfjsLib.getDocument(url).promise.then((doc) => {
      docRef.current = doc
      setPageCount(doc.numPages)
      renderPage(doc, 1, scale, canvasRef)
    })
    return () => URL.revokeObjectURL(url)
  }, [file, canvasRef, renderPage, scale])

  const goToPage = useCallback(
    (num: number) => {
      if (!docRef.current) return
      const p = Math.max(1, Math.min(num, pageCount))
      setCurrentPage(p)
      renderPage(docRef.current, p, scale, canvasRef)
    },
    [pageCount, scale, canvasRef, renderPage]
  )

  const changeScale = useCallback(
    (sc: number) => {
      if (!docRef.current) return
      setScale(sc)
      renderPage(docRef.current, currentPage, sc, canvasRef)
    },
    [currentPage, canvasRef, renderPage]
  )

  return { pageCount, currentPage, scale, goToPage, changeScale }
}
