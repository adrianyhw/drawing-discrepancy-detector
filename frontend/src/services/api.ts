import axios from 'axios'
import type { AnalysisConfig, AnalysisResults, JobStatus, Discrepancy } from '../types'

const BASE = '/api'

export const api = {
  async analyze(
    archiFile: File,
    csFile: File,
    config: AnalysisConfig
  ): Promise<{ job_id: string; status: string }> {
    const form = new FormData()
    form.append('archi_pdf', archiFile)
    form.append('cs_pdf', csFile)
    form.append('config_json', JSON.stringify(config))
    const res = await axios.post(`${BASE}/analyze`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return res.data
  },

  async getJobStatus(jobId: string): Promise<JobStatus> {
    const res = await axios.get(`${BASE}/jobs/${jobId}`)
    return res.data
  },

  async getDiscrepancies(jobId: string): Promise<AnalysisResults> {
    const res = await axios.get(`${BASE}/jobs/${jobId}/discrepancies`)
    return res.data
  },

  async updateDiscrepancy(
    jobId: string,
    discId: string,
    patch: { is_false_positive?: boolean; annotation?: string }
  ): Promise<Discrepancy> {
    const res = await axios.patch(`${BASE}/discrepancies/${jobId}/${discId}`, patch)
    return res.data
  },

  async exportReport(jobId: string): Promise<unknown> {
    const res = await axios.get(`${BASE}/jobs/${jobId}/report`)
    return res.data
  },

  snapshotUrl(filename: string): string {
    return `/api/snapshots/${filename}`
  },
}
