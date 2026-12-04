import {
  Activity,
  Archive,
  Cpu,
  Layers,
  LayoutDashboard,
  Radio,
} from 'lucide-react'

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'analytics', label: 'Live Analytics', icon: Activity },
  { id: 'processing', label: 'Event Processing', icon: Cpu },
  { id: 'queue', label: 'Queue Monitor', icon: Layers },
  { id: 'archive', label: 'Archive Storage', icon: Archive },
]

export function Sidebar({ activeTab, onSelectTab, pendingCount, isPaused }) {
  return (
    <aside className="w-full lg:w-64 shrink-0 border-b lg:border-b-0 lg:border-r border-slate-800/80 bg-navy-900/90 backdrop-blur-md">
      <div className="flex items-center gap-3 px-5 py-5 border-b border-slate-800/80">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-violet-600 shadow-lg shadow-blue-500/20">
          <Radio className="h-5 w-5 text-white" />
        </div>
        <div>
          <h1 className="text-base font-semibold tracking-tight text-white">
            StreamPulse
          </h1>
          <p className="text-xs text-slate-400">Media Cloud Analytics</p>
        </div>
      </div>

      <nav className="flex lg:flex-col gap-1 p-3 overflow-x-auto">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon
          const active = activeTab === item.id
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectTab(item.id)}
              className={`flex items-center justify-between gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all whitespace-nowrap ${
                active
                  ? 'bg-gradient-to-r from-blue-600/25 to-violet-600/20 text-white border border-blue-500/40 shadow-sm'
                  : 'text-slate-400 hover:text-slate-100 hover:bg-navy-800/70 border border-transparent'
              }`}
            >
              <span className="flex items-center gap-2.5">
                <Icon
                  className={`h-4 w-4 ${
                    active ? 'text-blue-400' : 'text-slate-500'
                  }`}
                />
                {item.label}
              </span>

              {item.id === 'queue' && pendingCount > 0 && (
                <span className="rounded-full bg-amber-500/20 px-2 py-0.5 text-xs font-semibold text-amber-300 border border-amber-500/30">
                  {pendingCount}
                </span>
              )}
              {item.id === 'processing' && isPaused && (
                <span className="rounded-full bg-rose-500/20 px-2 py-0.5 text-[10px] font-semibold uppercase text-rose-300 border border-rose-500/30">
                  Paused
                </span>
              )}
            </button>
          )
        })}
      </nav>

      <div className="hidden lg:block px-4 py-4 mt-4 mx-3 rounded-xl bg-navy-800/60 border border-slate-800/80">
        <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1.5">
          Pipeline Topology
        </p>
        <p className="text-xs text-slate-300 leading-relaxed">
          React Generator → FastAPI → SQS Queue → Batch Consumer → S3 Archive
        </p>
      </div>
    </aside>
  )
}
