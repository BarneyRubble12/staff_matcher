import { useQuery } from '@tanstack/react-query'
import { getOpportunities } from '../api/client'

export function useOpportunities() {
  return useQuery({
    queryKey: ['opportunities'],
    queryFn: getOpportunities,
    staleTime: 60_000,
  })
}
