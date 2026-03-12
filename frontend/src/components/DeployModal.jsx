import { useState } from 'react'

export function DeployModal({ service, onClose, onSubmit }) {
  const [version, setVersion] = useState('')
  const [deployedBy, setDeployedBy] = useState('')

  return (
    <div className="fixed inset-0 z-40 grid place-items-center bg-black/70 p-4">
      <div className="card w-full max-w-md p-4">
        <h3 className="mb-4 text-lg font-semibold">Deploy to {service.name}</h3>
        <div className="space-y-3">
          <input
            className="w-full rounded-md border border-[#2a3862] bg-radar-panel2 px-3 py-2"
            placeholder="Version (e.g. v2.4.1)"
            value={version}
            onChange={(e) => setVersion(e.target.value)}
          />
          <input
            className="w-full rounded-md border border-[#2a3862] bg-radar-panel2 px-3 py-2"
            placeholder="Deployed by"
            value={deployedBy}
            onChange={(e) => setDeployedBy(e.target.value)}
          />
        </div>
        <div className="mt-4 flex justify-end gap-2">
          <button className="rounded-md border border-[#2a3862] px-3 py-1" onClick={onClose}>
            Cancel
          </button>
          <button
            className="rounded-md bg-radar-healthy px-3 py-1 font-semibold text-black"
            onClick={() => onSubmit({ version, deployed_by: deployedBy })}
            disabled={!version}
          >
            Deploy
          </button>
        </div>
      </div>
    </div>
  )
}
