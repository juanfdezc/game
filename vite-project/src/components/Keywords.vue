<script setup>
import { computed } from 'vue'

const props = defineProps({
  juegos: {
    type: Array,
    required: true,
  },
})

const PALABRAS_VACIAS = new Set([
  'de', 'la', 'el', 'en', 'y', 'a', 'un', 'una', 'con', 'por', 'para', 'del',
  'los', 'las', 'su', 'sus', 'es', 'al', 'que', 'se', 'lo', 'como', 'más',
  'otros', 'otras', 'entre', 'donde', 'sin', 'sobre', 'juego', 'videojuego',
])

const MAX_KEYWORDS = 10

// Palabras compartidas por más juegos (en orden de más a menos comunes).
const keywords = computed(() => {
  const frecuencia = new Map()

  for (const juego of props.juegos) {
    const palabras = new Set(
      (juego.descripcion || '')
        .toLowerCase()
        .normalize('NFD')
        .replace(/[̀-ͯ]/g, '')
        .split(/[^a-z0-9ñ]+/)
        .filter((palabra) => palabra.length > 3 && !PALABRAS_VACIAS.has(palabra)),
    )
    for (const palabra of palabras) {
      frecuencia.set(palabra, (frecuencia.get(palabra) || 0) + 1)
    }
  }

  return [...frecuencia.entries()]
    .filter(([, juegos]) => juegos > 1)
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, MAX_KEYWORDS)
    .map(([palabra]) => palabra)
})
</script>

<template>
  <footer class="keywords">
    <div class="keywords__inner">
      <h4 class="keywords__title">
        <span class="keywords__title-icon">🏷️</span>
        Keywords generadas automáticamente
      </h4>
      <div v-if="keywords.length > 0" class="keywords__list">
        <span v-for="palabra in keywords" :key="palabra" class="keywords__tag">
          #{{ palabra }}
        </span>
      </div>
      <p v-else class="keywords__empty">
        No hay palabras clave para los juegos mostrados actualmente.
      </p>
    </div>
  </footer>
</template>

<style scoped>
.keywords {
  margin-top: 56px;
  padding: 32px 0 48px;
  border-top: 1px solid var(--border);
  text-align: left;
}

.keywords__inner {
  padding: 24px 28px;
  border-radius: 16px;
  background: var(--surface);
  border: 1px solid var(--border);
}

.keywords__title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 16px;
  font-size: 14px;
  font-family: var(--sans);
  font-weight: 700;
  letter-spacing: 0.6px;
  text-transform: uppercase;
  color: var(--text-dim);
}

.keywords__title-icon {
  font-size: 15px;
}

.keywords__list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.keywords__tag {
  font-size: 13px;
  font-weight: 600;
  padding: 6px 13px;
  border-radius: 999px;
  background: var(--surface-2);
  border: 1px solid var(--border);
  color: var(--accent-2);
  transition: border-color 0.2s ease, color 0.2s ease;
}

.keywords__tag:hover {
  border-color: var(--accent-border);
  color: var(--text-h);
}

.keywords__empty {
  font-size: 14px;
  color: var(--text-dim);
  margin: 0;
}
</style>
