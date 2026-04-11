interface StatusBadgeProps {
  status: string
}

const STATUS_STYLES: Record<string, { bg: string; text: string }> = {
  'Open': { bg: '#DCFCE7', text: '#16A34A' },
  'In Progress': { bg: '#DBEAFE', text: '#2563EB' },
  'Submitted': { bg: '#FEF9C3', text: '#CA8A04' },
  'On Hold': { bg: '#F3F4F6', text: '#6B7280' },
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const style = STATUS_STYLES[status] ?? STATUS_STYLES['On Hold']

  return (
    <span
      className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium"
      style={{ backgroundColor: style.bg, color: style.text }}
    >
      {status}
    </span>
  )
}
