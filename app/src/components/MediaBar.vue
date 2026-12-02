<!-- Photos, video and voice for any report (O-12, O-21): Photo and Video open the camera, Gallery picks
     existing photos and videos (several at once), Voice records a note.
     Photos are resized on the phone (about 2,048 px) and re-saved, which also drops their hidden
     location data; videos are checked against the 90 s limit. Kept on the phone until uploaded.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { addMedia, mediaBlob, removeMedia } from '../lib/drafts.js'
import { t } from '../lib/i18n.js'
import Icon from './Icon.vue'

const props = defineProps({ draft: Object, readonly: Boolean })
const fileInput = ref(null)
const photoInput = ref(null)
const videoInput = ref(null)
const recorder = ref(null)
const thumbs = ref({})
const busy = ref(false)
const warn = ref(null)
let stopTimer = null
const VOICE_MAX_S = 180 // O-12
const VIDEO_MAX_S = 90 // O-12
const PHOTO_MAX_PX = 2048 // O-12
const MAX_ITEMS = 20 // database limit (media_count)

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

// Resize and re-save as JPEG; turned the right way up from the photo's own orientation.
// Re-saving through a canvas keeps only the pixels, so EXIF data (including GPS) is dropped.
async function shrinkPhoto(file) {
  try {
    const img = await createImageBitmap(file, { imageOrientation: 'from-image' })
    const scale = Math.min(1, PHOTO_MAX_PX / Math.max(img.width, img.height))
    const w = Math.round(img.width * scale), h = Math.round(img.height * scale)
    const canvas = document.createElement('canvas')
    canvas.width = w; canvas.height = h
    canvas.getContext('2d').drawImage(img, 0, 0, w, h)
    img.close?.()
    return await new Promise((resolve, reject) => canvas.toBlob((b) => (b ? resolve(b) : reject(new Error('encode'))), 'image/jpeg', 0.85))
  } catch {
    return null // a format the browser can't decode (e.g. some HEIC): keep the original
  }
}

function videoDuration(file) {
  return new Promise((resolve) => {
    const v = document.createElement('video')
    v.preload = 'metadata'
    v.onloadedmetadata = () => { URL.revokeObjectURL(v.src); resolve(v.duration) }
    v.onerror = () => { URL.revokeObjectURL(v.src); resolve(null) }
    v.src = URL.createObjectURL(file)
  })
}

async function onFiles(ev) {
  warn.value = null
  busy.value = true
  try {
    for (const f of ev.target.files) {
      if (props.draft.media.length >= MAX_ITEMS) { warn.value = t('mediaTooMany'); break }
      if (f.type.startsWith('video/')) {
        const d = await videoDuration(f)
        if (d && d > VIDEO_MAX_S + 1) { warn.value = t('videoTooLong'); continue }
        await addMedia(props.draft, 'video', f, f.name, d ? Math.round(d) : null)
      } else if (f.type.startsWith('image/') || !f.type) {
        const small = await shrinkPhoto(f)
        await addMedia(props.draft, 'photo', small || f, f.name)
        await thumb(props.draft.media[props.draft.media.length - 1])
      }
    }
  } finally {
    busy.value = false
    ev.target.value = ''
  }
}

async function toggleVoice() {
  if (recorder.value) return stopRecording()
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
  const rec = new MediaRecorder(stream)
  const chunks = []
  const started = Date.now()
  rec.ondataavailable = (e) => chunks.push(e.data)
  rec.onstop = async () => {
    stream.getTracks().forEach((tr) => tr.stop())
    await addMedia(props.draft, 'audio', new Blob(chunks, { type: rec.mimeType || 'audio/webm' }), 'voice',
      Math.round((Date.now() - started) / 1000))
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
  <div v-if="!readonly" class="media-row media-row-4">
    <button type="button" class="media-btn" :disabled="busy" @click="photoInput.click()">
      <Icon name="camera" size="20" />{{ t('photoShort') }}</button>
    <button type="button" class="media-btn" :disabled="busy" @click="videoInput.click()">
      <Icon name="video" size="20" />{{ t('video') }}</button>
    <button type="button" class="media-btn" :disabled="busy" @click="fileInput.click()">
      <Icon name="image" size="20" />{{ busy ? t('mediaWorking') : t('gallery') }}</button>
    <button type="button" :class="['media-btn', { rec: recorder }]" @click="toggleVoice">
      <Icon :name="recorder ? 'stop' : 'mic'" size="20" />{{ recorder ? t('stop') : t('voice') }}
    </button>
  </div>
  <!-- Photo and Video open the camera straight away ("capture"); Gallery opens the phone's picker.
       Android 13+ shows its photo picker without a camera option, so one button can't do both. -->
  <input ref="photoInput" type="file" accept="image/*" capture="environment" hidden @change="onFiles" />
  <input ref="videoInput" type="file" accept="video/*" capture="environment" hidden @change="onFiles" />
  <input ref="fileInput" type="file" accept="image/*,video/*" multiple hidden @change="onFiles" />
  <p v-if="recorder" class="r-rec"><span class="rec-dot"></span>{{ t('recording') }}</p>
  <p v-if="warn" class="r-banner err">{{ warn }}</p>
  <div v-if="draft.media.length" class="thumbs r-gap">
    <div v-for="m in draft.media" :key="m.id" class="thumb">
      <img v-if="thumbs[m.id]" :src="thumbs[m.id]" alt="" />
      <Icon v-else :name="m.kind === 'video' ? 'video' : m.kind === 'audio' ? 'mic' : 'camera'" size="24" />
      <span v-if="m.duration" class="thumb-dur">{{ m.duration }} s</span>
      <span v-if="m.uploaded === true" class="thumb-up"><Icon name="check" size="12" /></span>
      <button v-if="!readonly" type="button" @click="drop(m)" :aria-label="t('remove')"><Icon name="close" size="14" /></button>
    </div>
  </div>
  <p v-if="draft.media.length && !readonly" class="fine r-gap">{{ t('mediaPending') }}</p>
</template>
