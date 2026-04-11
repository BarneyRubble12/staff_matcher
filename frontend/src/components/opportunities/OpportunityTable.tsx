import { useState } from 'react'
import { FileSearch } from 'lucide-react'
import type { Opportunity, SortDirection, SortField } from '../../types'
import { sortOpportunities, getDefaultSortedOpportunities } from '../../utils/sorting'
import { SortableHeader } from './SortableHeader'
import { OpportunityRow } from './OpportunityRow'

interface OpportunityTableProps {
  opportunities: Opportunity[]
  selectedId: string | null
  onSelectOpportunity: (id: string) => void
}

export function OpportunityTable({
  opportunities,
  selectedId,
  onSelectOpportunity,
}: OpportunityTableProps) {
  const [sortField, setSortField] = useState<SortField | null>(null)
  const [sortDirection, setSortDirection] = useState<SortDirection | null>(null)

  const handleSort = (field: SortField, direction: SortDirection | null) => {
    setSortField(field)
    setSortDirection(direction)
  }

  const sortedOpportunities =
    sortField && sortDirection
      ? sortOpportunities(opportunities, sortField, sortDirection)
      : getDefaultSortedOpportunities(opportunities)

  if (opportunities.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16" style={{ color: 'var(--text-secondary)' }}>
        <FileSearch size={48} className="mb-4" />
        <p>No opportunities found</p>
      </div>
    )
  }

  return (
    <div className="w-full overflow-x-auto">
      <table className="w-full" style={{ tableLayout: 'fixed', borderCollapse: 'collapse' }}>
        <thead>
          <tr style={{ borderBottom: '1px solid var(--border)', backgroundColor: 'var(--surface)' }}>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '130px', color: 'var(--text-secondary)' }}>
              <SortableHeader
                field="urgency"
                label="Urgency"
                currentField={sortField}
                currentDirection={sortDirection}
                onSort={handleSort}
              />
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '160px', color: 'var(--text-secondary)' }}>
              <SortableHeader
                field="client_name"
                label="Client"
                currentField={sortField}
                currentDirection={sortDirection}
                onSort={handleSort}
              />
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '200px', color: 'var(--text-secondary)' }}>
              <SortableHeader
                field="title"
                label="Role"
                currentField={sortField}
                currentDirection={sortDirection}
                onSort={handleSort}
              />
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '110px', color: 'var(--text-secondary)' }}>
              <SortableHeader
                field="required_seniority"
                label="Seniority"
                currentField={sortField}
                currentDirection={sortDirection}
                onSort={handleSort}
              />
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '160px', color: 'var(--text-secondary)' }}>
              <SortableHeader
                field="industry"
                label="Practice Area"
                currentField={sortField}
                currentDirection={sortDirection}
                onSort={handleSort}
              />
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '140px', color: 'var(--text-secondary)' }}>
              <SortableHeader
                field="region"
                label="Region"
                currentField={sortField}
                currentDirection={sortDirection}
                onSort={handleSort}
              />
            </th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '110px', color: 'var(--text-secondary)' }}>
              <SortableHeader
                field="start_date"
                label="Start Date"
                currentField={sortField}
                currentDirection={sortDirection}
                onSort={handleSort}
              />
            </th>
            <th className="px-4 py-3 text-center text-xs font-medium" style={{ width: '80px', color: 'var(--text-secondary)' }}>
              <SortableHeader
                field="headcount"
                label="Headcount"
                currentField={sortField}
                currentDirection={sortDirection}
                onSort={handleSort}
              />
            </th>
            <th className="px-4 py-3 text-center text-xs font-medium" style={{ width: '80px', color: 'var(--text-secondary)' }}>
              Remote
            </th>
          </tr>
        </thead>
        <tbody>
          {sortedOpportunities.map((opp) => (
            <OpportunityRow
              key={opp.id}
              opportunity={opp}
              isSelected={opp.id === selectedId}
              onClick={() => onSelectOpportunity(opp.id)}
            />
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function OpportunityTableSkeleton() {
  return (
    <div className="w-full">
      <table className="w-full" style={{ tableLayout: 'fixed', borderCollapse: 'collapse' }}>
        <thead>
          <tr style={{ borderBottom: '1px solid var(--border)', backgroundColor: 'var(--surface)' }}>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '130px' }}>Urgency</th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '160px' }}>Client</th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '200px' }}>Role</th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '110px' }}>Seniority</th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '160px' }}>Industry</th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '140px' }}>Region</th>
            <th className="px-4 py-3 text-left text-xs font-medium" style={{ width: '110px' }}>Start Date</th>
            <th className="px-4 py-3 text-center text-xs font-medium" style={{ width: '80px' }}>Headcount</th>
            <th className="px-4 py-3 text-center text-xs font-medium" style={{ width: '80px' }}>Skills</th>
          </tr>
        </thead>
        <tbody>
          {Array.from({ length: 8 }).map((_, i) => (
            <tr key={i} style={{ borderBottom: '1px solid var(--border)' }}>
              {Array.from({ length: 9 }).map((_, j) => (
                <td key={j} className="px-4 py-3">
                  <div className="h-5 bg-gray-200 rounded animate-pulse" />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
