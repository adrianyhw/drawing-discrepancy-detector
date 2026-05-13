import { useCallback, useRef, useState } from 'react'
import { api } from '../services/api'
import { useAppStore } from '../store/useAppStore'

export function useDrawingAnalysis() {
  const {
    archiFile, csFile, config,
    setJobId, setJobStatus, setResults,
  } = useAppStore()

  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const stopPolling = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
  }, [])

  const runAnalysis = useCallback(async () => {
    if (!archiFile || !csFile) return
    setIsLoading(true)
    setError(null)

    try {
      const { job_id } = await api.analyze(archiFile, csFile, config)
      setJobId(job_id)
      setJobStatus({ job_id, status: 'processing' })

      // Poll until done
      pollRef.current = setInterval(async () => {
        try {
          const status = await api.getJobStatus(job_id)
          setJobStatus(status)

          if (status.status === 'done') {
            stopPolling()
            const results = await api.getDiscrepancies(job_id)
            setResults(results.discrepancies, results.elements_archi, results.elements_cs)
            setIsLoading(false)
          } else if (status.status === 'error') {
            stopPolling()
            setError(status.error_message || 'Analysis failed')
            setIsLoading(false)
          }
        } catch (e) {
          stopPolling()
          setError('Failed to fetch job status')
          setIsLoading(false)
        }
      }, 2000)
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Upload failed')
      setIsLoading(false)
    }
  }, [archiFile, csFile, config, setJobId, setJobStatus, setResults, stopPolling])

  return { runAnalysis, isLoading, error, stopPolling }
}
