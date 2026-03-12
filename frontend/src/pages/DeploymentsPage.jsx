import { Fragment, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { StatusBadge } from '../components/StatusBadge'
import { api } from '../lib/api'

export function DeploymentsPage() {
  const queryClient = useQueryClient()
  const [expanded, setExpanded] = useState(null)
  const [filters, setFilters] = useState({ env: '', status: '', service_id: '' })

  const { data: deployments = [] } = useQuery({
    queryKey: ['deployments', filters],
    queryFn: () => api.getDeployments({ ...filters, limit: 100 }),
    refetchInterval: 30000,
  })

  const rollbackMutation = useMutation({
    mutationFn: (deploymentId) => api.rollbackDeployment(deploymentId, { triggered_by: 'ui-user' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['deployments'] }),
  })

  const perDay = useMemo(() => {
    const map = new Map()
    deployments.forEach((deployment) => {
      const key = new Date(deployment.started_at).toISOString().slice(0, 10)
      const existing = map.get(key) || { day: key, success: 0, failed: 0, running: 0 }
      if (deployment.status === 'success') existing.success += 1
      else if (deployment.status === 'failed') existing.failed += 1
      else existing.running += 1
      map.set(key, existing)
    })
    return [...map.values()].slice(-14)
  }, [deployments])

  return (
    <div className="space-y-4">
      <div className="card p-4">
        <h2 className="mb-3 text-lg font-semibold">Deployments per day (14d)</h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={perDay}>
              <XAxis dataKey="day" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="success" stackId="a" fill="#00ff88" />
              <Bar dataKey="failed" stackId="a" fill="#ff3b5c" />
              <Bar dataKey="running" stackId="a" fill="#46c2ff" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card p-4">
        <div className="mb-3 grid gap-2 md:grid-cols-3">
          <input
            className="rounded-md border border-[#2a3862] bg-radar-panel2 px-3 py-2"
            placeholder="Service ID"
            onChange={(e) => setFilters((f) => ({ ...f, service_id: e.target.value }))}
          />
          <select
            className="rounded-md border border-[#2a3862] bg-radar-panel2 px-3 py-2"
            onChange={(e) => setFilters((f) => ({ ...f, env: e.target.value }))}
          >
            <option value="">All envs</option>
            <option value="production">production</option>
            <option value="staging">staging</option>
            <option value="development">development</option>
          </select>
          <select
            className="rounded-md border border-[#2a3862] bg-radar-panel2 px-3 py-2"
            onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
          >
            <option value="">All status</option>
            <option value="pending">pending</option>
            <option value="running">running</option>
            <option value="success">success</option>
            <option value="failed">failed</option>
            <option value="rolled_back">rolled_back</option>
          </select>
        </div>

        <div className="overflow-auto">
          <table className="w-full min-w-[900px] text-left text-sm">
            <thead className="text-radar-muted">
              <tr>
                <th className="pb-2">Service</th>
                <th className="pb-2">Env</th>
                <th className="pb-2">Status</th>
                <th className="pb-2">Deployed By</th>
                <th className="pb-2">Time</th>
                <th className="pb-2">Duration</th>
                <th className="pb-2">Actions</th>
              </tr>
            </thead>
            <tbody>
              {deployments.map((deployment) => (
                <Fragment key={deployment.id}>
                  <tr key={deployment.id} className="border-t border-[#27365f]">
                    <td className="py-2 font-mono">#{deployment.service_id}</td>
                    <td>{deployment.environment}</td>
                    <td><StatusBadge value={deployment.status} /></td>
                    <td>{deployment.deployed_by || 'unknown'}</td>
                    <td>{new Date(deployment.started_at).toLocaleString()}</td>
                    <td>{deployment.duration_seconds || '-'}s</td>
                    <td className="flex gap-2 py-2">
                      <button className="rounded border border-[#2a3862] px-2 py-1" onClick={() => setExpanded(expanded === deployment.id ? null : deployment.id)}>Details</button>
                      {deployment.status === 'success' && (
                        <button
                          className="rounded border border-amber-400/40 px-2 py-1 text-amber-300"
                          onClick={() => {
                            if (window.confirm('Trigger rollback for this deployment?')) {
                              rollbackMutation.mutate(deployment.id)
                            }
                          }}
                        >
                          Rollback
                        </button>
                      )}
                    </td>
                  </tr>
                  {expanded === deployment.id && (
                    <tr>
                      <td colSpan="7" className="rounded-md bg-radar-panel2 p-3">
                        <p><strong>Commit:</strong> {deployment.commit_message || '-'}</p>
                        <p><strong>Branch:</strong> <span className="font-mono">{deployment.branch || '-'}</span></p>
                        <p><strong>Config Changes:</strong> <span className="font-mono">{JSON.stringify(deployment.config_changes || {})}</span></p>
                      </td>
                    </tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
