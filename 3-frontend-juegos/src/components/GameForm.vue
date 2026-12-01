<script setup>
import { reactive, ref } from 'vue'
import { crearJuego, editarJuego, subirImagen, mensajeError } from '../api.js'

const props = defineProps({
  // Si se pasa un juego, el formulario edita; si no, crea uno nuevo
  juego: { type: Object, default: null },
})
const emit = defineEmits(['guardado', 'cerrar'])

const form = reactive({
  nombre: props.juego?.nombre ?? '',
  descripcion: props.juego?.descripcion ?? '',
  anio: props.juego?.anio ?? new Date().getFullYear(),
  url: props.juego?.url ?? '',
  imagen: props.juego?.imagen ?? '',
})
const fichero = ref(null)
const error = ref('')
const enviando = ref(false)

async function enviar() {
  enviando.value = true
  error.value = ''
  try {
    const datos = { ...form }
    // Si se ha elegido un fichero se sube primero y se guarda la URL que devuelve el backend
    if (fichero.value) datos.imagen = await subirImagen(fichero.value)
    const guardado = props.juego
      ? await editarJuego(props.juego.id, datos)
      : await crearJuego(datos)
    emit('guardado', guardado)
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
      <h2>{{ juego ? 'Editar videojuego' : 'Añadir videojuego' }}</h2>
      <label>Nombre <input v-model.trim="form.nombre" required /></label>
      <label>Descripción <textarea v-model.trim="form.descripcion" rows="3"></textarea></label>
      <label>Año <input v-model.number="form.anio" type="number" min="1950" max="2100" required /></label>
      <label>Sitio web <input v-model.trim="form.url" type="url" placeholder="https://..." /></label>
      <label>
        Imagen (subir fichero)
        <input type="file" accept="image/png,image/jpeg,image/gif,image/webp" @change="fichero = $event.target.files[0] || null" />
      </label>
      <label>
        …o URL de la imagen
        <input v-model.trim="form.imagen" :disabled="!!fichero" placeholder="https://... o /images/x.jpg" />
      </label>
      <p v-if="error" class="modal__error">{{ error }}</p>
      <div class="modal__actions">
        <button type="button" class="btn" @click="emit('cerrar')">Cancelar</button>
        <button type="submit" class="btn btn--primary" :disabled="enviando">
          {{ enviando ? 'Guardando...' : 'Guardar' }}
        </button>
      </div>
    </form>
  </div>
</template>
