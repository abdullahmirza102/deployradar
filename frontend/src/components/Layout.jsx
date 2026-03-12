import { NavLink } from 'react-router-dom'

const links = [
  { to: '/', label: 'Command Center' },
  { to: '/deployments', label: 'Deployments' },
  { to: '/incidents', label: 'Incidents' },
  { to: '/insights', label: 'Insights' },
]

export function Layout({ children }) {
  return (
    <div className="min-h-screen px-4 py-4 md:px-8">
      <header className="mb-6 flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold">DeployRadar</h1>
          <p className="text-sm text-radar-muted">Every deployment. Every incident. Total control.</p>
        </div>
        <div className="flex items-center gap-2 text-xs text-radar-muted">
          <span className="h-2 w-2 rounded-full bg-radar-healthy animate-pulseDot" /> Live
        </div>
      </header>
      <nav className="mb-6 flex flex-wrap gap-2">
        {links.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            className={({ isActive }) =>
              `rounded-lg border px-3 py-1.5 text-sm transition ${
                isActive
                  ? 'border-radar-healthy bg-radar-healthy/10 text-radar-healthy'
                  : 'border-[#2a3862] text-radar-muted hover:text-radar-text'
              }`
            }
          >
            {link.label}
          </NavLink>
        ))}
      </nav>
      {children}
    </div>
  )
}
