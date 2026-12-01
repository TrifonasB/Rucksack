<!-- Review a draft, add details and send it (O-02, O-07, O-15).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import L from 'leaflet'
import markerIcon from 'leaflet/dist/images/marker-icon.png'
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png'
import markerShadow from 'leaflet/dist/images/marker-shadow.png'
import { deleteDraft, loadDraft, mediaBlob, removeMedia, saveDraft } from '../lib/drafts.js'
import { submitDraft } from '../lib/submit.js'
import { aspectName, terrainAt } from '../lib/terrain.js'
import { session } from '../lib/supabase.js'
import { t } from '../lib/i18n.js'

const props = defineProps({ id: String })
const router = useRouter()
const draft = ref(null)
const mapEl = ref(null)
const thumbs = ref({})
const message = ref(null) // { kind: 'ok'|'err', text }
const busy = ref(false)
const confirmDelete = ref(false)
const autoState = ref('idle') // idle | loading | done | failed
let map = null
let marker = null

const SIGNS = ['whumpf', 'cracks', 'recent_avalanches', 'none']
const SURFACES = ['powder', 'wind_affected', 'crust', 'wet', 'ice', 'sastrugi', 'other']
const SNOW = [0, 5, 10, 20, 30, 50]
const GREECE = [39.0, 22.0]

const sent = computed(() => draft.value?.status === 'submitted')
const observedLocal = computed({
  get: () => {
    const d = new Date(draft.value.observedAt)
    return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
  },
  set: (v) => { draft.value.observedAt = new Date(v).toISOString() },
})

onMounted(async () => {
  draft.value = await loadDraft(props.id)
  if (!draft.value) return router.replace('/')
  for (const m of draft.value.media) {
    if (m.kind === 'photo') {
      const blob = await mediaBlob(m.id)
      if (blob) thumbs.value[m.id] = URL.createObjectURL(blob)
    }
  }
  await nextTick()
  initMap()
  if (draft.value.location && !Object.keys(draft.value.auto).length) fillAuto()
})

onBeforeUnmount(() => {
  Object.values(thumbs.value).forEach((u) => URL.revokeObjectURL(u))
  if (map) map.remove()
})

watch(draft, (d) => { if (d) saveDraft(d) }, { deep: true })

function initMap() {
  const loc = draft.value.location
  map = L.map(mapEl.value, { zoomControl: true }).setView(loc ? [loc.lat, loc.lon] : GREECE, loc ? 14 : 6)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 17,
    attribution: '© OpenStreetMap contributors',
  }).addTo(map)
  if (loc) placeMarker(loc.lat, loc.lon)
  if (!sent.value) {
    map.on('click', (e) => {
      // A tap on the zoomed-out map only zooms in; the pin is placed once the map is close enough.
      if (map.getZoom() < 12) { map.setView(e.latlng, Math.min(map.getZoom() + 4, 13)); return }
      setLocation(e.latlng.lat, e.latlng.lng)
    })
  }
}

const icon = L.icon({ iconUrl: markerIcon, iconRetinaUrl: markerIcon2x, shadowUrl: markerShadow,
  iconSize: [25, 41], iconAnchor: [12, 41] })

function placeMarker(lat, lon) {
  if (marker) { marker.setLatLng([lat, lon]); return }
  marker = L.marker([lat, lon], { draggable: !sent.value, icon }).addTo(map)
  marker.on('dragend', () => { const p = marker.getLatLng(); setLocation(p.lat, p.lng) })
}

function setLocation(lat, lon) {
  draft.value.location = { lat, lon, accuracy: null, source: 'map' }
  placeMarker(lat, lon)
  draft.value.auto = {}
  fillAuto()
}

async function fillAuto() {
  autoState.value = 'loading'
  try {
    draft.value.auto = await terrainAt(draft.value.location.lat, draft.value.location.lon)
    autoState.value = 'done'
  } catch {
    autoState.value = 'failed'
  }
}

function toggle(list, value) {
  const arr = draft.value[list]
  const i = arr.indexOf(value)
  if (i >= 0) arr.splice(i, 1)
  else {
    if (list === 'signs') {
      // "none" excludes the others and vice versa
      if (value === 'none') arr.splice(0, arr.length)
      else { const n = arr.indexOf('none'); if (n >= 0) arr.splice(n, 1) }
    }
    arr.push(value)
  }
}

function overrideValue(key, ev) {
  const v = ev.target.value === '' ? null : Number(ev.target.value)
  draft.value.override[key] = v
}

async function dropMedia(m) {
  if (thumbs.value[m.id]) URL.revokeObjectURL(thumbs.value[m.id])
  delete thumbs.value[m.id]
  await removeMedia(draft.value, m.id)
}

async function send() {
  message.value = null
  if (!session.value) { message.value = { kind: 'err', text: t('needSignIn') }; return }
  if (!draft.value.location) { message.value = { kind: 'err', text: t('needLocation') }; return }
  if (!navigator.onLine) { message.value = { kind: 'err', text: t('offline') }; return }
  busy.value = true
  try {
    if (!Object.keys(draft.value.auto).length) await fillAuto()
    await submitDraft(draft.value)
    message.value = { kind: 'ok', text: t('sentOk') }
  } catch (e) {
    message.value = { kind: 'err', text: e.message === 'needLocation' ? t('needLocation') : `${e.message || e}` }
  } finally {
    busy.value = false
  }
}

