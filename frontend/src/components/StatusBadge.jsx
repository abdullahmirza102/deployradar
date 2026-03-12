import clsx from 'clsx'

const styles = {
  pending: 'bg-gray-500/20 text-gray-200 border-gray-500/40',
  running: 'bg-sky-500/20 text-sky-200 border-sky-500/40 animate-pulse',
  success: 'bg-emerald-500/20 text-emerald-200 border-emerald-500/40',
  failed: 'bg-red-500/20 text-red-200 border-red-500/40',
  rolled_back: 'bg-amber-500/20 text-amber-200 border-amber-500/40',
  open: 'bg-red-500/20 text-red-200 border-red-500/40',
  investigating: 'bg-amber-500/20 text-amber-200 border-amber-500/40',
  resolved: 'bg-emerald-500/20 text-emerald-200 border-emerald-500/40',
  critical: 'bg-red-500/20 text-red-200 border-red-500/40',
  high: 'bg-orange-500/20 text-orange-200 border-orange-500/40',
  medium: 'bg-amber-500/20 text-amber-200 border-amber-500/40',
  low: 'bg-sky-500/20 text-sky-200 border-sky-500/40',
}

export function StatusBadge({ value }) {
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium uppercase tracking-wide',
        styles[value] || 'bg-slate-500/20 text-slate-200 border-slate-500/40'
      )}
    >
      {value?.replaceAll('_', ' ')}
    </span>
  )
}
