import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts'

const COLORS = ['#3b82f6', '#f59e0b', '#8b5cf6', '#10b981']

export function EventTypePieChart({ eventTypes }) {
  const total = eventTypes.reduce((sum, item) => sum + item.count, 0)

  return (
    <div className="rounded-2xl border border-slate-800/90 bg-navy-900/80 p-5">
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-white">
          Event Type Distribution
        </h3>
        <p className="text-xs text-slate-400">
          Share of playback lifecycle actions
        </p>
      </div>

      {total === 0 ? (
        <div className="flex h-64 items-center justify-center text-xs text-slate-500">
          Awaiting processed events to compute distribution.
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 items-center gap-4">
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={eventTypes}
                  dataKey="count"
                  nameKey="event_type"
                  cx="50%"
                  cy="50%"
                  innerRadius={48}
                  outerRadius={78}
                  paddingAngle={3}
                >
                  {eventTypes.map((entry, idx) => (
                    <Cell
                      key={entry.event_type}
                      fill={COLORS[idx % COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0b1224',
                    borderColor: '#334155',
                    borderRadius: '0.75rem',
                    fontSize: '12px',
                    color: '#f8fafc',
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="space-y-2.5">
            {eventTypes.map((item, idx) => (
              <div
                key={item.event_type}
                className="flex items-center justify-between rounded-xl border border-slate-800/70 bg-navy-950/60 px-3 py-2 text-xs"
              >
                <span className="flex items-center gap-2 text-slate-200">
                  <span
                    className="h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: COLORS[idx % COLORS.length] }}
                  />
                  {item.event_type}
                </span>
                <span className="font-mono text-slate-300">
                  {item.count} ({item.percentage}%)
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
