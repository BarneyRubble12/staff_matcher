interface ScoreBarProps {
  score: number
}

export function ScoreBar({ score }: ScoreBarProps) {
  const percentage = Math.round(score * 100)
  
  let color = 'var(--success)'
  if (percentage < 40) {
    color = 'var(--danger)'
  } else if (percentage < 70) {
    color = 'var(--warning)'
  }

  return (
    <div className="w-full">
      <div className="flex items-center gap-3">
        <div className="flex-grow h-1.5 rounded-full" style={{ backgroundColor: '#E5E5E5' }}>
          <div
            className="h-full rounded-full transition-all duration-300"
            style={{ 
              width: `${percentage}%`,
              backgroundColor: color
            }}
          />
        </div>
        <span className="text-sm font-medium" style={{ color, minWidth: '40px', textAlign: 'right' }}>
          {percentage}%
        </span>
      </div>
    </div>
  )
}
