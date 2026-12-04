import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  timeout: 6000,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const streamingApi = {
  getHealth: () => api.get('/api/health').then((r) => r.data),
  getOverview: () => api.get('/api/analytics/overview').then((r) => r.data),
  getVideos: () => api.get('/api/analytics/videos').then((r) => r.data),
  getEventTypes: () => api.get('/api/analytics/event-types').then((r) => r.data),
  getTimeline: () => api.get('/api/analytics/timeline').then((r) => r.data),
  getQueueStatus: () => api.get('/api/queue/status').then((r) => r.data),
  getConsumerStatus: () => api.get('/api/consumer/status').then((r) => r.data),
  getArchiveStats: () => api.get('/api/archive/stats').then((r) => r.data),

  generateEvents: (payload) =>
    api.post('/api/events/generate', payload).then((r) => r.data),
  generateBurst: (payload = { count: 100 }) =>
    api.post('/api/events/generate-burst', payload).then((r) => r.data),
  pauseConsumer: () => api.post('/api/consumer/pause').then((r) => r.data),
  resumeConsumer: () => api.post('/api/consumer/resume').then((r) => r.data),
  resetSimulation: () => api.post('/api/simulation/reset').then((r) => r.data),
}
