<script setup>
import { ref, computed } from 'vue'
import { juegos } from './data/games.js'
import GameList from './components/GameList.vue'
import SearchFilter from './components/SearchFilter.vue'
import Keywords from './components/Keywords.vue'
import MemoryGame from './components/MemoryGame.vue'

const busqueda = ref('')
const orden = ref('recientes')

const juegosFiltrados = computed(() => {
  const texto = busqueda.value.trim().toLowerCase()

  const resultado = juegos.filter((juego) => {
    if (!texto) return true
    return (
      juego.nombre.toLowerCase().includes(texto) ||
      juego.descripcion.toLowerCase().includes(texto)
    )
  })

  const comparadores = {
    recientes: (a, b) => b.anio - a.anio,
    antiguos: (a, b) => a.anio - b.anio,
    nombre: (a, b) => a.nombre.localeCompare(b.nombre),
  }

  return [...resultado].sort(comparadores[orden.value])
})
</script>

<template>
  <div class="app">
    <header class="app__header">
      <h1 class="app__title">
        Tu <span class="app__title-gradient">portal</span> de videojuegos
      </h1>
      <p class="app__subtitle">
        Explora la colección, búscala por palabras clave y ordénala por año de lanzamiento.
      </p>

      <div class="app__stats">
        <div class="app__stat">
          <strong>{{ juegos.length }}</strong>
          <span>juegos en el catálogo</span>
        </div>
        <div class="app__stat">
          <strong>{{ juegosFiltrados.length }}</strong>
          <span>resultados visibles</span>
        </div>
        <div class="app__stat">
          <strong>{{ new Date().getFullYear() - Math.min(...juegos.map(j => j.anio)) }}+</strong>
          <span>años de historia</span>
        </div>
      </div>
    </header>

    <main class="app__main">
      <section class="app__section">
        <SearchFilter
          v-model:busqueda="busqueda"
          v-model:orden="orden"
          :total-resultados="juegosFiltrados.length"
        />

        <GameList :juegos="juegosFiltrados" />
      </section>

      <MemoryGame :juegos="juegos" />
    </main>

    <Keywords :juegos="juegosFiltrados" />
  </div>
</template>

<style>
.app {
  width: 1180px;
  max-width: 100%;
  margin: 0 auto;
  padding: 0 24px;
  min-height: 100svh;
  display: flex;
  flex-direction: column;
}

.app__header {
  text-align: center;
  padding: 72px 0 40px;
}

.app__badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.3px;
  color: var(--accent-2);
  background: var(--surface);
  border: 1px solid var(--border);
  padding: 7px 16px;
  border-radius: 999px;
  margin-bottom: 20px;
}

.app__title {
  margin: 0 auto 14px;
  max-width: 720px;
}

.app__title-gradient {
  background: var(--gradient-brand);
  background-clip: text;
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.app__subtitle {
  display: block;
  margin: 0 auto 36px;
  max-width: 540px;
  color: var(--text);
  font-size: 17px;
}

.app__stats {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 14px;
}

.app__stat {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 150px;
  padding: 14px 20px;
  border-radius: 14px;
  background: var(--surface);
  border: 1px solid var(--border);
}

.app__stat strong {
  font-family: var(--heading);
  font-size: 24px;
  color: var(--text-h);
}

.app__stat span {
  font-size: 13px;
  color: var(--text-dim);
}

.app__main {
  flex-grow: 1;
  text-align: left;
}

.app__section {
  padding: 28px;
  border-radius: 20px;
  background: var(--surface);
  border: 1px solid var(--border);
}

@media (max-width: 640px) {
  .app__header {
    padding: 48px 0 32px;
  }

  .app__section {
    padding: 18px;
    border-radius: 16px;
  }
}
</style>
