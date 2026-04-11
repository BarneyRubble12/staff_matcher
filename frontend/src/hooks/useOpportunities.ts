import { useQuery } from '@tanstack/react-query'
import { getOpportunities } from '../api/client'

export function useOpportunities() {
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['opportunities'],
    queryFn: getOpportunities,
    staleTime: 60_000,
  })

  return {
    opportunities: data ?? [],
    isLoading,
    isError,
    error,
    refetch,
  }
}
