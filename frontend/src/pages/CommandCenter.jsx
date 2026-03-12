import { useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { HealthRing } from '../components/HealthRing'
import { KpiCard } from '../components/KpiCard'
import { api } from '../lib/api'

function iconFor(type) {
  if (type.includes('incident')) return '🔥'
  if (type.includes('rollback')) return '⏪'
  if (type.includes('health')) return '✅'
  return '🚀'
}

export function CommandCenter({ feed }) {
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
  const { data: incidents = [] } = useQuery({
    queryKey: ['incidents', 'open'],
    queryFn: () => api.getIncidents({ status: 'open' }),
    refetchInterval: 30000,
  })

  const criticalIncidents = useMemo(
    () => incidents.filter((incident) => incident.severity === 'critical'),
    [incidents]
  )

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
      <section className="space-y-4">
        {criticalIncidents.map((incident) => (
          <div key={incident.id} className="rounded-lg border border-radar-down/40 bg-radar-down/10 p-3 text-sm">
            <strong>Critical:</strong> {incident.title}
          </div>
        ))}

        <div className="card grid gap-3 p-4 sm:grid-cols-3">
          <div>
            <p className="text-xs uppercase text-radar-muted">Healthy</p>
            <p className="text-xl font-semibold text-radar-healthy">{overview?.healthy_count || 0}</p>
          </div>
          <div>
            <p className="text-xs uppercase text-radar-muted">Degraded</p>
            <p className="text-xl font-semibold text-radar-degraded">{overview?.degraded_count || 0}</p>
          </div>
          <div>
            <p className="text-xs uppercase text-radar-muted">Down</p>
            <p className="text-xl font-semibold text-radar-down">{overview?.down_count || 0}</p>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <KpiCard title="Deployments Today" value={overview?.deployments_today || 0} />
          <KpiCard title="Open Incidents" value={incidents.length} />
          <KpiCard title="Success Rate (7d)" value={overview?.deployment_success_rate_7d || 0} suffix="%" />
          <KpiCard title="Avg MTTR" value={overview?.mttr_minutes || 0} suffix="m" />
        </div>

        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {services.map((service) => (
            <Link to={`/services/${service.id}`} key={service.id} className="card p-4 transition hover:border-radar-healthy/50">
              <div className="mb-2 flex items-center justify-between">
                <h3 className="font-semibold">{service.name}</h3>
                <span className="text-xs text-radar-muted">{service.team}</span>
              </div>
              <div className="flex items-center justify-between">
                <HealthRing score={service.health_score} />
                <div className="text-right text-xs text-radar-muted">
                  <p>v<span className="font-mono text-radar-text">{service.current_version || 'n/a'}</span></p>
                  <p>{service.health_status}</p>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </section>

      <aside className="card h-fit p-4">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide">Live Activity Feed</h2>
        <div className="space-y-2 text-sm">
          {feed.map((event, idx) => (
            <div key={`${event.created_at}-${idx}`} className="rounded-md bg-radar-panel2 p-2">
              <div className="flex items-center justify-between gap-2">
                <span>{iconFor(event.event_type)} {event.message}</span>
              </div>
            </div>
          ))}
          {!feed.length && <p className="text-radar-muted">Waiting for events...</p>}
        </div>
      </aside>
    </div>
  )
}
