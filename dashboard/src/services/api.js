// api.js — connection settings and a thin client for the TrueFrame-X backend.
// The API key is entered by the user (never baked into the bundle) and kept in this browser only.

import axios from 'axios'

const STORE_KEY = 'tfx.connection'

function readStored() {
  for (const store of [localStorage, sessionStorage]) {
    try {
      const raw = store.getItem(STORE_KEY)
      if (raw) return { ...JSON.parse(raw), remember: store === localStorage }
    } catch { /* storage blocked — fall through */ }
  }
  return null
}

/** Where the backend most likely lives: same origin when served by it, localhost during development. */
export function defaultBackendUrl() {
  const { protocol, hostname, port, origin, pathname } = window.location
  if (pathname.startsWith('/dashboard')) return origin
  if (hostname === 'localhost' || hostname === '127.0.0.1') {
    return port === '3000' ? '' : `${protocol}//${hostname}:8000`
  }
  return origin
}

let connection = readStored()

export const getConnection = () => connection

export function saveConnection({ url, key, remember }) {
  connection = { url: url.replace(/\/+$/, ''), key, remember }
  try {
    localStorage.removeItem(STORE_KEY)
    sessionStorage.removeItem(STORE_KEY)
    ;(remember ? localStorage : sessionStorage).setItem(STORE_KEY, JSON.stringify({ url: connection.url, key }))
  } catch { /* in-memory only */ }
}

export function clearConnection() {
  connection = null
  try {
    localStorage.removeItem(STORE_KEY)
    sessionStorage.removeItem(STORE_KEY)
  } catch { /* ignore */ }
}

const api = axios.create({ timeout: 20000 })

api.interceptors.request.use(config => {
  config.baseURL = connection?.url ?? ''
  if (connection?.key) config.headers['X-API-Key'] = connection.key
  config.headers['ngrok-skip-browser-warning'] = '1' // skips ngrok's free-plan interstitial for API calls
  return config
})

api.interceptors.response.use(
  r => r,
  err => {
    if (err.response?.status === 401) window.dispatchEvent(new Event('tfx:unauthorized'))
    return Promise.reject(err)
  },
)

/** Turn any request failure into one sentence a person can act on. */
export function explainError(err) {
  if (err.response) {
    const detail = err.response.data?.detail
    if (err.response.status === 401) return 'The API key was rejected. Check it in Settings.'
    if (err.response.status === 413) return 'That file is larger than the server accepts.'
    if (typeof detail === 'string') return detail
    return `The server answered with an error (${err.response.status}).`
  }
  if (err.code === 'ECONNABORTED') return 'The server took too long to answer.'
  return 'Can’t reach the backend. Check that it is running and the address is right.'
}

const get = (url, params) => api.get(url, { params }).then(r => r.data)

export const getHealth = () => get('/health')
export const getSummary = hours => get('/api/v1/history/summary', { hours })
export const getTimeseries = hours => get('/api/v1/history/timeseries', { hours })
export const getHistory = params => get('/api/v1/history', params)
export const getFeedbackStats = () => get('/api/v1/feedback/stats')
export const getFeedback = params => get('/api/v1/feedback', params)
export const getRuntimeConfig = () => get('/api/v1/metrics/config')
export const getLatestMetrics = () => get('/api/v1/metrics/latest')
export const getEvaluation = () => get('/api/v1/metrics/evaluation')
export const getTrainingHistory = () => get('/api/v1/metrics/training-history')

export const checkImage = (file, onProgress) => {
  const form = new FormData()
  form.append('file', file)
  form.append('source_app', 'dashboard')
  return api.post('/api/v1/detect/upload', form, {
    timeout: 120000,
    onUploadProgress: e => e.total && onProgress?.(e.loaded / e.total),
  }).then(r => r.data)
}

export const checkVideo = (file, opts, onProgress) => {
  const form = new FormData()
  form.append('file', file)
  form.append('face_enabled', String(opts.face))
  form.append('ai_enabled', String(opts.ai))
  form.append('mode', opts.mode)
  form.append('sensitivity', opts.sensitivity)
  return api.post('/api/v1/analyze/video', form, {
    timeout: 600000,
    onUploadProgress: e => e.total && onProgress?.(e.loaded / e.total),
  }).then(r => r.data)
}

export const sendFeedback = ({ file, ...fields }) => {
  const form = new FormData()
  Object.entries(fields).forEach(([k, v]) => v != null && form.append(k, typeof v === 'object' ? JSON.stringify(v) : v))
  if (file) form.append('file', file)
  return api.post('/api/v1/feedback', form, { timeout: 120000 }).then(r => r.data)
}

export default api
