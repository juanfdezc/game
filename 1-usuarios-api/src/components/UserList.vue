<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { getUsers } from '../api.js'

defineProps({
  nuevos: { type: Array, default: () => [] },
})

const POR_PAGINA = 10

const usuarios = ref([])
const total = ref(0)
const pagina = ref(1)
const busqueda = ref('')
const cargando = ref(false)
const error = ref('')

const totalPaginas = computed(() => Math.max(1, Math.ceil(total.value / POR_PAGINA)))

async function cargar() {
  cargando.value = true
  error.value = ''
  try {
    const { data } = await getUsers(POR_PAGINA, (pagina.value - 1) * POR_PAGINA, busqueda.value)
    usuarios.value = data.users
    total.value = data.total
  } catch (e) {
    error.value = 'No se pudo cargar la lista de usuarios: ' + e.message
  } finally {
    cargando.value = false
  }
}

let temporizador
watch(busqueda, () => {
  // Pequeño debounce para no lanzar una petición por cada tecla
  clearTimeout(temporizador)
  temporizador = setTimeout(() => {
    pagina.value = 1
    cargar()
  }, 300)
})
watch(pagina, cargar)
onMounted(cargar)
</script>

<template>
  <section class="card">
    <div class="toolbar">
      <input v-model="busqueda" type="search" placeholder="Buscar usuario por nombre..." />
      <span class="muted">{{ total }} usuarios</span>
    </div>

    <div v-if="nuevos.length" class="nuevos">
      <h3>Creados en esta sesión (simulado)</h3>
      <ul>
        <li v-for="u in nuevos" :key="u.id">
          <strong>{{ u.firstName }} {{ u.lastName }}</strong>
          <span class="muted">id {{ u.id }} · {{ u.email }}</span>
        </li>
      </ul>
    </div>

    <p v-if="error" class="error">{{ error }}</p>
    <p v-else-if="cargando" class="muted">Cargando...</p>
    <p v-else-if="!usuarios.length" class="muted">Sin resultados.</p>

    <ul v-else class="users">
      <li v-for="u in usuarios" :key="u.id">
        <img :src="u.image" :alt="u.firstName" />
        <div>
          <strong>{{ u.firstName }} {{ u.lastName }}</strong>
          <div class="muted">{{ u.email }}</div>
          <div class="muted">{{ u.company?.title }} · {{ u.address?.city }}</div>
        </div>
      </li>
    </ul>

    <div class="pager">
      <button :disabled="pagina <= 1 || cargando" @click="pagina--">← Anterior</button>
      <span>Página {{ pagina }} de {{ totalPaginas }}</span>
      <button :disabled="pagina >= totalPaginas || cargando" @click="pagina++">Siguiente →</button>
    </div>
  </section>
</template>
