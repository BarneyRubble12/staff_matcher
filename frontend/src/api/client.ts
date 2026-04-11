import type { MatchResponse, Opportunity } from '../types'

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

async function apiFetch<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`)
  if (!res.ok) {
    const message = await res.text().catch(() => res.statusText)
    throw Object.assign(new Error(message), { status: res.status })
  }
  return res.json() as Promise<T>
}

export const getOpportunities = (): Promise<Opportunity[]> =>
  apiFetch('/api/v1/opportunities')

export const getAllMatches = (): Promise<MatchResponse[]> =>
  apiFetch('/api/v1/match/all')

export const getMatchResults = (id: string): Promise<MatchResponse> =>
  apiFetch(`/api/v1/match/${id}`)
