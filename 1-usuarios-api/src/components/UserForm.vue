<script setup>
import { reactive, ref } from 'vue'
import { addUser } from '../api.js'

const emit = defineEmits(['creado'])

const vacio = () => ({ firstName: '', lastName: '', email: '', age: null })
const form = reactive(vacio())
const enviando = ref(false)
const error = ref('')
const mensaje = ref('')

async function enviar() {
  enviando.value = true
  error.value = mensaje.value = ''
  try {
    const { data } = await addUser({ ...form })
    emit('creado', data)
    mensaje.value = `Usuario creado con id ${data.id}. DummyJSON simula la creación: no se guarda en el servidor.`
    Object.assign(form, vacio())
  } catch (e) {
    error.value = 'No se pudo crear el usuario: ' + e.message
  } finally {
    enviando.value = false
  }
}
</script>

<template>
  <form class="card" @submit.prevent="enviar">
    <h2>Nuevo usuario</h2>
    <label>Nombre <input v-model.trim="form.firstName" required /></label>
    <label>Apellidos <input v-model.trim="form.lastName" required /></label>
    <label>Email <input v-model.trim="form.email" type="email" required /></label>
    <label>Edad <input v-model.number="form.age" type="number" min="0" max="120" required /></label>
    <button type="submit" :disabled="enviando">{{ enviando ? 'Enviando...' : 'Crear usuario' }}</button>
    <p v-if="mensaje" class="ok">{{ mensaje }}</p>
    <p v-if="error" class="error">{{ error }}</p>
  </form>
</template>
