import { useState, useEffect, useCallback, useRef } from 'react'
import { submitMatchJob, pollMatchJob } from '../api/client'
import type { MatchResult, JobStatus } from '../types'

interface UseMatchJobResult {
  matches: MatchResult[] | null
  isLoading: boolean
  error: string | null
  status: JobStatus | null
  progress: string
  startMatching: (opportunityId: string, maxResults?: number) => Promise<void>
  reset: () => void
}

const POLL_INTERVAL_MS = 2000 // Poll every 2 seconds

export function useMatchJob(): UseMatchJobResult {
  const [matches, setMatches] = useState<MatchResult[] | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [status, setStatus] = useState<JobStatus | null>(null)
  const [progress, setProgress] = useState('')
  
  const pollIntervalRef = useRef<number | null>(null)
  const abortControllerRef = useRef<AbortController | null>(null)

  const stopPolling = useCallback(() => {
    if (pollIntervalRef.current !== null) {
      clearInterval(pollIntervalRef.current)
      pollIntervalRef.current = null
    }
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
      abortControllerRef.current = null
    }
  }, [])

  const startPolling = useCallback((jobId: string) => {
    stopPolling()
    
    const poll = async () => {
      try {
        const response = await pollMatchJob(jobId)
        setStatus(response.status)

        switch (response.status) {
          case 'pending':
            setProgress('Job queued, waiting to start...')
            break
          case 'running':
            setProgress('Analyzing candidates and scoring matches...')
            break
          case 'complete':
            if (response.results) {
              setMatches(response.results)
              setProgress(`Found ${response.results.length} matches`)
            }
            setIsLoading(false)
            stopPolling()
            break
          case 'failed':
            setError(response.error || 'Job failed')
            setIsLoading(false)
            stopPolling()
            break
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to poll job status')
        setIsLoading(false)
        stopPolling()
      }
    }

    // Poll immediately, then every POLL_INTERVAL_MS
    poll()
    pollIntervalRef.current = window.setInterval(poll, POLL_INTERVAL_MS)
  }, [stopPolling])

  const startMatching = useCallback(async (opportunityId: string, maxResults: number = 10) => {
    setIsLoading(true)
    setError(null)
    setMatches(null)
    setStatus(null)
    setProgress('Submitting match request...')

    try {
      const response = await submitMatchJob(opportunityId, maxResults)
      setProgress('Job submitted, waiting for results...')
      startPolling(response.job_id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to submit match job')
      setIsLoading(false)
    }
  }, [startPolling])

  const reset = useCallback(() => {
    stopPolling()
    setMatches(null)
    setIsLoading(false)
    setError(null)
    setStatus(null)
    setProgress('')
  }, [stopPolling])

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopPolling()
    }
  }, [stopPolling])

  return {
    matches,
    isLoading,
    error,
    status,
    progress,
    startMatching,
    reset,
  }
}
