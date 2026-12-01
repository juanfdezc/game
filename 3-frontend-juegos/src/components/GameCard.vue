<script setup>
import { ref } from 'vue'

// Confirmación dentro de la tarjeta (no depende de confirm(), que el navegador puede bloquear)
const confirmando = ref(false)

defineProps({
  juego: {
    type: Object,
    required: true,
  },
  admin: {
    type: Boolean,
    default: false,
  },
})

defineEmits(['editar', 'eliminar'])
</script>

<template>
  <article class="game-card">
    <div class="game-card__glow" aria-hidden="true"></div>

    <div class="game-card__image-wrap">
      <img class="game-card__image" :src="juego.imagen" :alt="`Portada de ${juego.nombre}`" loading="lazy" />
      <span class="game-card__year">{{ juego.anio }}</span>
    </div>

    <div class="game-card__body">
      <h3 class="game-card__title">{{ juego.nombre }}</h3>
      <p class="game-card__description">{{ juego.descripcion }}</p>
    </div>

    <div class="game-card__footer">
      <a v-if="juego.url" class="game-card__link" :href="juego.url" target="_blank" rel="noopener noreferrer">
        Visitar sitio
        <span class="game-card__arrow">↗</span>
      </a>
      <div v-if="admin && confirmando" class="game-card__admin">
        <span class="game-card__confirm">¿Eliminar?</span>
        <button type="button" class="btn btn--danger" @click="confirmando = false; $emit('eliminar', juego)">Sí</button>
        <button type="button" class="btn" @click="confirmando = false">No</button>
      </div>
      <div v-else-if="admin" class="game-card__admin">
        <button type="button" class="btn" @click="$emit('editar', juego)">Editar</button>
        <button type="button" class="btn btn--danger" @click="confirmando = true">Eliminar</button>
      </div>
    </div>
  </article>
</template>

<style scoped>
.game-card {
  position: relative;
  display: flex;
  flex-direction: column;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: 16px;
  overflow: hidden;
  transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
}

.game-card:hover {
  transform: translateY(-6px);
  box-shadow: var(--shadow), var(--shadow-glow);
  border-color: var(--accent-border);
}

.game-card__glow {
  position: absolute;
  inset: -1px;
  padding: 1px;
  border-radius: inherit;
  background: var(--gradient-brand);
  opacity: 0;
  transition: opacity 0.25s ease;
  pointer-events: none;
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0);
  -webkit-mask-composite: xor;
  mask-composite: exclude;
  z-index: 0;
}

.game-card:hover .game-card__glow {
  opacity: 1;
}

.game-card__image-wrap {
  position: relative;
  aspect-ratio: 16 / 9;
  overflow: hidden;
  background: var(--surface);
}

.game-card__image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.4s ease;
}

.game-card:hover .game-card__image {
  transform: scale(1.06);
}

.game-card__year {
  position: absolute;
  top: 10px;
  right: 10px;
  background: rgba(10, 11, 20, 0.75);
  backdrop-filter: blur(6px);
  color: var(--text-h);
  font-size: 12px;
  font-weight: 700;
  font-family: var(--heading);
  padding: 4px 11px;
  border-radius: 999px;
  letter-spacing: 0.4px;
  border: 1px solid var(--border-strong);
}

.game-card__body {
  position: relative;
  padding: 18px 18px 6px;
  flex-grow: 1;
  text-align: left;
}

.game-card__title {
  margin: 0 0 8px;
  font-size: 19px;
  color: var(--text-h);
}

.game-card__description {
  margin: 0;
  font-size: 14px;
  line-height: 150%;
  color: var(--text);
}

.game-card__footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin: 16px 18px 18px;
}

.game-card__admin {
  display: flex;
  gap: 6px;
  margin-left: auto;
}

.game-card__confirm {
  align-self: center;
  font-size: 13px;
  color: var(--text-h);
}

.game-card__link {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.2px;
  color: var(--accent-2);
  text-decoration: none;
  padding: 8px 14px;
  border-radius: 8px;
  background: var(--accent-bg);
  border: 1px solid transparent;
  transition: border-color 0.2s ease, gap 0.2s ease;
}

.game-card__link:hover {
  border-color: var(--accent-border);
  gap: 9px;
}

.game-card__arrow {
  transition: transform 0.2s ease;
}
</style>
