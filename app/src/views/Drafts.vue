<!-- Drafts on this phone and sent reports. Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later. -->
<script setup>
import { computed, onMounted, ref } from 'vue'
import { listDrafts } from '../lib/drafts.js'
import { lang, t } from '../lib/i18n.js'
import Icon from '../components/Icon.vue'

const all = ref([])
onMounted(async () => { all.value = await listDrafts() })

// Open drafts first (there is still something to do), then sent reports; newest first in each
const byNewest = (a, b) => new Date(b.observedAt) - new Date(a.observedAt)
const open = computed(() => all.value.filter((d) => d.status !== 'submitted').sort(byNewest))
const sent = computed(() => all.value.filter((d) => d.status === 'submitted').sort(byNewest))

function when(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}
</script>

<template>
  <div class="acct">
    <h1 class="page-title">{{ t('draftsTitle') }}</h1>

    <div v-if="!all.length" class="empty">
      <Icon name="inbox" size="36" />
      <p>{{ t('noDrafts') }}</p>
    </div>

    <template v-for="group in [{ key: 'draft', items: open }, { key: 'sent', items: sent }]" :key="group.key">
      <section v-if="group.items.length">
        <h2 class="list-head">{{ t(group.key === 'draft' ? 'draftsOpen' : 'draftsSent') }} <span>{{ group.items.length }}</span></h2>
        <div class="acct-card acct-list">
          <router-link v-for="d in group.items" :key="d.id" :to="`/report/${d.id}`" class="acct-row acct-action report-row">
            <span :class="['kind', d.report === 'pit' ? 'kind-pit' : 'kind-cond']">
              <Icon :name="d.report === 'pit' ? 'pit' : 'snow'" size="18" />
            </span>
            <span class="acct-row-text">
              <strong>{{ d.report === 'pit' ? t('pitTests') : t('conditions') }}</strong>
              <small class="report-meta">
                <span>{{ when(d.observedAt) }}</span>
                <span v-if="d.location"><Icon name="pin" size="12" />{{ d.location.lat.toFixed(3) }}, {{ d.location.lon.toFixed(3) }}</span>
                <span v-if="d.media.length"><Icon name="image" size="12" />{{ d.media.length }}</span>
              </small>
              <small v-if="d.notes" class="report-notes">{{ d.notes }}</small>
            </span>
            <Icon name="chevron" size="16" class="muted" />
          </router-link>
        </div>
      </section>
    </template>
  </div>
</template>
