import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { DeployModal } from '../components/DeployModal'
import { StatusBadge } from '../components/StatusBadge'
import { api } from '../lib/api'

export function ServiceDetail({ serviceId }) {
  const queryClient = useQueryClient()
  const [openDeploy, setOpenDeploy] = useState(false)

  const { data: service } = useQuery({
    queryKey: ['service', serviceId],
    queryFn: () => api.getService(serviceId),
    enabled: Boolean(serviceId),
    refetchInterval: 30000,
  })

  const { data: history = [] } = useQuery({
    queryKey: ['service-health', serviceId],
    queryFn: () => api.getServiceHealthHistory(serviceId, 24),
    enabled: Boolean(serviceId),
    refetchInterval: 30000,
  })

  const deployMutation = useMutation({
    mutationFn: (payload) =>
      api.createDeployment({
        service_id: serviceId,
        version: payload.version,
        deployed_by: payload.deployed_by,
        status: 'pending',
        environment: 'production',
        deploy_source: 'manual',
      }),
    onSuccess: () => {
      setOpenDeploy(false)
      queryClient.invalidateQueries({ queryKey: ['service', serviceId] })
      queryClient.invalidateQueries({ queryKey: ['deployments'] })
    },
  })

  if (!service) {
    return <div className="text-sm text-radar-muted">Loading service...</div>
  }

  return (
    <div className="space-y-4">
      <div className="card flex flex-col gap-3 p-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-xl font-semibold">{service.name}</h2>
          <p className="text-radar-muted">{service.language} • {service.team}</p>
        </div>
        <button
          className="rounded-md bg-radar-healthy px-3 py-2 font-semibold text-black"
          onClick={() => setOpenDeploy(true)}
        >
          Deploy to this service
        </button>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card p-4">
          <h3 className="mb-3 font-semibold">Health Score History (24h)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={history}>
                <XAxis dataKey="checked_at" hide />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Line type="monotone" dataKey="health_score" stroke="#00ff88" dot={false} strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-4">
          <h3 className="mb-3 font-semibold">Health Metrics</h3>
          <div className="grid gap-3 sm:grid-cols-2">
            <Metric title="Response Time" data={history} keyName="response_time_ms" color="#46c2ff" />
            <Metric title="Error Rate" data={history} keyName="error_rate_percent" color="#ff3b5c" />
            <Metric title="CPU" data={history} keyName="cpu_percent" color="#ffb800" />
            <Metric title="Memory" data={history} keyName="memory_percent" color="#00ff88" />
          </div>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card p-4">
          <h3 className="mb-3 font-semibold">Deployment Timeline</h3>
          <div className="relative space-y-3 pl-6">
            <div className="absolute bottom-0 left-2 top-0 w-px bg-[#2e4372]" />
            {service.recent_deployments.map((item) => (
              <div
                key={item.id}
                className={`relative rounded-md border p-3 ${item.caused_incident ? 'border-radar-down/60 bg-radar-down/10' : 'border-[#2a3862] bg-radar-panel2'}`}
              >
                <span className="absolute -left-[19px] top-4 h-3 w-3 rounded-full bg-radar-info" />
                <div className="flex items-center justify-between">
                  <p className="font-mono text-sm">{item.version}</p>
                  <StatusBadge value={item.status} />
                </div>
                <p className="text-xs text-radar-muted">{item.deployed_by || 'unknown'} • {item.duration_seconds || 0}s</p>
              </div>
            ))}
          </div>
        </div>

        <div className="card p-4">
          <h3 className="mb-3 font-semibold">Active Incidents</h3>
          <div className="space-y-3">
            {service.active_incidents.map((incident) => (
              <div key={incident.id} className="rounded-md border border-[#2a3862] bg-radar-panel2 p-3">
                <p>{incident.title}</p>
                <div className="mt-2 flex items-center gap-2">
                  <StatusBadge value={incident.severity} />
                  <StatusBadge value={incident.status} />
                </div>
              </div>
            ))}
            {!service.active_incidents.length && <p className="text-sm text-radar-muted">No active incidents.</p>}
          </div>
        </div>
      </div>

      {openDeploy && (
        <DeployModal
          service={service}
          onClose={() => setOpenDeploy(false)}
          onSubmit={(payload) => deployMutation.mutate(payload)}
        />
      )}
    </div>
  )
}

function Metric({ title, data, keyName, color }) {
  const latest = data[data.length - 1]?.[keyName] ?? 0
  return (
    <div className="rounded-md border border-[#2a3862] bg-radar-panel2 p-3">
      <p className="text-xs text-radar-muted">{title}</p>
      <p className="font-mono text-lg">{Number(latest).toFixed(2)}</p>
      <div className="h-20">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data}>
            <Line type="monotone" dataKey={keyName} stroke={color} dot={false} strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
