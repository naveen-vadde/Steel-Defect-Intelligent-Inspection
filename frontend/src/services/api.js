import axios from 'axios'

const TOKEN_KEY = 'sdi_token'
export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY),
  set: (t, remember) => { (remember ? localStorage : sessionStorage).setItem(TOKEN_KEY, t) },
  clear: () => { localStorage.removeItem(TOKEN_KEY); sessionStorage.removeItem(TOKEN_KEY) },
}

export const http = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1', timeout: 120000 })

http.interceptors.request.use((cfg) => {
  const t = tokenStore.get()
  if (t) cfg.headers.Authorization = `Bearer ${t}`
  return cfg
})

/** Normalised error: { message, code, status } -- never a raw stack trace. */
export class ApiError extends Error {
  constructor(message, code, status) { super(message); this.code = code; this.status = status }
}

http.interceptors.response.use(
  (r) => r,
  async (err) => {
    if (!err.response) return Promise.reject(new ApiError('Cannot reach the server. Check that the backend is running.', 'NETWORK_ERROR', 0))
    let body = err.response.data
    if (body instanceof Blob) { try { body = JSON.parse(await body.text()) } catch { body = {} } }
    if (err.response.status === 401 && tokenStore.get()) {
      tokenStore.clear()
      window.dispatchEvent(new Event('sdi:unauthorized'))
    }
    return Promise.reject(new ApiError(body?.message || 'Something went wrong.', body?.error_code || 'UNKNOWN', err.response.status))
  },
)

const data = (r) => r.data.data

const form = (obj) => { const f = new FormData(); Object.entries(obj).forEach(([k, v]) => v != null && f.append(k, v)); return f }

export const api = {
  login: (email, password, remember) => http.post('/auth/login', { email, password, remember }).then(data),
  demoLogin: () => http.post('/auth/demo-login').then(data),
  me: () => http.get('/auth/me').then(data),
  health: () => http.get('/system/health').then(data),
  config: () => http.get('/system/config').then(data),

  summary: () => http.get('/dashboard/summary').then(data),
  defects: () => http.get('/dashboard/defects').then(data),
  severity: () => http.get('/dashboard/severity').then(data),
  trends: (period) => http.get('/dashboard/trends', { params: { period } }).then(data),
  recent: (limit = 8) => http.get('/dashboard/recent', { params: { limit } }).then(data),
  analytics: () => http.get('/dashboard/analytics').then(data),

  listInspections: (params) => http.get('/inspections', { params }).then(data),
  filterOptions: () => http.get('/inspections/filters').then(data),
  getInspection: (id) => http.get(`/inspections/${id}`).then(data),
  createInspection: (file, operator) => http.post('/inspections', form({ file, operator })).then(data),
  runInspection: (id, options) => http.post(`/inspections/${id}/run`, options).then(data),
  deleteInspection: (id) => http.delete(`/inspections/${id}`).then(data),
  imageBlob: (url) => http.get(url.replace('/api/v1', ''), { responseType: 'blob' }).then((r) => r.data),

  enhance: (file, config) => http.post('/enhancement/process', form({ file, config: JSON.stringify(config) })).then(data),
  predict: (file, confidence) => http.post('/detection/predict', form({ file, confidence })).then(data),
  cameraInspect: (blob, confidence, save) => http.post('/camera/inspect', form({ file: new File([blob], 'frame.jpg', { type: 'image/jpeg' }), confidence, save: save ? 'true' : 'false' }), { timeout: 20000 }).then(data),
  cameraReset: () => http.post('/camera/reset').then(data),

  reportBlob: (id) => http.get(`/reports/${id}`, { responseType: 'blob' }).then((r) => r.data),
}

export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}
