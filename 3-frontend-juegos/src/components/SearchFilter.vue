<script setup>
defineProps({
  busqueda: {
    type: String,
    required: true,
  },
  orden: {
    type: String,
    required: true,
  },
  totalResultados: {
    type: Number,
    required: true,
  },
})

defineEmits(['update:busqueda', 'update:orden'])
</script>

<template>
  <div class="search-filter">
    <div class="search-filter__input-wrap">
      <svg class="search-filter__icon" viewBox="0 0 24 24" aria-hidden="true">
        <path
          fill="currentColor"
          d="M21.71 20.29 18 16.61A9 9 0 1 0 16.61 18l3.68 3.68a1 1 0 0 0 1.42-1.39ZM11 18a7 7 0 1 1 7-7 7 7 0 0 1-7 7Z"
        />
      </svg>
      <input
        class="search-filter__input"
        type="search"
        placeholder="Buscar videojuegos por nombre o descripción..."
        :value="busqueda"
        @input="$emit('update:busqueda', $event.target.value)"
      />
    </div>

    <div class="search-filter__select-wrap">
      <select
        class="search-filter__select"
        :value="orden"
        @change="$emit('update:orden', $event.target.value)"
      >
        <option value="recientes">Más recientes primero</option>
        <option value="antiguos">Más antiguos primero</option>
        <option value="nombre">Nombre (A-Z)</option>
      </select>
      <svg class="search-filter__select-icon" viewBox="0 0 24 24" aria-hidden="true">
        <path fill="currentColor" d="M7 10l5 5 5-5z" />
      </svg>
    </div>

    <span class="search-filter__count">
      <strong>{{ totalResultados }}</strong> juego(s)
    </span>
  </div>
</template>

<style scoped>
.search-filter {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin-bottom: 28px;
}

.search-filter__input-wrap {
  position: relative;
  flex: 1 1 280px;
}

.search-filter__icon {
  position: absolute;
  left: 14px;
  top: 50%;
  translate: 0 -50%;
  width: 18px;
  height: 18px;
  color: var(--text-dim);
  pointer-events: none;
}

.search-filter__input {
  width: 100%;
  box-sizing: border-box;
  padding: 12px 14px 12px 42px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--surface-2);
  color: var(--text-h);
  font-size: 15px;
  font-family: inherit;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.search-filter__input::placeholder {
  color: var(--text-dim);
}

.search-filter__input:focus {
  outline: none;
  border-color: var(--accent-border);
  box-shadow: 0 0 0 3px var(--accent-bg);
}

.search-filter__select-wrap {
  position: relative;
}

.search-filter__select {
  appearance: none;
  padding: 12px 38px 12px 14px;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: var(--surface-2);
  color: var(--text-h);
  font-size: 15px;
  font-family: inherit;
  cursor: pointer;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.search-filter__select:focus {
  outline: none;
  border-color: var(--accent-border);
  box-shadow: 0 0 0 3px var(--accent-bg);
}

.search-filter__select-icon {
  position: absolute;
  right: 10px;
  top: 50%;
  translate: 0 -50%;
  width: 18px;
  height: 18px;
  color: var(--text-dim);
  pointer-events: none;
}

.search-filter__count {
  font-size: 14px;
  color: var(--text-dim);
  white-space: nowrap;
  padding: 0 4px;
}

.search-filter__count strong {
  color: var(--accent-2);
  font-family: var(--heading);
}
</style>
