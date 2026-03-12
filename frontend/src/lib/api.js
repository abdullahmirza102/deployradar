const API_BASE = '/api'

function cleanParams(params = {}) {
  return Object.fromEntries(
    Object.entries(params).filter(([, value]) => value !== '' && value !== null && value !== undefined)
  )
}

async function req(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })

  if (!response.ok) {
    const text = await response.text()
    throw new Error(text || `Request failed: ${response.status}`)
  }

  if (response.status === 204) {
    return null
  }
  return response.json()
}

export const api = {
  getOverview: () => req('/dashboard/overview'),
  getServices: () => req('/services'),
  getService: (id) => req(`/services/${id}`),
  getServiceHealthHistory: (id, hours = 24) => req(`/services/${id}/health-history?hours=${hours}`),
  createService: (payload) => req('/services', { method: 'POST', body: JSON.stringify(payload) }),
  getDeployments: (params = {}) => {
    const query = new URLSearchParams(cleanParams(params))
    return req(`/deployments?${query.toString()}`)
  },
  createDeployment: (payload) =>
    req('/deployments', { method: 'POST', body: JSON.stringify(payload) }),
  updateDeploymentStatus: (id, payload) =>
    req(`/deployments/${id}/status`, { method: 'PATCH', body: JSON.stringify(payload) }),
  rollbackDeployment: (id, payload) =>
    req(`/deployments/${id}/rollback`, { method: 'POST', body: JSON.stringify(payload) }),
  deploymentDiff: (id) => req(`/deployments/${id}/diff`),
  getIncidents: (params = {}) => {
    const query = new URLSearchParams(cleanParams(params))
    return req(`/incidents?${query.toString()}`)
  },
  updateIncident: (id, payload) => req(`/incidents/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  incidentTimeline: (id) => req(`/incidents/${id}/timeline`),
}
