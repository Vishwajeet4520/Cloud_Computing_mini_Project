import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

export function QueueBacklogChart({ timeline }) {
  return (
    <div className="rounded-2xl border border-slate-800/90 bg-navy-900/80 p-5">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-white">
          Queue Backlog Over Time
        </h3>
        <p className="text-xs text-slate-400">
          SQS queue depth during normal flow, pause spikes, and batch recovery
        </p>
      </div>

      <div className="h-64 w-full">
        {timeline.length === 0 ? (
          <div className="flex h-full items-center justify-center text-xs text-slate-500">
            Queue depth telemetry will appear as events enter SQS.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={timeline} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
              <defs>
                <linearGradient id="backlogGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.45} />
                  <stop offset="95%" stopColor="#f59e0b" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="label" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} allowDecimals={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0b1224',
                  borderColor: '#334155',
                  borderRadius: '0.75rem',
                  fontSize: '12px',
                  color: '#f8fafc',
                }}
              />
              <Area
                type="monotone"
                dataKey="queue_backlog"
                name="Pending Messages"
                stroke="#f59e0b"
                strokeWidth={2.5}
                fillOpacity={1}
                fill="url(#backlogGrad)"
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  )
}
