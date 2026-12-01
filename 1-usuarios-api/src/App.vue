<script setup>
import { ref } from 'vue'
import UserList from './components/UserList.vue'
import UserForm from './components/UserForm.vue'

const nuevos = ref([])
</script>

<template>
  <main class="app">
    <h1>Usuarios (DummyJSON)</h1>
    <div class="layout">
      <UserList :nuevos="nuevos" />
      <UserForm @creado="(u) => nuevos.unshift(u)" />
    </div>
  </main>
</template>
