import { ChevronUp, ChevronDown, ChevronsUpDown } from 'lucide-react'
import type { SortDirection, SortField } from '../../types'

interface SortableHeaderProps {
  field: SortField
  label: string
  currentField: SortField | null
  currentDirection: SortDirection | null
  onSort: (field: SortField, direction: SortDirection | null) => void
}

export function SortableHeader({
  field,
  label,
  currentField,
  currentDirection,
  onSort,
}: SortableHeaderProps) {
  const isActive = currentField === field

  const handleClick = () => {
    if (!isActive) {
      onSort(field, 'asc')
    } else if (currentDirection === 'asc') {
      onSort(field, 'desc')
    } else {
      onSort(field, null)
    }
  }

  return (
    <button
      onClick={handleClick}
      className="flex items-center gap-1 hover:opacity-100 transition-opacity"
      style={{ opacity: isActive ? 1 : 0.3 }}
    >
      <span>{label}</span>
      {isActive && currentDirection === 'asc' && <ChevronUp size={14} />}
      {isActive && currentDirection === 'desc' && <ChevronDown size={14} />}
      {!isActive && <ChevronsUpDown size={14} />}
    </button>
  )
}
