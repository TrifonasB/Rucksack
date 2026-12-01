<!-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { listDrafts, newDraft, saveDraft } from '../lib/drafts.js'
import { lang, t } from '../lib/i18n.js'

const router = useRouter()
const drafts = ref([])

onMounted(async () => { drafts.value = await listDrafts() })

async function start(source) {
  const d = newDraft(source)
  await saveDraft(d)
  router.push(source === 'site' ? `/capture/${d.id}` : `/draft/${d.id}`)
}

function when(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}
</script>

<template>
  <h1>{{ t('appTitle') }}</h1>
  <button class="big primary" @click="start('site')">
    📍 {{ t('newHere') }}
    <small>{{ t('newHereHint') }}</small>
  </button>
  <button class="big secondary" @click="start('later')">
    🗺️ {{ t('newLater') }}
    <small>{{ t('newLaterHint') }}</small>
  </button>

  <router-link to="/map" class="big secondary" style="text-decoration:none">
    🧭 {{ t('openPublicMap') }}
    <small>{{ t('openPublicMapHint') }}</small>
  </router-link>

  <h2>{{ t('drafts') }}</h2>
  <p v-if="!drafts.length" class="hint">{{ t('noDrafts') }}</p>
  <router-link v-for="d in drafts" :key="d.id" :to="`/draft/${d.id}`" class="card">
    <span :class="['badge', d.status === 'submitted' ? 'sent' : 'draft']">
      {{ d.status === 'submitted' ? t('sent') : t('draft') }}
    </span>
    <strong> {{ when(d.observedAt) }}</strong>
    <div class="meta">
      {{ d.location ? `${d.location.lat.toFixed(4)}, ${d.location.lon.toFixed(4)}` : '—' }}
      · {{ d.media.length }} {{ t('media').toLowerCase() }}
      <template v-if="d.notes"> · {{ d.notes.slice(0, 40) }}</template>
    </div>
  </router-link>
</template>
