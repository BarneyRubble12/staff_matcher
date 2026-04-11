import { forwardRef } from 'react'
import { Check } from 'lucide-react'
import type { Opportunity } from '../../types'
import { UrgencyBadge } from './UrgencyBadge'

interface OpportunityRowProps {
  opportunity: Opportunity
  isSelected: boolean
  isFocused: boolean
  onClick: () => void
}

export const OpportunityRow = forwardRef<HTMLTableRowElement, OpportunityRowProps>(
  ({ opportunity, isSelected, isFocused, onClick }, ref) => {
    const startDate = new Date(opportunity.start_date).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    })

    const getBackgroundColor = () => {
      if (isSelected) return '#EFF6FF'
      if (isFocused) return '#F9FAFB'
      return 'var(--surface)'
    }

    const getBorderLeft = () => {
      if (isSelected) return '2px solid var(--accent)'
      if (isFocused) return '2px solid #D1D5DB'
      return '2px solid transparent'
    }

    return (
      <tr
        ref={ref}
        onClick={onClick}
        className="cursor-pointer transition-colors duration-100"
        style={{
          backgroundColor: getBackgroundColor(),
          borderLeft: getBorderLeft(),
        }}
        onMouseEnter={(e) => {
          if (!isSelected && !isFocused) {
            e.currentTarget.style.backgroundColor = '#F5F5F5'
          }
        }}
        onMouseLeave={(e) => {
          if (!isSelected && !isFocused) {
            e.currentTarget.style.backgroundColor = 'var(--surface)'
          }
        }}
      >
        <td className="px-4 py-3" style={{ width: '130px' }}>
          <UrgencyBadge urgency={opportunity.urgency} />
        </td>
        <td className="px-4 py-3" style={{ width: '160px' }}>
          {opportunity.client_name || '—'}
        </td>
        <td className="px-4 py-3" style={{ width: '200px', fontWeight: 500 }}>
          {opportunity.title}
        </td>
        <td className="px-4 py-3" style={{ width: '110px' }}>
          {opportunity.required_seniority}
        </td>
        <td className="px-4 py-3" style={{ width: '160px' }}>
          {opportunity.industry || '—'}
        </td>
        <td className="px-4 py-3" style={{ width: '140px' }}>
          {opportunity.region}
        </td>
        <td className="px-4 py-3" style={{ width: '110px' }}>
          {startDate}
        </td>
        <td className="px-4 py-3 text-center" style={{ width: '80px' }}>
          {opportunity.headcount}
        </td>
        <td className="px-4 py-3 text-center" style={{ width: '80px' }}>
          {opportunity.required_skills.length > 0 ? (
            <Check size={16} style={{ color: 'var(--success)', margin: '0 auto' }} />
          ) : (
            '—'
          )}
        </td>
      </tr>
    )
  }
)

OpportunityRow.displayName = 'OpportunityRow'
