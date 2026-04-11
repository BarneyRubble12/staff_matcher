import type { ReactNode } from 'react'

interface AppShellProps {
  children: ReactNode
}

export function AppShell({ children }: AppShellProps) {
  const currentDate = new Date().toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  })

  return (
    <div className="min-h-screen" style={{ backgroundColor: 'var(--background)' }}>
      <header
        className="sticky top-0 flex items-center justify-between px-6"
        style={{
          height: '56px',
          backgroundColor: 'var(--surface)',
          borderBottom: '1px solid var(--border)',
          zIndex: 50,
        }}
      >
        <div className="text-lg">
          <span style={{ fontWeight: 400 }}>Staffing</span>
          <span style={{ fontWeight: 600 }}>Matcher</span>
        </div>
        <div className="text-sm" style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
          {currentDate}
        </div>
      </header>
      <main>{children}</main>
    </div>
  )
}
