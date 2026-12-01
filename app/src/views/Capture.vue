<!-- On site: capture first, describe later (O-02).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { addMedia, loadDraft, saveDraft } from '../lib/drafts.js'
import { t } from '../lib/i18n.js'

const props = defineProps({ id: String })
const router = useRouter()
const draft = ref(null)
const gps = ref('waiting') // waiting | fix | error
const photoInput = ref(null)
const videoInput = ref(null)
const recorder = ref(null)
const recordStart = ref(0)
let watchId = null
let stopTimer = null

const VOICE_MAX_S = 180 // O-12

onMounted(async () => {
  draft.value = await loadDraft(props.id)
  if (!draft.value) return router.replace('/')
  if (!('geolocation' in navigator)) { gps.value = 'error'; return }
  // Keep the best fix for up to a minute, or until it is better than 15 m.
  watchId = navigator.geolocation.watchPosition(async (p) => {
    const { latitude: lat, longitude: lon, accuracy } = p.coords
    const cur = draft.value.location
    if (!cur || accuracy < (cur.accuracy ?? Infinity)) {
      draft.value.location = { lat, lon, accuracy: Math.round(accuracy), source: 'gps' }
      await saveDraft(draft.value)
    }
    gps.value = 'fix'
    if (accuracy <= 15) stopGps()
  }, () => { if (!draft.value.location) gps.value = 'error' },
  { enableHighAccuracy: true, maximumAge: 0, timeout: 60000 })
  setTimeout(() => { stopGps(); if (draft.value && !draft.value.location) gps.value = 'error' }, 60000)
})

function stopGps() {
  if (watchId != null) { navigator.geolocation.clearWatch(watchId); watchId = null }
}

onBeforeUnmount(() => { stopGps(); stopRecording() })

async function onFiles(kind, ev) {
  for (const f of ev.target.files) await addMedia(draft.value, kind, f, f.name)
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
    const blob = new Blob(chunks, { type: rec.mimeType || 'audio/webm' })
    await addMedia(draft.value, 'audio', blob, 'voice')
  }
  rec.start()
  recorder.value = rec
  recordStart.value = Date.now()
  stopTimer = setTimeout(stopRecording, VOICE_MAX_S * 1000)
}

function stopRecording() {
  clearTimeout(stopTimer)
  if (recorder.value && recorder.value.state !== 'inactive') recorder.value.stop()
  recorder.value = null
}

function finish() {
  stopGps()
  stopRecording()
  router.push('/')
}
</script>

<template>
  <template v-if="draft">
    <div :class="['status', gps === 'error' ? 'err' : 'ok']">
      <template v-if="gps === 'waiting' && !draft.location">🛰️ {{ t('gpsWaiting') }}</template>
      <template v-else-if="draft.location">
        📍 {{ t('gpsFix') }}: {{ draft.location.lat.toFixed(5) }}, {{ draft.location.lon.toFixed(5) }}
        ({{ t('accuracy') }} ±{{ draft.location.accuracy }} m)
      </template>
      <template v-else>{{ t('gpsError') }}</template>
    </div>

    <div class="grid3">
      <button class="toggle capture-btn" @click="photoInput.click()"><span class="icon">📷</span>{{ t('photo') }}</button>
      <button class="toggle capture-btn" @click="videoInput.click()"><span class="icon">🎥</span>{{ t('video') }}</button>
      <button :class="['toggle', 'capture-btn', { on: recorder }]" @click="toggleVoice">
        <span class="icon">{{ recorder ? '⏹️' : '🎙️' }}</span>{{ recorder ? t('stop') : t('voice') }}
      </button>
    </div>
    <input ref="photoInput" type="file" accept="image/*" capture="environment" multiple hidden @change="onFiles('photo', $event)" />
    <input ref="videoInput" type="file" accept="video/*" capture="environment" hidden @change="onFiles('video', $event)" />

    <p v-if="recorder" class="status">🔴 {{ t('recording') }}</p>
    <p class="hint">{{ draft.media.length }} {{ t('media').toLowerCase() }}</p>

    <label class="field">
      <span>{{ t('notes') }}</span>
      <textarea v-model="draft.notes" @change="saveDraft(draft)"></textarea>
    </label>

    <button class="big primary" @click="finish">✅ {{ t('done') }}</button>
  </template>
</template>
