export function HealthRing({ score }) {
  const radius = 32
  const circumference = 2 * Math.PI * radius
  const normalized = Math.max(0, Math.min(100, Number(score || 0)))
  const offset = circumference - (normalized / 100) * circumference

  let stroke = '#00ff88'
  if (normalized < 40) stroke = '#ff3b5c'
  else if (normalized < 70) stroke = '#ffb800'

  return (
    <div className="relative h-20 w-20">
      <svg className="h-20 w-20 -rotate-90" viewBox="0 0 80 80">
        <circle cx="40" cy="40" r={radius} stroke="#20335f" strokeWidth="8" fill="none" />
        <circle
          cx="40"
          cy="40"
          r={radius}
          stroke={stroke}
          strokeWidth="8"
          fill="none"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          className="transition-all duration-700 ease-out"
        />
      </svg>
      <span className="absolute inset-0 grid place-items-center text-sm font-semibold">{normalized.toFixed(0)}</span>
    </div>
  )
}
