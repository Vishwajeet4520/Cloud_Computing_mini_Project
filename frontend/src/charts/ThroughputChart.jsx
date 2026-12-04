import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

export function ThroughputChart({ timeline }) {
  return (
    <div className="rounded-2xl border border-slate-800/90 bg-navy-900/80 p-5">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-white">
          Processing Throughput Over Time
        </h3>
        <p className="text-xs text-slate-400">
          Consumer processing rate in events/second (EPS)
        </p>
      </div>

      <div className="h-64 w-full">
        {timeline.length === 0 ? (
          <div className="flex h-full items-center justify-center text-xs text-slate-500">
            Throughput telemetry will populate once batches are consumed.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={timeline} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="label" tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#0b1224',
                  borderColor: '#334155',
                  borderRadius: '0.75rem',
                  fontSize: '12px',
                  color: '#f8fafc',
                }}
              />
              <Line
                type="monotone"
                dataKey="throughput_eps"
                name="Throughput (events/s)"
                stroke="#10b981"
                strokeWidth={2.5}
                dot={false}
              />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  )
}
