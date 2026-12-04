import { ActivityTimelineChart } from '../charts/ActivityTimelineChart'
import { EventTypePieChart } from '../charts/EventTypePieChart'
import { EventsPerVideoChart } from '../charts/EventsPerVideoChart'
import { QueueBacklogChart } from '../charts/QueueBacklogChart'
import { ThroughputChart } from '../charts/ThroughputChart'
import { Archive, Cpu, Layers, Terminal } from 'lucide-react'

export function LiveAnalyticsView({ videos, eventTypes, timeline }) {
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <ActivityTimelineChart timeline={timeline} />
        <ThroughputChart timeline={timeline} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
        <EventsPerVideoChart videos={videos} />
        <EventTypePieChart eventTypes={eventTypes} />
      </div>

      <div className="rounded-2xl border border-slate-800/90 bg-navy-900/80 p-5 overflow-x-auto">
        <h3 className="text-sm font-semibold text-white mb-3">
          Per-Video Breakdown Table
        </h3>
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-slate-400">
              <th className="py-2 pr-4">Video ID</th>
              <th className="py-2 pr-4">Title</th>
              <th className="py-2 pr-4">Total</th>
              <th className="py-2 pr-4">Started</th>
              <th className="py-2 pr-4">Paused</th>
              <th className="py-2 pr-4">Resumed</th>
              <th className="py-2 pr-4">Completed</th>
              <th className="py-2 pr-4">Unique Viewers</th>
              <th className="py-2">Avg Watch (s)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {videos.map((v) => (
              <tr key={v.video_id} className="text-slate-300 hover:bg-navy-800/40">
                <td className="py-2.5 pr-4 font-mono text-blue-300">{v.video_id}</td>
                <td className="py-2.5 pr-4 text-white font-medium">{v.title}</td>
                <td className="py-2.5 pr-4 font-mono">{v.total_events}</td>
                <td className="py-2.5 pr-4 font-mono">{v.started_count}</td>
                <td className="py-2.5 pr-4 font-mono">{v.paused_count}</td>
                <td className="py-2.5 pr-4 font-mono">{v.resumed_count}</td>
                <td className="py-2.5 pr-4 font-mono">{v.completed_count}</td>
                <td className="py-2.5 pr-4 font-mono">{v.unique_viewers}</td>
                <td className="py-2.5 font-mono">{v.avg_watch_duration}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export function EventProcessingView({ consumerStatus, onPause, onResume, busy }) {
  const logs = consumerStatus?.recent_logs || []
  const isPaused = consumerStatus?.is_paused

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-navy-900/80 p-4">
          <p className="text-xs text-slate-400">Worker State</p>
          <p className="mt-1 text-lg font-bold text-white capitalize flex items-center gap-2">
            <Cpu className="h-4 w-4 text-blue-400" />
            {consumerStatus?.status || 'unknown'}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-navy-900/80 p-4">
          <p className="text-xs text-slate-400">Batches Processed</p>
          <p className="mt-1 text-lg font-bold text-white font-mono">
            {consumerStatus?.batches_processed ?? 0}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-navy-900/80 p-4">
          <p className="text-xs text-slate-400">Last Batch Size</p>
          <p className="mt-1 text-lg font-bold text-white font-mono">
            {consumerStatus?.last_batch_size ?? 0} / {consumerStatus?.batch_size ?? 10}
          </p>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-navy-900/80 p-4">
          <p className="text-xs text-slate-400">Last Batch Latency</p>
          <p className="mt-1 text-lg font-bold text-white font-mono">
            {consumerStatus?.last_batch_duration_ms ?? 0} ms
          </p>
        </div>
      </div>

      <div className="rounded-2xl border border-slate-800 bg-navy-900/80 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Terminal className="h-4 w-4 text-violet-400" />
            SQS Batch Consumer Execution Log
          </h3>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={busy || isPaused}
              onClick={onPause}
              className="rounded-lg border border-amber-500/40 bg-amber-500/15 px-3 py-1.5 text-xs font-semibold text-amber-200 disabled:opacity-40"
            >
              Pause Worker
            </button>
            <button
              type="button"
              disabled={busy || !isPaused}
              onClick={onResume}
              className="rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3 py-1.5 text-xs font-semibold text-emerald-200 disabled:opacity-40"
            >
              Resume Worker
            </button>
          </div>
        </div>

        <div className="max-h-96 overflow-y-auto rounded-xl border border-slate-800 bg-navy-950 p-4 font-mono text-xs space-y-1.5">
          {logs.length === 0 ? (
            <p className="text-slate-500">No consumer logs recorded yet.</p>
          ) : (
            logs.map((line, idx) => (
              <div
                key={`${idx}-${line.slice(0, 16)}`}
                className={`${
                  line.includes('[ERROR]')
                    ? 'text-rose-400'
                    : line.includes('[WARN]')
                    ? 'text-amber-300'
                    : 'text-emerald-300/90'
                }`}
              >
                {line}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}

export function QueueMonitorView({ queueStatus, timeline }) {
  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-slate-800 bg-navy-900/80 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Layers className="h-4 w-4 text-blue-400" />
            Amazon SQS Queue Telemetry
          </h3>
          <span
            className={`rounded-full px-3 py-1 text-xs font-medium border ${
              queueStatus?.is_simulated
                ? 'bg-violet-500/15 text-violet-300 border-violet-500/30'
                : 'bg-blue-500/15 text-blue-300 border-blue-500/30'
            }`}
          >
            {queueStatus?.backend_label || 'Loading...'}
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
          <div className="rounded-xl border border-slate-800 bg-navy-950/70 p-3.5">
            <p className="text-slate-400">Available Messages</p>
            <p className="mt-1 text-xl font-bold text-amber-300 font-mono">
              {queueStatus?.approximate_messages_available ?? 0}
            </p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-navy-950/70 p-3.5">
            <p className="text-slate-400">In-Flight Messages</p>
            <p className="mt-1 text-xl font-bold text-blue-300 font-mono">
              {queueStatus?.approximate_messages_in_flight ?? 0}
            </p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-navy-950/70 p-3.5">
            <p className="text-slate-400">Total Enqueued</p>
            <p className="mt-1 text-xl font-bold text-white font-mono">
              {queueStatus?.total_enqueued ?? 0}
            </p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-navy-950/70 p-3.5">
            <p className="text-slate-400">Total Deleted (Acked)</p>
            <p className="mt-1 text-xl font-bold text-emerald-300 font-mono">
              {queueStatus?.total_deleted ?? 0}
            </p>
          </div>
        </div>

        <p className="mt-3 text-[11px] font-mono text-slate-400 break-all">
          Queue URL: {queueStatus?.queue_url || '—'}
        </p>
      </div>

      <QueueBacklogChart timeline={timeline} />
    </div>
  )
}

export function ArchiveStorageView({ archiveStats }) {
  const files = archiveStats?.recent_files || []
  const partitions = Object.entries(archiveStats?.date_partitions || {})

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-slate-800 bg-navy-900/80 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Archive className="h-4 w-4 text-emerald-400" />
            S3 Event Archive Storage
          </h3>
          <span
            className={`rounded-full px-3 py-1 text-xs font-medium border ${
              archiveStats?.is_simulated
                ? 'bg-violet-500/15 text-violet-300 border-violet-500/30'
                : 'bg-blue-500/15 text-blue-300 border-blue-500/30'
            }`}
          >
            {archiveStats?.backend_label || 'Loading...'}
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs mb-3">
          <div className="rounded-xl border border-slate-800 bg-navy-950/70 p-3.5">
            <p className="text-slate-400">Bucket Name</p>
            <p className="mt-1 text-sm font-semibold text-white font-mono">
              {archiveStats?.bucket_name || '—'}
            </p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-navy-950/70 p-3.5">
            <p className="text-slate-400">Archived Events</p>
            <p className="mt-1 text-xl font-bold text-emerald-300 font-mono">
              {archiveStats?.total_archived_events ?? 0}
            </p>
          </div>
          <div className="rounded-xl border border-slate-800 bg-navy-950/70 p-3.5">
            <p className="text-slate-400">Archive JSON Files</p>
            <p className="mt-1 text-xl font-bold text-blue-300 font-mono">
              {archiveStats?.total_archive_files ?? 0}
            </p>
          </div>
        </div>

        <p className="text-[11px] font-mono text-slate-400 break-all">
          Storage Path: {archiveStats?.storage_location || '—'}
        </p>

        {partitions.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            {partitions.map(([dateKey, count]) => (
              <span
                key={dateKey}
                className="rounded-lg border border-slate-700 bg-navy-950 px-2.5 py-1 text-[11px] font-mono text-slate-300"
              >
                {dateKey}: {count} events
              </span>
            ))}
          </div>
        )}
      </div>

      <div className="rounded-2xl border border-slate-800 bg-navy-900/80 p-5 overflow-x-auto">
        <h4 className="text-sm font-semibold text-white mb-3">
          Recent Archived Batch Files
        </h4>
        {files.length === 0 ? (
          <p className="text-xs text-slate-500">
            No archived JSON files yet. Generate events and let the consumer process a batch.
          </p>
        ) : (
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2 pr-4">Object Key</th>
                <th className="py-2 pr-4">Date Partition</th>
                <th className="py-2 pr-4">Events</th>
                <th className="py-2 pr-4">Size</th>
                <th className="py-2">Archived At (UTC)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {files.map((file) => (
                <tr key={file.key} className="text-slate-300">
                  <td className="py-2.5 pr-4 font-mono text-blue-300">{file.key}</td>
                  <td className="py-2.5 pr-4 font-mono">{file.date_partition}</td>
                  <td className="py-2.5 pr-4 font-mono">{file.event_count}</td>
                  <td className="py-2.5 pr-4 font-mono">{file.size_bytes} B</td>
                  <td className="py-2.5 font-mono text-slate-400">{file.archived_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
