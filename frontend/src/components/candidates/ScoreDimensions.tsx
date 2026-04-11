import type { MatchResult } from '../../types'

interface ScoreDimensionsProps {
  matchResult: MatchResult
  hasRequiredCertifications: boolean
}

export function ScoreDimensions({ matchResult, hasRequiredCertifications }: ScoreDimensionsProps) {
  const dimensions = [
    { label: 'Skills', score: matchResult.dimension_scores.skill_match?.score ?? 0 },
    { label: 'Seniority', score: matchResult.dimension_scores.seniority_match?.score ?? 0 },
    { 
      label: 'Certs', 
      score: hasRequiredCertifications ? (matchResult.dimension_scores.cert_match?.score ?? 0) : null 
    },
    { label: 'Availability', score: matchResult.dimension_scores.availability_match?.score ?? 0 },
    { label: 'Semantic', score: matchResult.dimension_scores.semantic_match?.score ?? 0 },
  ]

  return (
    <div className="space-y-2 mt-3">
      {dimensions.map((dim) => (
        <div key={dim.label} className="flex items-center gap-3">
          <span className="text-xs" style={{ width: '90px', color: 'var(--text-secondary)' }}>
            {dim.label}
          </span>
          {dim.score === null ? (
            <span className="text-xs" style={{ color: 'var(--text-secondary)' }}>N/A</span>
          ) : (
            <>
              <div className="flex-grow h-1 rounded-full" style={{ backgroundColor: '#E5E5E5' }}>
                <div
                  className="h-full rounded-full"
                  style={{ 
                    width: `${Math.round(dim.score * 100)}%`,
                    backgroundColor: 'var(--accent)'
                  }}
                />
              </div>
              <span className="text-xs" style={{ width: '36px', textAlign: 'right', color: 'var(--text-secondary)' }}>
                {Math.round(dim.score * 100)}%
              </span>
            </>
          )}
        </div>
      ))}
    </div>
  )
}
