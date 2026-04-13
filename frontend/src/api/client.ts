import type { Opportunity, MatchResponse, JobSubmittedResponse, JobStatusResponse } from '../types'

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, options)
  if (!res.ok) {
    const message = await res.text().catch(() => res.statusText)
    throw Object.assign(new Error(message), { status: res.status })
  }
  return res.json() as Promise<T>
}

export async function getOpportunities(): Promise<Opportunity[]> {
  return apiFetch<Opportunity[]>('/api/v1/opportunities')
}

/**
 * DEPRECATED: Use submitMatchJob + pollMatchJob instead.
 * This endpoint blocks until all scoring is complete.
 */
export async function getMatchResults(opportunityId: string): Promise<MatchResponse> {
  return apiFetch<MatchResponse>(`/api/v1/match/${opportunityId}`)
}

/**
 * Submit a match job for background processing.
 * Returns immediately with a job_id to poll for results.
 */
export async function submitMatchJob(
  opportunityId: string,
  maxResults: number = 10
): Promise<JobSubmittedResponse> {
  return apiFetch<JobSubmittedResponse>(
    `/api/v1/match/${opportunityId}/submit?max_results=${maxResults}`,
    { method: 'POST' }
  )
}

/**
 * Poll for job status and results.
 * When status === 'complete', results will be included.
 */
export async function pollMatchJob(jobId: string): Promise<JobStatusResponse> {
  return apiFetch<JobStatusResponse>(`/api/v1/match/jobs/${jobId}`)
}
