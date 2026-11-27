import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
  timeout: 30_000,
})

// Intercepteur de réponse pour gestion globale des erreurs
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'Une erreur inattendue est survenue'
    console.error('[API Error]', message)
    return Promise.reject(new Error(message))
  }
)

// ─── Dashboard ───────────────────────────────
export const fetchStats = () => api.get('/dashboard/stats').then(r => r.data)

// ─── Profile ─────────────────────────────────
export const fetchProfile = () => api.get('/profile').then(r => r.data)
export const createProfile = (data) => api.post('/profile', data).then(r => r.data)
export const updateProfile = (id, data) => api.put(`/profile/${id}`, data).then(r => r.data)

// ─── Jobs ─────────────────────────────────────
export const fetchJobs = (params) => api.get('/jobs', { params }).then(r => r.data)
export const fetchJob = (id) => api.get(`/jobs/${id}`).then(r => r.data)
export const archiveJob = (id) => api.patch(`/jobs/${id}/archive`).then(r => r.data)
export const triggerSearch = () => api.post('/jobs/search/trigger').then(r => r.data)
export const fetchSearchHistory = () => api.get('/jobs/search/history').then(r => r.data)
export const generateJobEmail = (jobId) => api.post(`/jobs/${jobId}/generate-email`).then(r => r.data)
export const generateAllDrafts = (minScore) => api.post('/jobs/generate-all-drafts', null, { params: minScore ? { min_score: minScore } : {} }).then(r => r.data)

// ─── Emails ───────────────────────────────────
export const fetchDrafts = (params) => api.get('/emails', { params }).then(r => r.data)
export const fetchDraft = (id) => api.get(`/emails/${id}`).then(r => r.data)
export const updateDraft = (id, data) => api.put(`/emails/${id}`, data).then(r => r.data)
export const validateDraft = (id) => api.post(`/emails/${id}/validate`, { confirmed: true }).then(r => r.data)
export const sendEmail = (id) => api.post(`/emails/${id}/send`).then(r => r.data)
export const deleteDraft = (id) => api.delete(`/emails/${id}`).then(r => r.data)

// ─── Applications ─────────────────────────────
export const fetchApplications = (params) => api.get('/applications', { params }).then(r => r.data)
export const updateApplicationStatus = (id, data) => api.patch(`/applications/${id}/status`, data).then(r => r.data)

// ─── Sources ──────────────────────────────────
export const fetchSources = () => api.get('/sources').then(r => r.data)
export const createSource = (data) => api.post('/sources', data).then(r => r.data)
export const updateSource = (id, data) => api.put(`/sources/${id}`, data).then(r => r.data)
export const deleteSource = (id) => api.delete(`/sources/${id}`).then(r => r.data)

// ─── Email Connection & Settings ─────────────
export const fetchEmailSettings = () => api.get('/email-settings').then(r => r.data)
export const connectEmail = (data) => api.post('/email-settings/connect', data).then(r => r.data)
export const disconnectEmail = () => api.post('/email-settings/disconnect').then(r => r.data)
export const sendTestEmail = (data) => api.post('/email-settings/send-test', data).then(r => r.data)

// ─── Gmail OAuth ─────────────────────────────
export const fetchGmailAuthUrl = () => api.get('/gmail/auth-url').then(r => r.data)
export const fetchGmailStatus = () => api.get('/gmail/status').then(r => r.data)
export const disconnectGmail = () => api.post('/gmail/disconnect').then(r => r.data)
export const sendGmailTest = (data) => api.post('/gmail/send-test', data).then(r => r.data)

export default api
