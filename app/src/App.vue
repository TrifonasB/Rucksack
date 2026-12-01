<!-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { useRoute, useRouter } from 'vue-router'
import { t } from './lib/i18n.js'

const route = useRoute()
const router = useRouter()

function back() {
  if (window.history.length > 1) router.back(); else router.push('/')
}
</script>

<template>
  <router-view v-if="route.meta.fullscreen" />
  <template v-else>
    <header class="bar">
      <button class="chip" @click="back">← {{ t('back') }}</button>
      <router-link to="/" class="brand">Rucksack</router-link>
    </header>
    <main>
      <router-view />
    </main>
    <footer class="foot">{{ t('unverified') }}</footer>
  </template>
</template>
