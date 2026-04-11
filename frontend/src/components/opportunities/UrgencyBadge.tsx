interface UrgencyBadgeProps {
  urgency: string
}

const URGENCY_STYLES: Record<string, { bg: string; text: string }> = {
  'High': { bg: '#FEE2E2', text: '#DC2626' },
  'Medium': { bg: '#FEF9C3', text: '#CA8A04' },
  'Low': { bg: '#F3F4F6', text: '#6B7280' },
}

export function UrgencyBadge({ urgency }: UrgencyBadgeProps) {
  const style = URGENCY_STYLES[urgency] ?? URGENCY_STYLES['Low']

  return (
    <span
      className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium"
      style={{ backgroundColor: style.bg, color: style.text }}
    >
      {urgency}
    </span>
  )
}
