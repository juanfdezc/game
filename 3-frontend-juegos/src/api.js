import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:5001',
  // En Render (plan gratuito) el backend se duerme y tarda ~30-60 s en despertar:
  // en producción se usa un timeout mayor (VITE_API_TIMEOUT, en milisegundos).
  timeout: Number(import.meta.env.VITE_API_TIMEOUT) || 10000,
})

const TOKEN_KEY = 'token'

// Adjunta el token JWT (si hay sesión iniciada) a todas las peticiones
api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export function mensajeError(e) {
  return e.response?.data?.error || e.message
}

export const getJuegos = () => api.get('/api/games').then((r) => r.data)
export const crearJuego = (juego) => api.post('/api/games', juego).then((r) => r.data)
export const editarJuego = (id, juego) => api.put(`/api/games/${id}`, juego).then((r) => r.data)
export const borrarJuego = (id) => api.delete(`/api/games/${id}`)
export const login = (username, password) =>
  api.post('/api/auth/login', { username, password }).then((r) => r.data)

export function subirImagen(fichero) {
  const datos = new FormData()
  datos.append('file', fichero)
  return api.post('/api/upload', datos).then((r) => r.data.url)
}
