<!-- Share a link: the phone's share sheet where there is one, else the link is copied.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { ref } from 'vue'
import Icon from './Icon.vue'
import { t } from '../lib/i18n.js'

const props = defineProps({ url: String, title: String, label: Boolean })
const copied = ref(false)

async function share() {
  if (navigator.share) {
    try { await navigator.share({ title: props.title, url: props.url }); return } catch (e) { if (e?.name === 'AbortError') return }
  }
  try {
    await navigator.clipboard.writeText(props.url)
    copied.value = true
    setTimeout(() => { copied.value = false }, 2000)
  } catch { window.prompt(t('shareBtn'), props.url) }
}
</script>

<template>
  <button type="button" class="btn-sm" :title="t('shareBtn')" :aria-label="t('shareBtn')" @click="share">
    <Icon :name="copied ? 'check' : 'share'" size="16" /><template v-if="label || copied">{{ copied ? t('linkCopied') : t('shareBtn') }}</template>
  </button>
</template>
