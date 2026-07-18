/** Circular score gauge component */

interface ScoreGaugeProps {
  label: string
  score: number  // 0-100
  icon: string
}

export default function ScoreGauge({ label, score, icon }: ScoreGaugeProps) {
  const getColor = (s: number) => {
    if (s >= 70) return { ring: 'stroke-green-500', text: 'text-green-700', bg: 'stroke-green-100' }
    if (s >= 50) return { ring: 'stroke-yellow-500', text: 'text-yellow-700', bg: 'stroke-yellow-100' }
    return { ring: 'stroke-red-500', text: 'text-red-700', bg: 'stroke-red-100' }
  }

  const colors = getColor(score)
  const radius = 28
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (score / 100) * circumference

  return (
    <div className="flex flex-col items-center">
      <div className="relative w-20 h-20">
        <svg className="w-20 h-20 -rotate-90" viewBox="0 0 64 64">
          <circle cx="32" cy="32" r={radius} fill="none" strokeWidth="5" className={colors.bg} />
          <circle
            cx="32" cy="32" r={radius} fill="none" strokeWidth="5"
            className={colors.ring}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            style={{ transition: 'stroke-dashoffset 1s ease-out' }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-sm font-bold">{icon}</span>
        </div>
      </div>
      <div className={`text-lg font-bold mt-1 ${colors.text}`}>{score}</div>
      <div className="text-xs text-gray-400 text-center mt-0.5">{label}</div>
    </div>
  )
}
