import { useState } from 'react'
import { ActivityTimelineChart } from './charts/ActivityTimelineChart'
import { EventTypePieChart } from './charts/EventTypePieChart'
import { EventsPerVideoChart } from './charts/EventsPerVideoChart'
import { QueueBacklogChart } from './charts/QueueBacklogChart'
import { ThroughputChart } from './charts/ThroughputChart'
import { EventGeneratorPanel } from './components/EventGeneratorPanel'
import { FailureSimulationPanel } from './components/FailureSimulationPanel'
import { Header } from './components/Header'
import { OverviewMetrics } from './components/OverviewMetrics'
import { Sidebar } from './components/Sidebar'
import { useDashboardData } from './hooks/useDashboardData'
import {
  ArchiveStorageView,
  EventProcessingView,
  LiveAnalyticsView,
  QueueMonitorView,
} from './pages/DashboardSections'
import { X } from 'lucide-react'

export default function App() {
  const [activeTab, setActiveTab] = useState('overview')
  const {
    health,
    overview,
    videos,
    eventTypes,
    timeline,
    queueStatus,
    consumerStatus,
    archiveStats,
    isConnected,
    lastUpdated,
    actionBusy,
    bannerNotice,
    clearNotice,
    generateEvents,
    generateBurst,
    pauseConsumer,
    resumeConsumer,
    resetSimulation,
  } = useDashboardData()

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-navy-950 text-slate-100">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        pendingCount={queueStatus?.approximate_messages_available || 0}
        isPaused={Boolean(consumerStatus?.is_paused)}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <Header
          health={health}
          consumerStatus={consumerStatus}
          isConnected={isConnected}
          lastUpdated={lastUpdated}
        />

        <main className="flex-1 p-5 lg:p-6 space-y-6 max-w-[1600px] w-full mx-auto">
          {bannerNotice && (
            <div
              className={`flex items-center justify-between gap-3 rounded-xl border px-4 py-2.5 text-xs ${
                bannerNotice.type === 'error'
                  ? 'border-rose-500/40 bg-rose-500/10 text-rose-200'
                  : 'border-blue-500/40 bg-blue-500/10 text-blue-200'
              }`}
            >
              <span>{bannerNotice.text}</span>
              <button
                type="button"
                onClick={clearNotice}
                className="text-slate-400 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          <OverviewMetrics overview={overview} />

          {activeTab === 'overview' && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
                <EventGeneratorPanel onGenerate={generateEvents} busy={actionBusy} />
                <FailureSimulationPanel
                  consumerStatus={consumerStatus}
                  queueStatus={queueStatus}
                  onPause={pauseConsumer}
                  onResume={resumeConsumer}
                  onBurst={generateBurst}
                  onReset={resetSimulation}
                  busy={actionBusy}
                />
              </div>

              <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
                <ActivityTimelineChart timeline={timeline} />
                <QueueBacklogChart timeline={timeline} />
              </div>

              <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
                <EventsPerVideoChart videos={videos} />
                <EventTypePieChart eventTypes={eventTypes} />
                <ThroughputChart timeline={timeline} />
              </div>
            </div>
          )}

          {activeTab === 'analytics' && (
            <LiveAnalyticsView
              videos={videos}
              eventTypes={eventTypes}
              timeline={timeline}
            />
          )}

          {activeTab === 'processing' && (
            <EventProcessingView
              consumerStatus={consumerStatus}
              onPause={pauseConsumer}
              onResume={resumeConsumer}
              busy={actionBusy}
            />
          )}

          {activeTab === 'queue' && (
            <QueueMonitorView queueStatus={queueStatus} timeline={timeline} />
          )}

          {activeTab === 'archive' && (
            <ArchiveStorageView archiveStats={archiveStats} />
          )}
        </main>
      </div>
    </div>
  )
}
