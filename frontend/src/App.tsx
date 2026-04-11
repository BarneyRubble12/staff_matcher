import { useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { AppShell } from './components/layout/AppShell'
import { PageHeader } from './components/layout/PageHeader'
import { OpportunityTable, OpportunityTableSkeleton } from './components/opportunities/OpportunityTable'
import { CandidatePanel } from './components/candidates/CandidatePanel'
import { useOpportunities } from './hooks/useOpportunities'

function App() {
  const { opportunityId } = useParams<{ opportunityId: string }>()
  const navigate = useNavigate()
  const { opportunities, isLoading, isError, error, refetch } = useOpportunities()

  const selectedOpportunity = opportunityId
    ? opportunities.find((o) => o.id === opportunityId)
    : null

  useEffect(() => {
    if (selectedOpportunity) {
      document.title = `${selectedOpportunity.title} @ ${selectedOpportunity.client_name || 'Client'} — Staffing Matcher`
    } else {
      document.title = 'Opportunities — Staffing Matcher'
    }
  }, [selectedOpportunity])

  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && opportunityId) {
        navigate('/')
      }
    }
    window.addEventListener('keydown', handleEscape)
    return () => window.removeEventListener('keydown', handleEscape)
  }, [opportunityId, navigate])

  const highUrgency = opportunities.filter((o) => o.urgency === 'High').length
  const totalCount = opportunities.length

  const handleSelectOpportunity = (id: string) => {
    navigate(`/opportunities/${id}`)
  }

  const handleClosePanel = () => {
    navigate('/')
  }

  return (
    <AppShell>
      <PageHeader
        title="Opportunities"
        subtitle={`${totalCount} total · ${highUrgency} high urgency`}
      />
      <div className="flex">
        <div
          className="px-6 py-6 transition-all duration-200 flex-shrink-0"
          style={{ width: opportunityId ? 'calc(100% - 480px)' : '100%' }}
        >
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
              selectedId={opportunityId ?? null}
              onSelectOpportunity={handleSelectOpportunity}
            />
          )}
        </div>
        {opportunityId && selectedOpportunity && (
          <CandidatePanel
            opportunity={selectedOpportunity}
            onClose={handleClosePanel}
          />
        )}
      </div>
    </AppShell>
  )
}

export default App
