<!-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onMounted, watch } from 'vue'
import { askLocationOnce } from './lib/gps.js'
import { useRoute, useRouter } from 'vue-router'
import { needsConsent } from './lib/supabase.js'
import { t } from './lib/i18n.js'
import Icon from './components/Icon.vue'

const route = useRoute()
const router = useRouter()

// Signed in but not (yet) consented to the current terms: ask first (O-09).
watch([needsConsent, () => route.path], ([need, path]) => {
  if (need && path !== '/consent') router.replace('/consent')
}, { immediate: true })

// Ask about location once, when the app opens (the reports and the map need it)
onMounted(askLocationOnce)

function back() {
  if (window.history.length > 1) router.back(); else router.push('/')
}
</script>

<template>
  <router-view v-if="route.meta.fullscreen" />
  <!-- The report: no bar, so the form starts higher; a round back button floats at the bottom left -->
  <template v-else-if="route.meta.bare">
    <button class="icon-btn float-back" :aria-label="t('back')" :title="t('back')" @click="back"><Icon name="back" size="22" /></button>
    <main class="bare">
      <router-view />
    </main>
    <footer class="foot">{{ t('unverified') }}</footer>
  </template>
  <template v-else>
    <header class="bar">
      <button class="icon-btn bar-back" :aria-label="t('back')" :title="t('back')" @click="back"><Icon name="back" size="22" /></button>
      <router-link to="/" class="brand">Rucksack</router-link>
    </header>
    <main>
      <router-view />
    </main>
    <footer class="foot">{{ t('unverified') }}</footer>
  </template>
</template>
