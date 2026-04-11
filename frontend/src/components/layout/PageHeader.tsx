interface PageHeaderProps {
  title: string
  subtitle?: string
}

export function PageHeader({ title, subtitle }: PageHeaderProps) {
  return (
    <div className="px-6 py-6" style={{ borderBottom: '1px solid var(--border)' }}>
      <h1 className="text-2xl font-semibold mb-1" style={{ letterSpacing: '-0.02em' }}>
        {title}
      </h1>
      {subtitle && (
        <p className="text-sm" style={{ color: 'var(--text-secondary)' }}>
          {subtitle}
        </p>
      )}
    </div>
  )
}
