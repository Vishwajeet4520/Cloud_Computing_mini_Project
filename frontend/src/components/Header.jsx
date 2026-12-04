import { CheckCircle2, Cloud, Database, PauseCircle, PlayCircle, WifiOff } from 'lucide-react'

function StatusPill({ icon: Icon, label, value, tone }) {
  const styles = {
    emerald: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
    blue: 'bg-blue-500/10 text-blue-300 border-blue-500/30',
    amber: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
    rose: 'bg-rose-500/10 text-rose-300 border-rose-500/30',
    violet: 'bg-violet-500/10 text-violet-300 border-violet-500/30',
  }

  return (
    <div
      className={`inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium ${
        styles[tone] || styles.blue
      }`}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" />
      <span className="text-slate-400">{label}:</span>
      <span className="font-semibold">{value}</span>
    </div>
  )
}

export function Header({ health, consumerStatus, isConnected, lastUpdated }) {
  const sqsSimulated = health?.sqs?.is_simulated
  const s3Simulated = health?.s3?.is_simulated
  const paused = consumerStatus?.is_paused

  return (
    <header className="border-b border-slate-800/80 bg-navy-900/60 backdrop-blur-md px-6 py-4">
      <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
        <div>
          <div className="flex items-center gap-2.5">
            <h2 className="text-xl font-semibold tracking-tight text-white">
              Real-Time Streaming Analytics Platform
            </h2>
            <span className="rounded-md bg-violet-500/15 px-2 py-0.5 text-[11px] font-medium text-violet-300 border border-violet-500/30">
              Live Telemetry
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            SQS Event Ingestion, Batch Processing & S3 Archival Monitor
            {lastUpdated ? ` • Last synced ${lastUpdated}` : ''}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <StatusPill
            icon={isConnected ? CheckCircle2 : WifiOff}
            label="Backend"
            value={isConnected ? 'Connected' : 'Disconnected'}
            tone={isConnected ? 'emerald' : 'rose'}
          />
          <StatusPill
            icon={Cloud}
            label="SQS"
            value={
              health
                ? sqsSimulated
                  ? 'Simulated Local SQS'
                  : 'Floci AWS SQS'
                : 'Checking...'
            }
            tone={sqsSimulated ? 'violet' : 'blue'}
          />
          <StatusPill
            icon={Database}
            label="S3"
            value={
              health
                ? s3Simulated
                  ? 'Simulated Local S3'
                  : 'Floci AWS S3'
                : 'Checking...'
            }
            tone={s3Simulated ? 'violet' : 'blue'}
          />
          <StatusPill
            icon={paused ? PauseCircle : PlayCircle}
            label="Consumer"
            value={paused ? 'Paused' : consumerStatus?.status === 'running' ? 'Running' : 'Starting'}
            tone={paused ? 'amber' : 'emerald'}
          />
        </div>
      </div>
    </header>
  )
}
