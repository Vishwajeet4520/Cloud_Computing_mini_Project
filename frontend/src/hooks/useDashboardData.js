import { useCallback, useEffect, useRef, useState } from 'react'
import { streamingApi } from '../services/api'

const POLL_INTERVAL_MS = 1200

export function useDashboardData() {
  const [health, setHealth] = useState(null)
  const [overview, setOverview] = useState(null)
  const [videos, setVideos] = useState([])
  const [eventTypes, setEventTypes] = useState([])
  const [timeline, setTimeline] = useState([])
  const [queueStatus, setQueueStatus] = useState(null)
  const [consumerStatus, setConsumerStatus] = useState(null)
  const [archiveStats, setArchiveStats] = useState(null)

  const [isConnected, setIsConnected] = useState(false)
  const [lastUpdated, setLastUpdated] = useState(null)
  const [actionBusy, setActionBusy] = useState(false)
  const [bannerNotice, setBannerNotice] = useState(null)

  const isFetchingRef = useRef(false)

  const fetchAll = useCallback(async () => {
    if (isFetchingRef.current) return
    isFetchingRef.current = true
    try {
      const results = await Promise.allSettled([
        streamingApi.getHealth(),
        streamingApi.getOverview(),
        streamingApi.getVideos(),
        streamingApi.getEventTypes(),
        streamingApi.getTimeline(),
        streamingApi.getQueueStatus(),
        streamingApi.getConsumerStatus(),
        streamingApi.getArchiveStats(),
      ])

      const anySuccess = results.some((r) => r.status === 'fulfilled')
      setIsConnected(anySuccess)

      if (results[0].status === 'fulfilled') setHealth(results[0].value)
      if (results[1].status === 'fulfilled') setOverview(results[1].value)
      if (results[2].status === 'fulfilled') setVideos(results[2].value)
      if (results[3].status === 'fulfilled') setEventTypes(results[3].value)
      if (results[4].status === 'fulfilled') setTimeline(results[4].value)
      if (results[5].status === 'fulfilled') setQueueStatus(results[5].value)
      if (results[6].status === 'fulfilled') setConsumerStatus(results[6].value)
      if (results[7].status === 'fulfilled') setArchiveStats(results[7].value)

      if (anySuccess) {
        setLastUpdated(new Date().toLocaleTimeString())
      }
    } finally {
      isFetchingRef.current = false
    }
  }, [])

  useEffect(() => {
    fetchAll()
    const timer = setInterval(fetchAll, POLL_INTERVAL_MS)
    return () => clearInterval(timer)
  }, [fetchAll])

  const runAction = useCallback(
    async (fn, successMessage) => {
      setActionBusy(true)
      try {
        const result = await fn()
        if (successMessage) {
          setBannerNotice({ type: 'success', text: successMessage })
        }
        await fetchAll()
        return result
      } catch (err) {
        const detail =
          err?.response?.data?.detail || err?.message || 'Backend request failed'
        setBannerNotice({ type: 'error', text: detail })
        return null
      } finally {
        setActionBusy(false)
      }
    },
    [fetchAll]
  )

  return {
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
    clearNotice: () => setBannerNotice(null),
    refreshNow: fetchAll,
    generateEvents: (payload) =>
      runAction(
        () => streamingApi.generateEvents(payload),
        `Enqueued ${payload.count} synthetic event(s) into SQS.`
      ),
    generateBurst: (count = 100) =>
      runAction(
        () => streamingApi.generateBurst({ count }),
        `Traffic burst triggered: ${count} events published to SQS.`
      ),
    pauseConsumer: () =>
      runAction(
        () => streamingApi.pauseConsumer(),
        'SQS Consumer paused. Incoming events will accumulate in queue.'
      ),
    resumeConsumer: () =>
      runAction(
        () => streamingApi.resumeConsumer(),
        'SQS Consumer resumed. Draining backlog in batches.'
      ),
    resetSimulation: () =>
      runAction(
        () => streamingApi.resetSimulation(),
        'Simulation reset: queue purged, archives cleared, counters zeroed.'
      ),
  }
}
