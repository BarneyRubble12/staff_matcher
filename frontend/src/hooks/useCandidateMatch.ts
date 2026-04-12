import { useQuery } from '@tanstack/react-query'
import { getMatchResults } from '../api/client'

export function useCandidateMatch(opportunityId: string | null) {
  return useQuery({
    queryKey: ['candidates', opportunityId],
    queryFn: () => getMatchResults(opportunityId!),
    enabled: !!opportunityId,
    staleTime: 120_000,
  })
}
