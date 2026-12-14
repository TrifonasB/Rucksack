<!-- An observer's public profile (#/observer/:nickname, O-40): nickname, expert mark, points, badges.
     Nothing about where or when they observed beyond what their published reports already show.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import ObserverStats from '../components/ObserverStats.vue'
import { loadObserver } from '../lib/badges.js'
import { lang, t } from '../lib/i18n.js'

const props = defineProps({ nickname: String })
const router = useRouter()
const stats = ref(null)
const error = ref(null)

watch(() => props.nickname, async (n) => {
  stats.value = null
  error.value = null
  try {
    stats.value = await loadObserver(n)
    if (!stats.value) error.value = t('nothingHere')
  } catch (e) { error.value = e.message || String(e) }
}, { immediate: true })

const since = (d) => new Date(d).toLocaleDateString(lang.value === 'en' ? 'en-GB' : 'el-GR', { month: 'long', year: 'numeric' })
function back() { if (window.history.length > 1) router.back(); else router.push('/') }
</script>

<template>
  <div class="acct">
    <button class="btn-sm" @click="back"><Icon name="back" size="16" />{{ t('back') }}</button>
    <p v-if="error" class="r-banner err">{{ error }}</p>
    <p v-else-if="!stats" class="fine">…</p>
    <template v-else>
      <div class="acct-hero">
        <span class="avatar avatar-lg">{{ stats.nickname.slice(0, 2).toUpperCase() }}</span>
        <h1>{{ stats.nickname }}</h1>
        <span v-if="stats.verified_observer" class="acct-badge"><Icon name="check" size="14" />{{ t('verifiedObserver') }}</span>
        <p v-if="stats.member_since" class="fine">{{ t('memberSince') }} {{ since(stats.member_since) }}</p>
      </div>
      <section class="acct-card">
        <ObserverStats :stats="stats" :show-locked="false" />
      </section>
    </template>
  </div>
</template>
