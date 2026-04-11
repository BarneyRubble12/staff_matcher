import { useEffect } from 'react'
import { AppShell } from './components/layout/AppShell'
import { PageHeader } from './components/layout/PageHeader'
import { OpportunityTable, OpportunityTableSkeleton } from './components/opportunities/OpportunityTable'
import { useOpportunities } from './hooks/useOpportunities'

function App() {
  const { opportunities, isLoading, isError, error, refetch } = useOpportunities()

  useEffect(() => {
    document.title = 'Opportunities — Staffing Matcher'
  }, [])

  const highUrgency = opportunities.filter((o) => o.urgency === 'High').length
  const totalCount = opportunities.length

  return (
    <AppShell>
      <PageHeader
        title="Opportunities"
        subtitle={`${totalCount} total · ${highUrgency} high urgency`}
      />
      <div className="px-6 py-6">
        {isLoading && <OpportunityTableSkeleton />}
        {isError && (
          <div className="flex flex-col items-center justify-center py-16">
            <p className="text-red-600 mb-4">
              {error instanceof Error ? error.message : 'Failed to load opportunities'}
            </p>
            <button
              onClick={() => refetch()}
              className="px-4 py-2 rounded"
              style={{ backgroundColor: 'var(--accent)', color: 'white' }}
            >
              Retry
            </button>
          </div>
        )}
        {!isLoading && !isError && (
          <OpportunityTable
            opportunities={opportunities}
            selectedId={null}
            onSelectOpportunity={(id) => console.log('Selected:', id)}
          />
        )}
      </div>
    </AppShell>
  )
}

export default App
