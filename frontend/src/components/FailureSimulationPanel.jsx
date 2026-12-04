import {
  AlertTriangle,
  Flame,
  Pause,
  Play,
  RotateCcw,
  ShieldAlert,
} from 'lucide-react'

export function FailureSimulationPanel({
  consumerStatus,
  queueStatus,
  onPause,
  onResume,
  onBurst,
  onReset,
  busy,
}) {
  const isPaused = consumerStatus?.is_paused
  const pending = queueStatus?.approximate_messages_available || 0

  return (
    <div className="rounded-2xl border border-violet-500/30 bg-gradient-to-br from-navy-900 via-navy-900 to-violet-950/20 p-5">
      <div className="flex items-start justify-between gap-3 mb-4">
        <div>
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-violet-400" />
            Failure & Traffic Spike Simulation
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Pause SQS consumption, inject sudden bursts, and observe backlog recovery
          </p>
        </div>

        <span
          className={`rounded-full px-2.5 py-1 text-[11px] font-semibold border ${
            isPaused
              ? 'bg-amber-500/15 text-amber-300 border-amber-500/40'
              : pending > 0
              ? 'bg-blue-500/15 text-blue-300 border-blue-500/40'
              : 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
          }`}
        >
          {isPaused
            ? 'Consumer Paused'
            : pending > 0
            ? 'Draining Backlog'
            : 'Healthy & Active'}
        </span>
      </div>

      {isPaused && (
        <div className="mb-4 flex items-center gap-2.5 rounded-xl border border-amber-500/30 bg-amber-500/10 px-3.5 py-2.5 text-xs text-amber-200">
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" />
          <span>
            Background worker is genuinely paused. New events remain queued in SQS (
            <strong className="font-semibold">{pending} pending</strong>) until resumed.
          </span>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
        <button
          type="button"
          disabled={busy || isPaused}
          onClick={onPause}
          className="flex items-center justify-center gap-2 rounded-xl border border-amber-500/40 bg-amber-500/15 hover:bg-amber-500/25 disabled:opacity-40 px-4 py-2.5 text-xs font-semibold text-amber-200 transition-colors"
        >
          <Pause className="h-4 w-4" />
          1. Pause Consumer
        </button>

        <button
          type="button"
          disabled={busy}
          onClick={() => onBurst(100)}
          className="flex items-center justify-center gap-2 rounded-xl border border-rose-500/40 bg-rose-500/15 hover:bg-rose-500/25 disabled:opacity-40 px-4 py-2.5 text-xs font-semibold text-rose-200 transition-colors"
        >
          <Flame className="h-4 w-4" />
          2. Generate Traffic Burst (100)
        </button>

        <button
          type="button"
          disabled={busy || !isPaused}
          onClick={onResume}
          className="flex items-center justify-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/15 hover:bg-emerald-500/25 disabled:opacity-40 px-4 py-2.5 text-xs font-semibold text-emerald-200 transition-colors"
        >
          <Play className="h-4 w-4" />
          3. Resume Consumer
        </button>

        <button
          type="button"
          disabled={busy}
          onClick={onReset}
          className="flex items-center justify-center gap-2 rounded-xl border border-slate-700 bg-navy-800/90 hover:bg-slate-800 disabled:opacity-40 px-4 py-2.5 text-xs font-semibold text-slate-200 transition-colors"
        >
          <RotateCcw className="h-4 w-4" />
          4. Reset Simulation
        </button>
      </div>

      <div className="mt-4 rounded-xl border border-slate-800/80 bg-navy-950/70 p-3 text-[11px] text-slate-400">
        <span className="font-semibold text-slate-300">Batch Config:</span>{' '}
        Batch size <span className="text-blue-300 font-mono">{consumerStatus?.batch_size ?? 10}</span>{' '}
        • Poll interval{' '}
        <span className="text-blue-300 font-mono">
          {consumerStatus?.poll_interval_seconds ?? 0.75}s
        </span>{' '}
        • Batches processed{' '}
        <span className="text-violet-300 font-mono">
          {consumerStatus?.batches_processed ?? 0}
        </span>
      </div>
    </div>
  )
}
