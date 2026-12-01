import axios from 'axios'

// Instancia de Axios con la configuración común de la API de DummyJSON
const api = axios.create({
  baseURL: 'https://dummyjson.com',
  timeout: 10000,
})

export const getUsers = (limit, skip, q = '') =>
  q.trim()
    ? api.get('/users/search', { params: { q: q.trim(), limit, skip } })
    : api.get('/users', { params: { limit, skip } })

export const addUser = (user) => api.post('/users/add', user)
