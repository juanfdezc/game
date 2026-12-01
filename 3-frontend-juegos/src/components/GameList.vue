<script setup>
import GameCard from './GameCard.vue'

defineProps({
  juegos: {
    type: Array,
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
  <div v-if="juegos.length > 0" class="game-list">
    <GameCard
      v-for="juego in juegos"
      :key="juego.id"
      :juego="juego"
      :admin="admin"
      @editar="$emit('editar', $event)"
      @eliminar="$emit('eliminar', $event)"
    />
  </div>
  <p v-else class="game-list__empty">
    No se han encontrado videojuegos que coincidan con la búsqueda.
  </p>
</template>

<style scoped>
.game-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 22px;
}

.game-list__empty {
  text-align: center;
  padding: 64px 16px;
  color: var(--text-dim);
  font-size: 16px;
  border: 1px dashed var(--border);
  border-radius: 14px;
}
</style>
