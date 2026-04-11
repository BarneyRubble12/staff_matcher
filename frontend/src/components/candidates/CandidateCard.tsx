import { useState } from 'react'
import { ChevronDown, ChevronUp } from 'lucide-react'
import type { MatchResult } from '../../types'
import { ScoreBar } from './ScoreBar'
import { ScoreDimensions } from './ScoreDimensions'

interface CandidateCardProps {
  matchResult: MatchResult
  hasRequiredCertifications: boolean
}

export function CandidateCard({ matchResult, hasRequiredCertifications }: CandidateCardProps) {
  const [showRationale, setShowRationale] = useState(false)

  const availableDate = matchResult.available_date
    ? new Date(matchResult.available_date).toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
      })
    : null

  const getAvailabilityColor = () => {
    if (matchResult.availability_status === 'Available') return 'var(--success)'
    return 'var(--warning)'
  }

  const getAvailabilityText = () => {
    const status = matchResult.availability_status
    if (status === 'Available') {
      return availableDate ? `Available · ${availableDate}` : 'Available'
    }
    if (status === 'Available Soon') {
      return availableDate ? `Available soon · ${availableDate}` : 'Available soon'
    }
    if (status === 'On Assignment') {
      return availableDate ? `On assignment until ${availableDate}` : 'On assignment'
    }
    if (status === 'On Leave') {
      return availableDate ? `On leave until ${availableDate}` : 'On leave'
    }
    return status
  }

  const matchedSkills = matchResult.dimension_scores.skill_match?.details?.matched_skills as string[] ?? []
  const missingSkills = matchResult.dimension_scores.skill_match?.details?.missing_skills as string[] ?? []

  const [showAllMatched, setShowAllMatched] = useState(false)
  const [showAllMissing, setShowAllMissing] = useState(false)

  const displayedMatched = showAllMatched ? matchedSkills : matchedSkills.slice(0, 6)
  const displayedMissing = showAllMissing ? missingSkills : missingSkills.slice(0, 6)

  return (
    <div
      className="p-4 mb-3 rounded-lg"
      style={{
        backgroundColor: 'var(--surface)',
        border: '1px solid var(--border)',
        boxShadow: '0 1px 3px rgba(0,0,0,0.06)',
      }}
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex-grow">
          <div className="flex items-center gap-2 mb-1">
            <h3 className="font-semibold">{matchResult.consultant_name}</h3>
            <span
              className="px-2 py-0.5 rounded-full text-xs"
              style={{ backgroundColor: '#F3F4F6', color: '#6B7280' }}
            >
              {matchResult.dimension_scores.seniority_match?.details?.consultant_seniority as string ?? 'Unknown'}
            </span>
          </div>
          <p className="text-xs" style={{ color: 'var(--text-secondary)' }}>
            {matchResult.consultant_id}
          </p>
        </div>
      </div>

      <ScoreBar score={matchResult.final_score} />

      {matchedSkills.length > 0 && (
        <div className="mt-3">
          <p className="text-xs font-medium mb-1.5" style={{ color: 'var(--text-secondary)' }}>
            Matched
          </p>
          <div className="flex flex-wrap gap-1.5">
            {displayedMatched.map((skill) => (
              <span
                key={skill}
                className="px-2 py-0.5 rounded-full text-xs"
                style={{ backgroundColor: '#DCFCE7', color: '#16A34A' }}
              >
                {skill}
              </span>
            ))}
            {matchedSkills.length > 6 && !showAllMatched && (
              <button
                onClick={() => setShowAllMatched(true)}
                className="text-xs underline"
                style={{ color: 'var(--accent)' }}
              >
                + {matchedSkills.length - 6} more
              </button>
            )}
          </div>
        </div>
      )}

      {missingSkills.length > 0 && (
        <div className="mt-3">
          <p className="text-xs font-medium mb-1.5" style={{ color: 'var(--text-secondary)' }}>
            Missing
          </p>
          <div className="flex flex-wrap gap-1.5">
            {displayedMissing.map((skill) => (
              <span
                key={skill}
                className="px-2 py-0.5 rounded-full text-xs"
                style={{ backgroundColor: '#FEE2E2', color: '#DC2626' }}
              >
                {skill}
              </span>
            ))}
            {missingSkills.length > 6 && !showAllMissing && (
              <button
                onClick={() => setShowAllMissing(true)}
                className="text-xs underline"
                style={{ color: 'var(--accent)' }}
              >
                + {missingSkills.length - 6} more
              </button>
            )}
          </div>
        </div>
      )}

      <div className="mt-3">
        <p className="text-xs font-medium mb-1" style={{ color: 'var(--text-secondary)' }}>
          Available
        </p>
        <p className="text-xs" style={{ color: getAvailabilityColor() }}>
          {getAvailabilityText()}
        </p>
      </div>

      <button
        onClick={() => setShowRationale(!showRationale)}
        className="flex items-center gap-1 mt-3 text-xs"
        style={{ color: 'var(--text-secondary)' }}
      >
        {showRationale ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        {showRationale ? 'Hide rationale' : 'View rationale'}
      </button>

      {showRationale && (
        <div className="mt-3">
          <p
            className="text-xs italic pl-3"
            style={{
              color: 'var(--text-secondary)',
              borderLeft: '2px solid var(--border)',
              fontSize: '13px',
            }}
          >
            {matchResult.overall_rationale}
          </p>
          <ScoreDimensions matchResult={matchResult} hasRequiredCertifications={hasRequiredCertifications} />
        </div>
      )}
    </div>
  )
}
