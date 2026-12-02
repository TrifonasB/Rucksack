<!-- Photos, videos and voice notes of a sent report, from R2 (O-12).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onMounted, ref } from 'vue'
import { mediaLinks } from '../lib/media.js'
import { t } from '../lib/i18n.js'
import Icon from './Icon.vue'

const props = defineProps({ observationId: String, expected: Number })
const items = ref([])
const hidden = ref(0)
const state = ref('loading')

onMounted(async () => {
  try {
    const r = await mediaLinks(props.observationId)
    items.value = r.items
    hidden.value = r.hidden || 0
    state.value = 'done'
  } catch {
    state.value = 'failed'
  }
})
</script>

<template>
  <div v-if="state === 'loading' && expected" class="fine">{{ t('mediaLoading') }}</div>
  <p v-else-if="state === 'failed'" class="fine">{{ t('mediaLoadFailed') }}</p>
  <template v-else-if="state === 'done'">
    <div v-if="items.length" class="gallery">
      <template v-for="m in items" :key="m.id">
        <a v-if="m.kind === 'photo'" :href="m.url" target="_blank" rel="noopener" class="g-photo">
          <img :src="m.url" alt="" loading="lazy" /></a>
        <video v-else-if="m.kind === 'video'" :src="m.url" controls playsinline preload="metadata" class="g-video"></video>
        <div v-else class="g-audio"><Icon name="mic" size="18" />
          <audio :src="m.url" controls preload="none"></audio></div>
      </template>
    </div>
    <p v-if="expected && items.length + hidden < expected" class="fine">
      {{ expected - items.length - hidden }} {{ t('mediaMissing') }}</p>
    <p v-if="hidden" class="fine">{{ hidden }} {{ t('mediaHiddenBlur') }}</p>
  </template>
</template>
