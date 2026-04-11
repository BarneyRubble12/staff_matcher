import { useQuery } from '@tanstack/react-query'
import { getMatchResults } from '../api/client'

export function useCandidateMatch(opportunityId: string | null) {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['candidates', opportunityId],
    queryFn: () => getMatchResults(opportunityId!),
    enabled: !!opportunityId,
    staleTime: 120_000,
  })

  return {
    candidates: data?.matches ?? [],
    isLoading,
    isError,
    refetch,
  }
}
