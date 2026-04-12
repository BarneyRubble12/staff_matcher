import type { Opportunity, MatchResponse } from '../types'

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

async function apiFetch<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`)
  if (!res.ok) {
    const message = await res.text().catch(() => res.statusText)
    throw Object.assign(new Error(message), { status: res.status })
  }
  return res.json() as Promise<T>
}

export async function getOpportunities(): Promise<Opportunity[]> {
  return apiFetch<Opportunity[]>('/api/v1/opportunities')
}

export async function getMatchResults(opportunityId: string): Promise<MatchResponse> {
  return apiFetch<MatchResponse>(`/api/v1/match/${opportunityId}`)
}
