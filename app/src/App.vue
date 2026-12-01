<!-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { lang, setLang, t } from './lib/i18n.js'
import { isReviewer, session } from './lib/supabase.js'
</script>

<template>
  <header class="bar">
    <router-link to="/" class="brand">Rucksack</router-link>
    <div class="bar-right">
      <router-link v-if="isReviewer" to="/review" class="chip">{{ t('review') }}</router-link>
      <button class="chip" @click="setLang(lang === 'el' ? 'en' : 'el')">{{ lang === 'el' ? 'EN' : 'ΕΛ' }}</button>
      <router-link to="/account" class="chip">{{ session ? '👤' : t('account') }}</router-link>
    </div>
  </header>
  <main>
    <router-view />
  </main>
  <footer class="foot">{{ t('unverified') }}</footer>
</template>
