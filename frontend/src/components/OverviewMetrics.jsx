import {
  Activity,
  Archive,
  CheckCircle,
  Clock,
  Inbox,
  Send,
  Users,
} from 'lucide-react'

function KpiCard({ title, value, subtitle, icon: Icon, accent = 'blue', alert = false }) {
  const accentMap = {
    blue: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
    violet: 'text-violet-400 bg-violet-500/10 border-violet-500/20',
    emerald: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
    amber: 'text-amber-400 bg-amber-500/10 border-amber-500/20',
    cyan: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20',
  }

  return (
    <div
      className={`rounded-2xl border p-4 transition-all ${
        alert
          ? 'bg-amber-950/20 border-amber-500/50 shadow-lg shadow-amber-500/10'
          : 'bg-navy-900/80 border-slate-800/90 hover:border-slate-700'
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-xs font-medium text-slate-400">{title}</p>
          <p className="mt-1.5 text-2xl font-bold tracking-tight text-white tabular-nums">
            {value}
          </p>
        </div>
        <div className={`rounded-xl border p-2.5 ${accentMap[accent]}`}>
          <Icon className="h-4 w-4" />
        </div>
      </div>
      <p className="mt-2 text-[11px] text-slate-400 truncate">{subtitle}</p>
    </div>
  )
}

export function OverviewMetrics({ overview }) {
  const data = overview || {
    total_events_generated: 0,
    total_events_processed: 0,
    pending_events_in_queue: 0,
    active_viewers: 0,
    total_archived_events: 0,
    processing_success_rate: 100,
    current_throughput_eps: 0,
    total_invalid_events: 0,
    avg_watch_duration_seconds: 0,
  }

  return (
    <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-6 gap-4">
      <KpiCard
        title="Events Generated"
        value={data.total_events_generated.toLocaleString()}
        subtitle="Published to SQS queue"
        icon={Send}
        accent="blue"
      />
      <KpiCard
        title="Events Processed"
        value={data.total_events_processed.toLocaleString()}
        subtitle={`${data.current_throughput_eps} events/sec current`}
        icon={Activity}
        accent="violet"
      />
      <KpiCard
        title="Pending in Queue"
        value={data.pending_events_in_queue.toLocaleString()}
        subtitle={
          data.pending_events_in_queue > 0
            ? 'Backlog waiting for consumer'
            : 'Queue empty / caught up'
        }
        icon={Inbox}
        accent="amber"
        alert={data.pending_events_in_queue > 0}
      />
      <KpiCard
        title="Active Viewers"
        value={data.active_viewers.toLocaleString()}
        subtitle={`Avg watch ${data.avg_watch_duration_seconds}s`}
        icon={Users}
        accent="cyan"
      />
      <KpiCard
        title="Archived Events"
        value={data.total_archived_events.toLocaleString()}
        subtitle="Stored as S3 JSON batches"
        icon={Archive}
        accent="emerald"
      />
      <KpiCard
        title="Success Rate"
        value={`${data.processing_success_rate}%`}
        subtitle={`${data.total_invalid_events} invalid quarantined`}
        icon={data.processing_success_rate >= 95 ? CheckCircle : Clock}
        accent="emerald"
      />
    </section>
  )
}
