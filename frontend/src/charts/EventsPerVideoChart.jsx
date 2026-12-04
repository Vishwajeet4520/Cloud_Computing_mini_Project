import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

export function EventsPerVideoChart({ videos }) {
  const hasEvents = videos.some((v) => v.total_events > 0)

  return (
    <div className="rounded-2xl border border-slate-800/90 bg-navy-900/80 p-5">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-white">Events per Video</h3>
        <p className="text-xs text-slate-400">
          Processed playback activity across catalog videos
        </p>
      </div>

      <div className="h-64 w-full">
        {!hasEvents ? (
          <div className="flex h-full items-center justify-center text-xs text-slate-500">
            No processed video events yet.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={videos} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="video_id" tick={{ fill: '#94a3b8', fontSize: 11 }} />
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
              <Legend wrapperStyle={{ fontSize: '11px' }} />
              <Bar dataKey="started_count" name="Started" stackId="a" fill="#3b82f6" />
              <Bar dataKey="paused_count" name="Paused" stackId="a" fill="#f59e0b" />
              <Bar dataKey="resumed_count" name="Resumed" stackId="a" fill="#8b5cf6" />
              <Bar
                dataKey="completed_count"
                name="Completed"
                stackId="a"
                fill="#10b981"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  )
}
