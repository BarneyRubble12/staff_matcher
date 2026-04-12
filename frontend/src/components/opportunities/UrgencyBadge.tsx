import { Badge } from '@mantine/core'

const URGENCY_COLORS: Record<string, string> = {
  // Backend format
  'HIGH': 'red',
  'MEDIUM': 'orange',
  'LOW': 'cyan',
  // Alternative format (if backend changes)
  'High': 'red',
  'Medium': 'orange',
  'Low': 'cyan',
  'Immediate': 'red',
  'Within 2 Weeks': 'orange',
  'Within 30 Days': 'orange',
  'Flexible': 'cyan',
}

interface UrgencyBadgeProps {
  urgency: string
}

export function UrgencyBadge({ urgency }: UrgencyBadgeProps) {
  const color = URGENCY_COLORS[urgency] || 'gray'

  return (
    <Badge color={color} variant="outline" size="sm">
      {urgency}
    </Badge>
  )
}
