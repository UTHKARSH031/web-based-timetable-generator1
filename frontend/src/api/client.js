import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      const refresh = localStorage.getItem('refresh_token')
      if (refresh) {
        try {
          const { data } = await axios.post('/api/refresh', {}, {
            headers: { Authorization: `Bearer ${refresh}` },
          })
          localStorage.setItem('access_token', data.access_token)
          original.headers.Authorization = `Bearer ${data.access_token}`
          return api(original)
        } catch {
          localStorage.clear()
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(error)
  }
)

export default api

export const auth = {
  login: (username, password) => api.post('/login', { username, password }),
}

export const departments = {
  list: () => api.get('/departments'),
  create: (data) => api.post('/departments', data),
}

export const semesters = {
  list: () => api.get('/semesters'),
}

export const faculty = {
  list: () => api.get('/faculty'),
  create: (data) => api.post('/faculty', data),
}

export const subjects = {
  list: (semesterId) => api.get('/subjects', { params: { semester_id: semesterId } }),
  create: (data) => api.post('/subjects', data),
}

export const batches = {
  list: (semesterId) => api.get('/batches', { params: { semester_id: semesterId } }),
  create: (data) => api.post('/batches', data),
}

export const classrooms = {
  list: () => api.get('/classrooms'),
  create: (data) => api.post('/classrooms', data),
}

export const timetables = {
  list: (params) => api.get('/timetables', { params }),
  get: (id) => api.get(`/timetables/${id}`),
  generate: (data) => api.post('/generate-advanced-timetable', data),
  update: (id, data) => api.put(`/timetables/${id}`, data),
  exportPdf: (id) => api.get(`/timetables/${id}/export/pdf`, { responseType: 'blob' }),
  exportCsv: (id) => api.get(`/timetables/${id}/export/csv`, { responseType: 'blob' }),
}

export const dashboard = {
  stats: () => api.get('/dashboard-stats'),
}
