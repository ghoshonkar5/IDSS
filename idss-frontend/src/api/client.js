import axios from 'axios'

const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: BASE,
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
})

export const analyseEnquiry  = (payload)        => api.post('/analyse', payload)
export const getSimilar      = (params)          => api.get('/similar', { params })
export const postOverride    = (payload)         => api.post('/override', payload)
export const getHistory      = (params)          => api.get('/history', { params })
export const getHealth       = ()                => api.get('/health')

export default api
