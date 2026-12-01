<!-- Drafts on this phone and sent reports. Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later. -->
<script setup>
import { onMounted, ref } from 'vue'
import { listDrafts } from '../lib/drafts.js'
import { lang, t } from '../lib/i18n.js'

const drafts = ref([])
onMounted(async () => { drafts.value = await listDrafts() })

function when(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}
</script>

<template>
  <h1>{{ t('draftsTitle') }}</h1>
  <p v-if="!drafts.length" class="hint">{{ t('noDrafts') }}</p>
  <router-link v-for="d in drafts" :key="d.id" :to="`/report/${d.id}`" class="card">
    <span :class="['badge', d.status === 'submitted' ? 'sent' : 'draft']">
      {{ d.status === 'submitted' ? t('sent') : t('draft') }}
    </span>
    <strong> {{ d.report === 'pit' ? t('pitTests') : t('conditions') }} · {{ when(d.observedAt) }}</strong>
    <div class="meta">
      {{ d.location ? `${d.location.lat.toFixed(4)}, ${d.location.lon.toFixed(4)}` : '—' }}
      · {{ d.media.length }} {{ t('media').toLowerCase() }}
      <template v-if="d.notes"> · {{ d.notes.slice(0, 40) }}</template>
    </div>
  </router-link>
</template>
