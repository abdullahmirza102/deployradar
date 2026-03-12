import { useEffect, useState } from 'react'

export function KpiCard({ title, value, suffix = '' }) {
  const [display, setDisplay] = useState(0)

  useEffect(() => {
    const target = Number(value || 0)
    const steps = 20
    let count = 0
    const interval = setInterval(() => {
      count += 1
      setDisplay((target * count) / steps)
      if (count >= steps) clearInterval(interval)
    }, 25)
    return () => clearInterval(interval)
  }, [value])

  return (
    <div className="card p-4">
      <p className="text-xs uppercase tracking-wider text-radar-muted">{title}</p>
      <p className="kpi-number mt-2 text-radar-text">
        {display.toFixed(0)}
        {suffix}
      </p>
    </div>
  )
}
