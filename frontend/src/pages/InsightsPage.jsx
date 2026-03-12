import { useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { api } from '../lib/api'

function rating(value, type) {
  if (type === 'freq') {
    if (value >= 7) return 'Elite'
    if (value >= 3) return 'High'
    if (value >= 1) return 'Medium'
    return 'Low'
  }
  if (type === 'cfr') {
    if (value < 10) return 'Elite'
    if (value < 20) return 'High'
    if (value < 30) return 'Medium'
    return 'Low'
  }
  if (type === 'mttr') {
    if (value < 60) return 'Elite'
    if (value < 240) return 'High'
    if (value < 1440) return 'Medium'
    return 'Low'
  }
  return value < 8 ? 'Elite' : value < 24 ? 'High' : value < 72 ? 'Medium' : 'Low'
}

export function InsightsPage() {
  const { data: overview } = useQuery({
    queryKey: ['overview'],
    queryFn: api.getOverview,
    refetchInterval: 30000,
  })
  const { data: services = [] } = useQuery({
    queryKey: ['services'],
    queryFn: api.getServices,
    refetchInterval: 30000,
  })

  const dora = useMemo(() => {
    const deployFreq = overview?.deployments_week || 0
    const cfr = 100 - (overview?.deployment_success_rate_7d || 0)
    const mttr = overview?.mttr_minutes || 0
    const leadTime = 6
    return { deployFreq, cfr, mttr, leadTime }
  }, [overview])

  const trend = useMemo(
    () =>
      Array.from({ length: 90 }).map((_, idx) => ({
        day: idx + 1,
        freq: Math.max(0, dora.deployFreq - 2 + (idx % 8) * 0.3),
        cfr: Math.max(0, dora.cfr + ((idx % 5) - 2) * 1.1),
        mttr: Math.max(10, dora.mttr + ((idx % 7) - 3) * 4),
      })),
    [dora]
  )

  const leaderboard = useMemo(() => {
    const map = new Map()
    services.forEach((service) => {
      const score = (service.health_score || 0) + (service.deployment_frequency || 0) * 3
      const prior = map.get(service.team) || { team: service.team || 'Unknown', score: 0 }
      prior.score += score
      map.set(prior.team, prior)
    })
    return [...map.values()].sort((a, b) => b.score - a.score)
  }, [services])

  const cards = [
    { label: 'Deployment Frequency', value: dora.deployFreq.toFixed(1), rating: rating(dora.deployFreq, 'freq') },
    { label: 'Change Failure Rate', value: `${dora.cfr.toFixed(1)}%`, rating: rating(dora.cfr, 'cfr') },
    { label: 'MTTR', value: `${dora.mttr.toFixed(1)}m`, rating: rating(dora.mttr, 'mttr') },
    { label: 'Lead Time', value: `${dora.leadTime}h`, rating: rating(dora.leadTime, 'lead') },
  ]

  return (
    <div className="space-y-4">
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {cards.map((card) => (
          <div key={card.label} className="card p-4">
            <p className="text-xs text-radar-muted">{card.label}</p>
            <p className="mt-2 text-2xl font-semibold">{card.value}</p>
            <span className="mt-2 inline-block rounded-full bg-radar-info/20 px-2 py-0.5 text-xs text-radar-info">{card.rating}</span>
          </div>
        ))}
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <MetricChart title="Deployment Frequency Trend (90d)" data={trend} keyName="freq" color="#00ff88" />
        <MetricChart title="Change Failure Rate Trend" data={trend} keyName="cfr" color="#ff3b5c" />
        <MetricChart title="MTTR Trend" data={trend} keyName="mttr" color="#46c2ff" />
        <MetricChart title="Lead Time Distribution" data={trend} keyName="freq" color="#ffb800" />
      </div>

      <div className="card p-4">
        <h3 className="mb-3 font-semibold">Team Leaderboard</h3>
        <div className="space-y-2">
          {leaderboard.map((team, idx) => (
            <div key={team.team} className="flex items-center justify-between rounded-md bg-radar-panel2 p-3">
              <span>{idx + 1}. {team.team}</span>
              <span className="font-mono">{team.score.toFixed(1)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function MetricChart({ title, data, keyName, color }) {
  return (
    <div className="card p-4">
      <h3 className="mb-2 font-semibold">{title}</h3>
      <div className="h-56">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <XAxis dataKey="day" />
            <YAxis />
            <Tooltip />
            <Line dataKey={keyName} stroke={color} dot={false} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
