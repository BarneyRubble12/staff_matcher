import { ArrowLeft, UserX } from 'lucide-react'
import type { Opportunity } from '../../types'
import { useCandidateMatch } from '../../hooks/useCandidateMatch'
import { CandidateCard } from './CandidateCard'

interface CandidatePanelProps {
  opportunity: Opportunity
  onClose: () => void
}

export function CandidatePanel({ opportunity, onClose }: CandidatePanelProps) {
  const { candidates, isLoading, isError } = useCandidateMatch(opportunity.id)

  return (
    <div
      className="overflow-y-auto flex-shrink-0"
      style={{
        width: '480px',
        height: 'calc(100vh - 56px)',
        backgroundColor: 'var(--surface)',
        borderLeft: '1px solid var(--border)',
        animation: 'slideIn 200ms ease-out',
      }}
    >
      <style>
        {`
          @keyframes slideIn {
            from {
              transform: translateX(100%);
            }
            to {
              transform: translateX(0);
            }
          }
        `}
      </style>

      <div className="p-6">
        <button
          onClick={onClose}
          className="flex items-center gap-2 mb-4 text-sm hover:opacity-70 transition-opacity"
          style={{ color: 'var(--text-secondary)' }}
        >
          <ArrowLeft size={16} />
          Back
        </button>

        <h2 className="text-xl font-semibold mb-1" style={{ letterSpacing: '-0.02em' }}>
          {opportunity.title}
        </h2>
        <p className="text-sm mb-2" style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
          {opportunity.client_name || 'Unknown Client'} · {opportunity.region}
        </p>
        {opportunity.headcount > 1 && (
          <span
            className="inline-block px-2 py-0.5 rounded-full text-xs mb-4"
            style={{ backgroundColor: '#F3F4F6', color: '#6B7280' }}
          >
            Needs {opportunity.headcount}
          </span>
        )}

        <div className="mt-6 mb-4">
          <p
            className="text-xs uppercase tracking-wide"
            style={{ color: 'var(--text-secondary)', fontSize: '12px' }}
          >
            {isLoading ? 'Loading candidates...' : `${candidates.length} candidates matched`}
          </p>
        </div>

        {isLoading && (
          <div className="space-y-3">
            {Array.from({ length: 3 }).map((_, i) => (
              <div
                key={i}
                className="p-4 rounded-lg animate-pulse"
                style={{ backgroundColor: '#F5F5F5', height: '200px' }}
              />
            ))}
          </div>
        )}

        {isError && (
          <div className="flex flex-col items-center justify-center py-16">
            <UserX size={48} className="mb-4" style={{ color: 'var(--text-secondary)' }} />
            <p style={{ color: 'var(--text-secondary)' }}>Failed to load candidates</p>
          </div>
        )}

        {!isLoading && !isError && candidates.length === 0 && (
          <div className="flex flex-col items-center justify-center py-16">
            <UserX size={48} className="mb-4" style={{ color: 'var(--text-secondary)' }} />
            <p style={{ color: 'var(--text-secondary)' }}>No suitable candidates found</p>
          </div>
        )}

        {!isLoading && !isError && candidates.length > 0 && (
          <div>
            {candidates.map((candidate) => (
              <CandidateCard
                key={candidate.consultant_id}
                matchResult={candidate}
                hasRequiredCertifications={opportunity.required_certifications.length > 0}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
