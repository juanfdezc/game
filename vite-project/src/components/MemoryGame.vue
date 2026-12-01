<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  juegos: {
    type: Array,
    required: true,
  },
})

const NUM_PAREJAS = 6

function barajar(array) {
  const copia = [...array]
  for (let i = copia.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[copia[i], copia[j]] = [copia[j], copia[i]]
  }
  return copia
}

function crearCartas() {
  const juegosParaCartas = barajar(props.juegos).slice(0, NUM_PAREJAS)
  const cartasBase = juegosParaCartas.flatMap((juego) => [
    { clave: `${juego.id}-a`, juegoId: juego.id, nombre: juego.nombre, imagen: juego.imagen },
    { clave: `${juego.id}-b`, juegoId: juego.id, nombre: juego.nombre, imagen: juego.imagen },
  ])
  return barajar(cartasBase)
}

const cartas = ref(crearCartas())
const volteadas = ref([])
const parejasEncontradas = ref([])
const movimientos = ref(0)
const bloqueado = ref(false)

const partidaCompletada = computed(
  () => parejasEncontradas.value.length === NUM_PAREJAS
)

function estaVolteada(carta) {
  return volteadas.value.some((c) => c.clave === carta.clave)
}

function estaEncontrada(carta) {
  return parejasEncontradas.value.includes(carta.juegoId)
}

function voltearCarta(carta) {
  if (bloqueado.value) return
  if (estaVolteada(carta) || estaEncontrada(carta)) return
  if (volteadas.value.length === 2) return

  volteadas.value.push(carta)

  if (volteadas.value.length === 2) {
    movimientos.value++
    const [primera, segunda] = volteadas.value

    if (primera.juegoId === segunda.juegoId) {
      parejasEncontradas.value.push(primera.juegoId)
      volteadas.value = []
    } else {
      bloqueado.value = true
      setTimeout(() => {
        volteadas.value = []
        bloqueado.value = false
      }, 800)
    }
  }
}

function reiniciar() {
  cartas.value = crearCartas()
  volteadas.value = []
  parejasEncontradas.value = []
  movimientos.value = 0
  bloqueado.value = false
}
</script>

<template>
  <section class="memory-game">
    <div class="memory-game__header">
      <span class="memory-game__kicker">🎲 Minijuego</span>
      <h2 class="memory-game__title">Memory: Parejas de videojuegos</h2>
      <p class="memory-game__subtitle">
        Encuentra las {{ NUM_PAREJAS }} parejas de portadas. Pulsa dos cartas para comprobar si coinciden.
      </p>
    </div>

    <div class="memory-game__stats">
      <span>Movimientos: <strong>{{ movimientos }}</strong></span>
      <span>Parejas encontradas: <strong>{{ parejasEncontradas.length }} / {{ NUM_PAREJAS }}</strong></span>
      <button class="memory-game__reset" type="button" @click="reiniciar">Reiniciar</button>
    </div>

    <p v-if="partidaCompletada" class="memory-game__win">
      🎉 ¡Partida completada en {{ movimientos }} movimientos!
    </p>

    <div class="memory-game__board">
      <button
        v-for="carta in cartas"
        :key="carta.clave"
        type="button"
        class="memory-card"
        :class="{
          'memory-card--flipped': estaVolteada(carta) || estaEncontrada(carta),
          'memory-card--found': estaEncontrada(carta),
        }"
        :disabled="estaEncontrada(carta)"
        :aria-label="estaVolteada(carta) || estaEncontrada(carta) ? carta.nombre : 'Carta oculta'"
        @click="voltearCarta(carta)"
      >
        <div class="memory-card__inner">
          <div class="memory-card__face memory-card__face--back">?</div>
          <div class="memory-card__face memory-card__face--front">
            <img :src="carta.imagen" :alt="carta.nombre" />
            <span>{{ carta.nombre }}</span>
          </div>
        </div>
      </button>
    </div>
  </section>
</template>

<style scoped>
.memory-game {
  margin-top: 36px;
  padding: 32px 28px;
  border-radius: 20px;
  border: 1px solid var(--border);
  background: var(--surface);
  text-align: left;
}

.memory-game__kicker {
  display: inline-block;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.5px;
  color: var(--accent-2);
  margin-bottom: 8px;
}

.memory-game__title {
  margin: 0 0 6px;
  color: var(--text-h);
}

.memory-game__subtitle {
  margin: 0;
  color: var(--text-dim);
  font-size: 14px;
}

.memory-game__stats {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin: 22px 0;
  font-size: 14px;
  color: var(--text);
}

.memory-game__stats > span {
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 8px 14px;
}

.memory-game__stats strong {
  font-family: var(--heading);
  color: var(--text-h);
}

.memory-game__reset {
  margin-left: auto;
  font-family: inherit;
  font-size: 14px;
  font-weight: 700;
  color: #fff;
  background: var(--gradient-brand);
  border: none;
  border-radius: 10px;
  padding: 10px 18px;
  cursor: pointer;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.memory-game__reset:hover {
  transform: translateY(-1px);
  box-shadow: var(--shadow-glow);
}

.memory-game__win {
  background: var(--accent-bg);
  border: 1px solid var(--accent-border);
  color: var(--accent-2);
  font-weight: 700;
  padding: 12px 16px;
  border-radius: 12px;
  margin: 0 0 18px;
}

.memory-game__board {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(110px, 1fr));
  gap: 12px;
}

.memory-card {
  aspect-ratio: 3 / 4;
  perspective: 800px;
  padding: 0;
  border: none;
  background: none;
  cursor: pointer;
}

.memory-card:disabled {
  cursor: default;
}

.memory-card__inner {
  position: relative;
  width: 100%;
  height: 100%;
  transition: transform 0.45s;
  transform-style: preserve-3d;
}

.memory-card--flipped .memory-card__inner {
  transform: rotateY(180deg);
}

.memory-card__face {
  position: absolute;
  inset: 0;
  backface-visibility: hidden;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.memory-card__face--back {
  background: linear-gradient(135deg, var(--accent), var(--accent-border));
  color: #fff;
  font-size: 32px;
  font-weight: 900;
}

.memory-card__face--front {
  transform: rotateY(180deg);
  background: var(--surface-2);
  flex-direction: column;
  border: 2px solid var(--accent-border);
}

.memory-card__face--front img {
  width: 100%;
  height: 70%;
  object-fit: cover;
}

.memory-card__face--front span {
  font-size: 11px;
  font-weight: 700;
  color: var(--text-h);
  padding: 4px 6px;
  text-align: center;
  line-height: 120%;
}

.memory-card--found .memory-card__face--front {
  border-color: #22c55e;
}

@media (max-width: 640px) {
  .memory-game__board {
    grid-template-columns: repeat(auto-fill, minmax(84px, 1fr));
  }
}
</style>
