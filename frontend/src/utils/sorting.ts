import type { Opportunity, SortDirection, SortField } from '../types'

const URGENCY_ORDER: Record<string, number> = {
  'High': 0,
  'Medium': 1,
  'Low': 2,
}

export function getDefaultSortedOpportunities(opportunities: Opportunity[]): Opportunity[] {
  return [...opportunities].sort((a, b) => {
    const urgencyDiff = (URGENCY_ORDER[a.urgency] ?? 999) - (URGENCY_ORDER[b.urgency] ?? 999)
    if (urgencyDiff !== 0) return urgencyDiff

    return new Date(a.start_date).getTime() - new Date(b.start_date).getTime()
  })
}

export function sortOpportunities(
  opportunities: Opportunity[],
  field: SortField,
  direction: SortDirection
): Opportunity[] {
  return [...opportunities].sort((a, b) => {
    let comparison = 0

    const aVal = a[field]
    const bVal = b[field]

    if (typeof aVal === 'string' && typeof bVal === 'string') {
      comparison = aVal.localeCompare(bVal)
    } else if (typeof aVal === 'number' && typeof bVal === 'number') {
      comparison = aVal - bVal
    } else if (aVal instanceof Date && bVal instanceof Date) {
      comparison = aVal.getTime() - bVal.getTime()
    } else if (field === 'start_date') {
      comparison = new Date(aVal as string).getTime() - new Date(bVal as string).getTime()
    }

    return direction === 'asc' ? comparison : -comparison
  })
}
