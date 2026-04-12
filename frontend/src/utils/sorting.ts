import type { Opportunity, SortDirection, SortField } from '../types'

const URGENCY_ORDER: Record<string, number> = {
  // Backend format
  'HIGH': 0,
  'MEDIUM': 1,
  'LOW': 2,
  // Alternative formats
  'High': 0,
  'Medium': 1,
  'Low': 2,
  'Immediate': 0,
  'Within 2 Weeks': 1,
  'Within 30 Days': 2,
  'Flexible': 3,
}

export function sortOpportunities(
  opportunities: Opportunity[],
  field: SortField | null,
  direction: SortDirection | null
): Opportunity[] {
  const sorted = [...opportunities]

  if (!field || !direction) {
    // Default sort: urgency priority → start date ascending
    return sorted.sort((a, b) => {
      const urgencyA = URGENCY_ORDER[a.urgency] ?? 999
      const urgencyB = URGENCY_ORDER[b.urgency] ?? 999
      
      if (urgencyA !== urgencyB) {
        return urgencyA - urgencyB
      }
      
      return new Date(a.start_date).getTime() - new Date(b.start_date).getTime()
    })
  }

  return sorted.sort((a, b) => {
    let aVal = a[field]
    let bVal = b[field]

    // Handle urgency specially
    if (field === 'urgency') {
      aVal = URGENCY_ORDER[a.urgency] ?? 999
      bVal = URGENCY_ORDER[b.urgency] ?? 999
    }

    // Handle dates
    if (field === 'start_date') {
      aVal = new Date(a.start_date).getTime()
      bVal = new Date(b.start_date).getTime()
    }

    // Handle null values
    if (aVal === null && bVal === null) return 0
    if (aVal === null) return 1
    if (bVal === null) return -1

    // Compare
    if (aVal < bVal) return direction === 'asc' ? -1 : 1
    if (aVal > bVal) return direction === 'asc' ? 1 : -1
    return 0
  })
}
