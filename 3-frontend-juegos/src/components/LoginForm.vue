<script setup>
import { ref } from 'vue'
import { iniciarSesion } from '../auth.js'
import { mensajeError } from '../api.js'

const emit = defineEmits(['cerrar'])

const username = ref('')
const password = ref('')
const error = ref('')
const enviando = ref(false)

async function enviar() {
  enviando.value = true
  error.value = ''
  try {
    await iniciarSesion(username.value, password.value)
    emit('cerrar')
  } catch (e) {
    error.value = mensajeError(e)
  } finally {
    enviando.value = false
  }
}
</script>

<template>
  <div class="modal" @click.self="emit('cerrar')">
    <form class="modal__box" @submit.prevent="enviar">
      <h2>Iniciar sesión</h2>
      <label>Usuario <input v-model.trim="username" required autofocus /></label>
      <label>Contraseña <input v-model="password" type="password" required /></label>
      <p v-if="error" class="modal__error">{{ error }}</p>
      <div class="modal__actions">
        <button type="button" class="btn" @click="emit('cerrar')">Cancelar</button>
        <button type="submit" class="btn btn--primary" :disabled="enviando">Entrar</button>
      </div>
    </form>
  </div>
</template>
