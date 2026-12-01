import { reactive } from 'vue'
import { login as apiLogin } from './api.js'

export const auth = reactive({
  token: localStorage.getItem('token'),
  username: localStorage.getItem('username'),
})

export async function iniciarSesion(username, password) {
  const data = await apiLogin(username, password)
  auth.token = data.token
  auth.username = data.username
  localStorage.setItem('token', data.token)
  localStorage.setItem('username', data.username)
}

export function cerrarSesion() {
  auth.token = auth.username = null
  localStorage.removeItem('token')
  localStorage.removeItem('username')
}
