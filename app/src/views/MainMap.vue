<!-- Main screen: the map (O-20). Pins of published observations, background switch, menu, one ➕ (O-21).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import L from 'leaflet'
import { BASES, GREECE, gpsIcon, initialBase, pinIcon, rememberBase } from '../lib/mapbase.js'
import { listDrafts, newDraft, saveDraft } from '../lib/drafts.js'
import { isReviewer, session, supabase } from '../lib/supabase.js'
import { aspectName } from '../lib/terrain.js'
import { lang, setLang, t } from '../lib/i18n.js'

const router = useRouter()
const mapEl = ref(null)
const period = ref('d7')
const base = ref(initialBase())
const sheet = ref(null) // null | 'menu' | 'layers'
const draftCount = ref(0)
const error = ref(null)
let map = null
let baseLayer = null
let pins = null
let me = null

function seasonStart() {
  const now = new Date()
  const y = now.getMonth() >= 8 ? now.getFullYear() : now.getFullYear() - 1 // season starts 1 October
  return new Date(Date.UTC(y, 9, 1))
}
function since() {
  if (period.value === 'season') return seasonStart()
  return new Date(Date.now() - (period.value === 'd7' ? 7 : 30) * 86400000)
}

onMounted(async () => {
  await nextTick()
  map = L.map(mapEl.value, { zoomControl: false, attributionControl: true }).setView(GREECE, 7)
  L.control.zoom({ position: 'bottomright' }).addTo(map)
  setBase(base.value)
  pins = L.layerGroup().addTo(map)
  load()
  draftCount.value = (await listDrafts()).filter((d) => d.status !== 'submitted').length
})
onBeforeUnmount(() => { if (map) map.remove() })
watch(period, load)

function setBase(b) {
  if (baseLayer) map.removeLayer(baseLayer)
  baseLayer = BASES[b].make().addTo(map)
  base.value = b
  rememberBase(b)
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])
}
function when(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

function popup(o) {
  const head = `<strong>${esc(o.kind === 'pit' ? t('pitTests') : t('conditions'))}</strong><br>`
    + `${esc(o.nickname || t('noNickname'))}${o.verified_observer ? ' ✓' : ''} · ${esc(when(o.observed_at))}<br>`
    + `${o.elevation_m ?? '–'} m · ${o.slope_deg ?? '–'}° · ${aspectName(o.aspect_deg)}`
  const bits = []
  const signs = (o.signs || []).filter((s) => s !== 'none')
  if (signs.length) bits.push(`⚠ ${esc(signs.map(t).join(', '))}`)
  if (o.avalanches?.length) bits.push(`⚠ ${esc(t('avalanchesSeen'))}: ${o.avalanches.length}`)
  if (o.new_snow_cm != null) bits.push(`${esc(t('newSnow'))}: ${o.new_snow_cm}`)
  const tests = o.pit?.snowProfileResults?.stbTests || []
  if (tests.length) bits.push(esc(tests.map((x) => x.notation).join(' · ')))
  return `${head}${bits.length ? '<br>' + bits.join('<br>') : ''}`
    + `<br><a href="#/obs/${o.id}">${esc(t('more'))} →</a>`
}

async function load() {
  error.value = null
  const { data, error: e } = await supabase.from('published_observations').select('*')
    .gte('observed_at', since().toISOString()).order('observed_at', { ascending: false }).limit(1000)
  if (e) { error.value = e.message; return }
  pins.clearLayers()
  for (const o of data) {
    const ll = [Number(o.lat), Number(o.lon)]
    if (o.blur_location) L.circle(ll, { radius: 600, color: '#ffcc33', weight: 1, fillOpacity: 0.08, interactive: false }).addTo(pins)
    L.marker(ll, { icon: pinIcon(o) }).bindPopup(popup(o)).addTo(pins)
  }
}

function locateMe() {
  if (!('geolocation' in navigator)) return
  navigator.geolocation.getCurrentPosition((p) => {
    const ll = [p.coords.latitude, p.coords.longitude]
    if (me) me.setLatLng(ll); else me = L.marker(ll, { icon: gpsIcon(), interactive: false }).addTo(map)
    map.setView(ll, Math.max(map.getZoom(), 13))
  }, () => {}, { enableHighAccuracy: true, timeout: 20000 })
}

async function newReport() {
  const d = newDraft()
  await saveDraft(d)
  router.push(`/report/${d.id}`)
}
</script>

<template>
  <div class="mapscreen">
    <div ref="mapEl" class="mapfull"></div>

    <div class="map-top">
      <div class="chips">
        <button v-for="p in ['d7', 'd30', 'season']" :key="p" :class="['chip', 'chip-map', { on: period === p }]"
          @click="period = p">{{ t(p) }}</button>
      </div>
      <div class="chips">
        <button class="chip chip-map" @click="sheet = sheet === 'layers' ? null : 'layers'" :aria-label="t('mapLayers')">🗺️</button>
        <button class="chip chip-map" @click="sheet = sheet === 'menu' ? null : 'menu'" :aria-label="t('menu')">
          ☰<span v-if="draftCount" class="count">{{ draftCount }}</span>
        </button>
      </div>
    </div>

    <div v-if="error" class="status err map-msg">{{ error }}</div>

    <button class="locate" @click="locateMe" aria-label="GPS">◎</button>
    <button class="fab" @click="newReport">＋ <span>{{ t('newReport') }}</span></button>

    <div v-if="sheet" class="sheet-backdrop" @click="sheet = null"></div>
    <div v-if="sheet === 'layers'" class="sheet">
      <h2>{{ t('mapLayers') }}</h2>
      <button v-for="(b, key) in BASES" :key="key" :class="['toggle', 'wide-toggle', { on: base === key }]"
        @click="setBase(key); sheet = null">{{ b.label[lang === 'en' ? 1 : 0] }}</button>
    </div>
    <div v-if="sheet === 'menu'" class="sheet">
      <router-link to="/drafts" class="toggle wide-toggle">📝 {{ t('drafts') }} <span v-if="draftCount" class="count">{{ draftCount }}</span></router-link>
      <router-link to="/account" class="toggle wide-toggle">👤 {{ session ? t('account') : t('signIn') }}</router-link>
      <router-link v-if="isReviewer" to="/review" class="toggle wide-toggle">✔ {{ t('review') }}</router-link>
      <button class="toggle wide-toggle" @click="setLang(lang === 'el' ? 'en' : 'el')">🌐 {{ lang === 'el' ? 'English' : 'Ελληνικά' }}</button>
      <p class="hint">{{ t('unverified') }}</p>
    </div>
  </div>
</template>