async function remove() {
  if (!confirmDelete.value) { confirmDelete.value = true; return }
  await deleteDraft(draft.value)
  router.replace('/')
}
</script>

<template>
  <template v-if="draft">
    <div v-if="sent" class="status ok">✅ {{ t('sentOk') }}</div>

    <h2>{{ t('where') }}</h2>
    <div ref="mapEl" class="map"></div>
    <p class="hint" v-if="!sent">{{ t('tapMap') }}</p>
    <p class="hint" v-if="draft.location">
      {{ draft.location.lat.toFixed(5) }}, {{ draft.location.lon.toFixed(5) }}
      <template v-if="draft.location.accuracy"> (±{{ draft.location.accuracy }} m GPS)</template>
      <template v-if="draft.auto.elevation_m != null">
        · {{ draft.override.elevation_m ?? draft.auto.elevation_m }} m
        · {{ draft.override.slope_deg ?? draft.auto.slope_deg }}°
        · {{ aspectName(draft.override.aspect_deg ?? draft.auto.aspect_deg) }}
      </template>
    </p>
    <p class="hint" v-if="autoState === 'failed'">{{ t('autoFailed') }}</p>

    <fieldset :disabled="sent" style="border:0;padding:0;margin:0">
      <h2>{{ t('when') }}</h2>
      <input type="datetime-local" v-model="observedLocal" />

      <h2>{{ t('signs') }}</h2>
      <div class="grid">
        <button v-for="s in SIGNS" :key="s" type="button" :class="['toggle', { on: draft.signs.includes(s) }]"
          @click="toggle('signs', s)">{{ t(s) }}</button>
      </div>

      <h2>{{ t('newSnow') }}</h2>
      <div class="grid3">
        <button v-for="n in SNOW" :key="n" type="button" :class="['toggle', { on: draft.newSnowCm === n }]"
          @click="draft.newSnowCm = draft.newSnowCm === n ? null : n">{{ n === 50 ? '50+' : n }}</button>
      </div>
      <input type="number" inputmode="numeric" min="0" max="500" placeholder="…"
        :value="draft.newSnowCm ?? ''" @change="draft.newSnowCm = $event.target.value === '' ? null : Number($event.target.value)"
        style="margin-top:10px" />

      <h2>{{ t('surface') }}</h2>
      <div class="grid">
        <button v-for="s in SURFACES" :key="s" type="button" :class="['toggle', { on: draft.surface.includes(s) }]"
          @click="toggle('surface', s)">{{ t(s) }}</button>
      </div>

      <h2>{{ t('windTransport') }}</h2>
      <div class="grid3">
        <button type="button" :class="['toggle', { on: draft.windTransport === true }]"
          @click="draft.windTransport = draft.windTransport === true ? null : true">{{ t('yes') }}</button>
        <button type="button" :class="['toggle', { on: draft.windTransport === false }]"
          @click="draft.windTransport = draft.windTransport === false ? null : false">{{ t('no') }}</button>
      </div>

      <h2>{{ t('notes') }}</h2>
      <textarea v-model="draft.notes"></textarea>

      <h2>{{ t('media') }}</h2>
      <div class="thumbs">
        <div v-for="m in draft.media" :key="m.id" class="thumb">
          <img v-if="thumbs[m.id]" :src="thumbs[m.id]" alt="" />
          <span v-else>{{ m.kind === 'video' ? '🎥' : m.kind === 'audio' ? '🎙️' : '📷' }}</span>
          <button v-if="!sent" type="button" @click="dropMedia(m)" aria-label="remove">✕</button>
        </div>
      </div>
      <p class="hint" v-if="draft.media.length">{{ t('mediaPending') }}</p>
      <p class="hint">{{ t('pitSoon') }} {{ t('safety') }}</p>

      <details>
        <summary>{{ t('details') }}</summary>
        <div class="row">
          <label class="field"><span>{{ t('elevation') }}</span>
            <input type="number" inputmode="numeric" :placeholder="draft.auto.elevation_m ?? ''"
              :value="draft.override.elevation_m ?? ''" @change="overrideValue('elevation_m', $event)" /></label>
          <label class="field"><span>{{ t('slope') }}</span>
            <input type="number" inputmode="numeric" :placeholder="draft.auto.slope_deg ?? ''"
              :value="draft.override.slope_deg ?? ''" @change="overrideValue('slope_deg', $event)" /></label>
          <label class="field"><span>{{ t('aspect') }}</span>
            <input type="number" inputmode="numeric" :placeholder="draft.auto.aspect_deg ?? ''"
              :value="draft.override.aspect_deg ?? ''" @change="overrideValue('aspect_deg', $event)" /></label>
        </div>
        <p class="hint">{{ t('auto') }}: Copernicus GLO-90 (Open-Meteo)</p>
        <label class="check"><input type="checkbox" v-model="draft.blur" /> {{ t('blur') }}</label>
      </details>
    </fieldset>

    <div v-if="message" :class="['status', message.kind]">{{ message.text }}</div>
    <p v-if="!session && !sent" class="hint"><router-link to="/account">{{ t('signIn') }}</router-link></p>

    <button v-if="!sent" class="big primary" :disabled="busy" @click="send">
      {{ busy ? t('sending') : `📤 ${t('send')}` }}
    </button>
    <button class="btn danger wide" @click="remove">{{ confirmDelete ? t('confirmDelete') : t('deleteDraft') }}</button>
  </template>
</template>
