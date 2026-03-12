import { useMemo, useState } from 'react'
import { BrowserRouter, Route, Routes, useParams } from 'react-router-dom'

import { Layout } from './components/Layout'
import { ToastProvider, useToasts } from './components/ToastProvider'
import { useLiveFeed } from './hooks/useLiveFeed'
import { CommandCenter } from './pages/CommandCenter'
import { DeploymentsPage } from './pages/DeploymentsPage'
import { IncidentsPage } from './pages/IncidentsPage'
import { InsightsPage } from './pages/InsightsPage'
import { ServiceDetail } from './pages/ServiceDetail'

function ServiceRoute() {
  const { id } = useParams()
  return <ServiceDetail serviceId={Number(id)} />
}

function AppShell() {
  const { addToast } = useToasts()
  const [feed, setFeed] = useState([])

  useLiveFeed((event) => {
    setFeed((prev) => [event, ...prev].slice(0, 20))
    if (event.message) addToast(event.message)
  })

  const memoFeed = useMemo(() => feed, [feed])

  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<CommandCenter feed={memoFeed} />} />
          <Route path="/services/:id" element={<ServiceRoute />} />
          <Route path="/deployments" element={<DeploymentsPage />} />
          <Route path="/incidents" element={<IncidentsPage />} />
          <Route path="/insights" element={<InsightsPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  )
}

export default function App() {
  return (
    <ToastProvider>
      <AppShell />
    </ToastProvider>
  )
}
