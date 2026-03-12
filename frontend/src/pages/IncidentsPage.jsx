import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { StatusBadge } from '../components/StatusBadge'
import { api } from '../lib/api'

const columns = ['open', 'investigating', 'resolved']

export function IncidentsPage() {
  const queryClient = useQueryClient()
  const [selected, setSelected] = useState(null)

  const { data: allIncidents = [] } = useQuery({
    queryKey: ['incidents', 'all'],
    queryFn: async () => {
      const [open, investigating, resolved] = await Promise.all([
        api.getIncidents({ status: 'open' }),
        api.getIncidents({ status: 'investigating' }),
        api.getIncidents({ status: 'resolved' }),
      ])
      return [...open, ...investigating, ...resolved]
    },
    refetchInterval: 30000,
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, payload }) => api.updateIncident(id, payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['incidents'] }),
  })

  const grouped = useMemo(() => {
    return columns.reduce((acc, status) => ({
      ...acc,
      [status]: allIncidents.filter((incident) => incident.status === status),
    }), {})
  }, [allIncidents])

  const mttrTrend = useMemo(() => {
    const resolved = allIncidents.filter((incident) => incident.status === 'resolved')
    return resolved.slice(-30).map((incident, i) => ({
      day: i + 1,
      mttr: incident.duration_minutes || 0,
    }))
  }, [allIncidents])

  return (
    <div className="space-y-4">
      <div className="card p-4">
        <h3 className="mb-3 font-semibold">MTTR Trend (30 points)</h3>
        <div className="h-56">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={mttrTrend}>
              <XAxis dataKey="day" />
              <YAxis />
              <Tooltip />
              <Line dataKey="mttr" stroke="#46c2ff" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        {columns.map((status) => (
          <div key={status} className="card p-3">
            <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide">{status}</h3>
            <div className="space-y-3">
              {grouped[status]?.map((incident) => (
                <button
                  key={incident.id}
                  className="w-full rounded-md border border-[#2a3862] bg-radar-panel2 p-3 text-left"
                  onClick={() => setSelected(incident)}
                >
                  <div className="mb-2 flex items-center justify-between">
                    <StatusBadge value={incident.severity} />
                    {incident.is_deployment_caused && <span>🚀</span>}
                  </div>
                  <p className="text-sm">{incident.title}</p>
                  <p className="text-xs text-radar-muted">Service #{incident.service_id}</p>
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>

      {selected && (
        <IncidentModal
          incident={selected}
          onClose={() => setSelected(null)}
          onSave={(payload) => updateMutation.mutate({ id: selected.id, payload })}
        />
      )}
    </div>
  )
}

function IncidentModal({ incident, onClose, onSave }) {
  const { data: timeline = [] } = useQuery({
    queryKey: ['incident-timeline', incident.id],
    queryFn: () => api.incidentTimeline(incident.id),
  })
  const [notes, setNotes] = useState(incident.resolution_notes || '')
  const [status, setStatus] = useState(incident.status)

  return (
    <div className="fixed inset-0 z-40 grid place-items-center bg-black/70 p-4">
      <div className="card w-full max-w-2xl p-4">
        <h3 className="mb-2 text-lg font-semibold">{incident.title}</h3>
        <p className="mb-3 text-sm text-radar-muted">{incident.root_cause_hint || incident.description}</p>
        <div className="mb-3">
          <label className="mb-1 block text-xs text-radar-muted">Status</label>
          <select
            className="w-full rounded-md border border-[#2a3862] bg-radar-panel2 px-3 py-2"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="open">Open</option>
            <option value="investigating">Investigating</option>
            <option value="resolved">Resolved</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-xs text-radar-muted">Resolution Notes</label>
          <textarea
            className="h-32 w-full rounded-md border border-[#2a3862] bg-radar-panel2 px-3 py-2"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
        </div>
        <div className="mt-3 rounded-md border border-[#2a3862] bg-radar-panel2 p-3">
          <p className="mb-2 text-xs uppercase text-radar-muted">Timeline</p>
          <div className="max-h-32 space-y-1 overflow-auto text-xs">
            {timeline.map((event, idx) => (
              <p key={`${event.created_at}-${idx}`}>{event.message}</p>
            ))}
            {!timeline.length && <p className="text-radar-muted">No timeline events yet.</p>}
          </div>
        </div>
        <div className="mt-4 flex justify-end gap-2">
          <button className="rounded-md border border-[#2a3862] px-3 py-1" onClick={onClose}>Close</button>
          <button
            className="rounded-md bg-radar-healthy px-3 py-1 font-semibold text-black"
            onClick={() => {
              onSave({ status, resolution_notes: notes })
              onClose()
            }}
          >
            Save
          </button>
        </div>
      </div>
    </div>
  )
}
