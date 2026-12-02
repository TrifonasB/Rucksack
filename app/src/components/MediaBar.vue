<!-- Photo, video and voice for any report (O-12, O-21). Kept on the phone until upload exists.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { addMedia, mediaBlob, removeMedia } from '../lib/drafts.js'
import { t } from '../lib/i18n.js'
import Icon from './Icon.vue'

const props = defineProps({ draft: Object, readonly: Boolean })
const photoInput = ref(null)
const videoInput = ref(null)
const recorder = ref(null)
const thumbs = ref({})
let stopTimer = null
const VOICE_MAX_S = 180 // O-12

onMounted(async () => {
  for (const m of props.draft.media) await thumb(m)
})
onBeforeUnmount(() => {
  stopRecording()
  Object.values(thumbs.value).forEach((u) => URL.revokeObjectURL(u))
})

async function thumb(m) {
  if (m.kind !== 'photo') return
  const blob = await mediaBlob(m.id)
  if (blob) thumbs.value[m.id] = URL.createObjectURL(blob)
}

async function onFiles(kind, ev) {
  for (const f of ev.target.files) {
    await addMedia(props.draft, kind, f, f.name)
    await thumb(props.draft.media[props.draft.media.length - 1])
  }
  ev.target.value = ''
}

async function toggleVoice() {
  if (recorder.value) return stopRecording()
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
  const rec = new MediaRecorder(stream)
  const chunks = []
  rec.ondataavailable = (e) => chunks.push(e.data)
  rec.onstop = async () => {
    stream.getTracks().forEach((tr) => tr.stop())
    await addMedia(props.draft, 'audio', new Blob(chunks, { type: rec.mimeType || 'audio/webm' }), 'voice')
  }
  rec.start()
  recorder.value = rec
  stopTimer = setTimeout(stopRecording, VOICE_MAX_S * 1000)
}

function stopRecording() {
  clearTimeout(stopTimer)
  if (recorder.value && recorder.value.state !== 'inactive') recorder.value.stop()
  recorder.value = null
}

async function drop(m) {
  if (thumbs.value[m.id]) URL.revokeObjectURL(thumbs.value[m.id])
  delete thumbs.value[m.id]
  await removeMedia(props.draft, m.id)
}
</script>

<template>
  <div v-if="!readonly" class="media-row">
    <button type="button" class="media-btn" @click="photoInput.click()"><Icon name="camera" size="20" />{{ t('photo') }}</button>
    <button type="button" class="media-btn" @click="videoInput.click()"><Icon name="video" size="20" />{{ t('video') }}</button>
    <button type="button" :class="['media-btn', { rec: recorder }]" @click="toggleVoice">
      <Icon :name="recorder ? 'stop' : 'mic'" size="20" />{{ recorder ? t('stop') : t('voice') }}
    </button>
  </div>
  <input ref="photoInput" type="file" accept="image/*" capture="environment" multiple hidden @change="onFiles('photo', $event)" />
  <input ref="videoInput" type="file" accept="video/*" capture="environment" hidden @change="onFiles('video', $event)" />
  <p v-if="recorder" class="r-rec"><span class="rec-dot"></span>{{ t('recording') }}</p>
  <div v-if="draft.media.length" class="thumbs r-gap">
    <div v-for="m in draft.media" :key="m.id" class="thumb">
      <img v-if="thumbs[m.id]" :src="thumbs[m.id]" alt="" />
      <Icon v-else :name="m.kind === 'video' ? 'video' : m.kind === 'audio' ? 'mic' : 'camera'" size="24" />
      <button v-if="!readonly" type="button" @click="drop(m)" :aria-label="t('remove')"><Icon name="close" size="14" /></button>
    </div>
  </div>
  <p v-if="draft.media.length" class="fine r-gap">{{ t('mediaPending') }}</p>
</template>
