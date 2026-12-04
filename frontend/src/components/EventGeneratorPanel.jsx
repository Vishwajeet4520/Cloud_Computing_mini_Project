import { useState } from 'react'
import { PlusCircle, Sparkles } from 'lucide-react'

const VIDEO_OPTIONS = [
  { id: '', label: 'All Videos (Random)' },
  { id: 'vid-101', label: 'vid-101 • Cloud-Native Microservices' },
  { id: 'vid-102', label: 'vid-102 • Distributed Queues' },
  { id: 'vid-103', label: 'vid-103 • Real-Time Stream Processing' },
  { id: 'vid-104', label: 'vid-104 • Serverless Video Transcoding' },
  { id: 'vid-105', label: 'vid-105 • High-Availability S3 Archival' },
  { id: 'vid-106', label: 'vid-106 • Kubernetes Autoscaling' },
]

const EVENT_TYPES = [
  '',
  'Video Started',
  'Video Paused',
  'Video Resumed',
  'Video Completed',
]

const DEVICE_TYPES = [
  '',
  'Web',
  'Mobile iOS',
  'Mobile Android',
  'Smart TV',
  'Tablet',
]

export function EventGeneratorPanel({ onGenerate, busy }) {
  const [customCount, setCustomCount] = useState(25)
  const [videoId, setVideoId] = useState('')
  const [eventType, setEventType] = useState('')
  const [deviceType, setDeviceType] = useState('')
  const [invalidCount, setInvalidCount] = useState(0)

  const handleQuickGenerate = (count) => {
    onGenerate({ count })
  }

  const handleCustomSubmit = (e) => {
    e.preventDefault()
    const payload = {
      count: Math.max(1, Math.min(500, Number(customCount) || 10)),
      include_invalid_count: Math.max(0, Math.min(50, Number(invalidCount) || 0)),
    }
    if (videoId) payload.video_id = videoId
    if (eventType) payload.event_type = eventType
    if (deviceType) payload.device_type = deviceType
    onGenerate(payload)
  }

  return (
    <div className="rounded-2xl border border-slate-800/90 bg-navy-900/80 p-5">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-blue-400" />
            Synthetic Event Generator
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Publish synthetic viewer activity events into the SQS ingestion pipeline
          </p>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2.5 mb-4">
        {[10, 50, 100].map((preset) => (
          <button
            key={preset}
            type="button"
            disabled={busy}
            onClick={() => handleQuickGenerate(preset)}
            className="rounded-xl border border-blue-500/30 bg-blue-500/10 hover:bg-blue-500/20 disabled:opacity-50 px-3 py-2.5 text-xs font-semibold text-blue-200 transition-colors"
          >
            + Generate {preset}
          </button>
        ))}
      </div>

      <form onSubmit={handleCustomSubmit} className="space-y-3 border-t border-slate-800 pt-4">
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">
              Custom Count (1–500)
            </label>
            <input
              type="number"
              min={1}
              max={500}
              value={customCount}
              onChange={(e) => setCustomCount(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-1.5 text-xs text-white focus:border-blue-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">
              Invalid Events (Test)
            </label>
            <input
              type="number"
              min={0}
              max={50}
              value={invalidCount}
              onChange={(e) => setInvalidCount(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-1.5 text-xs text-white focus:border-blue-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">
              Video
            </label>
            <select
              value={videoId}
              onChange={(e) => setVideoId(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-2.5 py-1.5 text-xs text-white focus:border-blue-500 focus:outline-none"
            >
              {VIDEO_OPTIONS.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">
              Event Type
            </label>
            <select
              value={eventType}
              onChange={(e) => setEventType(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-2.5 py-1.5 text-xs text-white focus:border-blue-500 focus:outline-none"
            >
              {EVENT_TYPES.map((et) => (
                <option key={et || 'all'} value={et}>
                  {et || 'All Event Types'}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-medium text-slate-400 mb-1">
              Device
            </label>
            <select
              value={deviceType}
              onChange={(e) => setDeviceType(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-navy-950 px-2.5 py-1.5 text-xs text-white focus:border-blue-500 focus:outline-none"
            >
              {DEVICE_TYPES.map((dt) => (
                <option key={dt || 'all'} value={dt}>
                  {dt || 'All Devices'}
                </option>
              ))}
            </select>
          </div>
        </div>

        <button
          type="submit"
          disabled={busy}
          className="w-full flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-500 hover:to-violet-500 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-blue-500/15 transition-all"
        >
          <PlusCircle className="h-4 w-4" />
          Generate Custom Events
        </button>
      </form>
    </div>
  )
}
