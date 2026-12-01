<!-- Main screen: the map (O-20). Pins of published observations, background switch, menu, one ➕ (O-21).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import L from 'leaflet'
import { BASES, GREECE, gpsIcon, initialBase, pinIcon, rememberBase } from '../lib/mapbase.js'
import { ASPECTS, SLOPE_CLASSES, aspectLayer, elevationLayer, filterLayer, slopeLayer } from '../lib/overlays.js'
import { inRange, loadRanges, rangeName } from '../lib/ranges.js'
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

// Terrain overlays (O-24), remembered on this phone
const ELEV_CHOICES = [1600, 1800, 2000, 2200]
function storedOverlays() {
  try { return JSON.parse(localStorage.getItem('overlays')) || {} } catch { return {} }
}
const DEFAULT_FILTER = { on: false, aspects: ['N', 'NE', 'E'], minSlope: 30, minElev: null }
const stored = storedOverlays()
const ov = ref({ slope: false, aspect: false, elev: null, ...stored, filter: { ...DEFAULT_FILTER, ...(stored.filter || {}) } })
const zoom = ref(7)
const layers = { slope: null, aspect: null, elev: null, filter: null }

// Compass layout for the aspect rose (null = centre cell)
const ROSE = ['NW', 'N', 'NE', 'W', null, 'E', 'SW', 'S', 'SE']
const SLOPE_MIN_CHOICES = [27, 30, 35, 40]

function applyOverlays() {
  for (const k of Object.keys(layers)) { if (layers[k]) { map.removeLayer(layers[k]); layers[k] = null } }
  if (ov.value.slope) layers.slope = slopeLayer().addTo(map)
  if (ov.value.aspect) layers.aspect = aspectLayer().addTo(map)
  if (ov.value.elev) layers.elev = elevationLayer(ov.value.elev).addTo(map)
  if (ov.value.filter.on) layers.filter = filterLayer(ov.value.filter).addTo(map)
  try { localStorage.setItem('overlays', JSON.stringify(ov.value)) } catch { /* private mode */ }
}
function toggleOverlay(k) { ov.value[k] = !ov.value[k]; applyOverlays() }
function setElev(v) { ov.value.elev = ov.value.elev === v ? null : v; applyOverlays() }
function toggleFilterAspect(a) {
  const arr = ov.value.filter.aspects
  const i = arr.indexOf(a)
  if (i >= 0) arr.splice(i, 1); else arr.push(a)
  applyOverlays()
}
function setFilter(key, v) { ov.value.filter[key] = v; applyOverlays() }
function filterSummary() {
  const f = ov.value.filter
  const asp = f.aspects.length && f.aspects.length < 8 ? ASPECTS.map((a) => a.name).filter((n) => f.aspects.includes(n)).join(' ') : t('allAspects')
  return `${asp} · ≥ ${f.minSlope}°${f.minElev ? ` · > ${f.minElev} m` : ''}`
}
const anyOverlay = () => ov.value.slope || ov.value.aspect || ov.value.elev || ov.value.filter.on

// Ranges (O-27, O-28) and the range panel (O-25): no rating yet, recent observations in the range
const observations = ref([])
const range = ref(null) // selected range feature
const rangeObs = () => (range.value ? observations.value.filter((o) => inRange(range.value, Number(o.lat), Number(o.lon))) : [])

function zoomToRange() {
  map.fitBounds(L.geoJSON(range.value).getBounds(), { padding: [20, 20] })
  sheet.value = null
}

async function drawRanges() {
  try {
    const fc = await loadRanges()
    L.geoJSON(fc, {
      style: { color: '#ffffff', weight: 2, dashArray: '6 6', fillColor: '#9fb3c8', fillOpacity: 0.08 },
      onEachFeature: (f, layer) => {
        layer.bindTooltip(() => rangeName(f, lang.value),
          { permanent: true, direction: 'center', className: 'range-label', interactive: true })
        const open = (e) => { L.DomEvent.stopPropagation(e); range.value = f; sheet.value = 'range' }
        layer.on('click', open)
        layer.getTooltip().on('click', open) // the name label is tappable too
      },
    }).addTo(map)
  } catch (e) {
    error.value = e.message
  }
}
const rgb = (c) => `rgb(${c[0]},${c[1]},${c[2]})`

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
  applyOverlays()
  const labelVisibility = () => map.getContainer().classList.toggle('hide-range-labels', map.getZoom() < 8)
  map.on('zoomend', () => { zoom.value = map.getZoom(); labelVisibility() })
  labelVisibility()
  drawRanges()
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
  observations.value = data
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

    <div class="rating-banner">⏳ {{ t('noDangerYet') }}</div>
    <div v-if="error" class="status err map-msg">{{ error }}</div>

    <button class="locate" @click="locateMe" aria-label="GPS">◎</button>
    <button class="fab" @click="newReport">＋ <span>{{ t('newReport') }}</span></button>

    <div v-if="sheet" class="sheet-backdrop" @click="sheet = null"></div>
    <div v-if="sheet === 'layers'" class="sheet">
      <h2>{{ t('mapLayers') }}</h2>
      <button v-for="(b, key) in BASES" :key="key" :class="['toggle', 'wide-toggle', { on: base === key }]"
        @click="setBase(key)">{{ b.label[lang === 'en' ? 1 : 0] }}</button>
      <h2>{{ t('overlays') }}</h2>
      <button :class="['toggle', 'wide-toggle', { on: ov.slope }]" @click="toggleOverlay('slope')">📐 {{ t('ovSlope') }}</button>
      <button :class="['toggle', 'wide-toggle', { on: ov.aspect }]" @click="toggleOverlay('aspect')">🧭 {{ t('ovAspect') }}</button>
      <p class="hint">⛰️ {{ t('ovElev') }}</p>
      <div class="grid4">
        <button v-for="e in ELEV_CHOICES" :key="e" :class="['toggle', { on: ov.elev === e }]" @click="setElev(e)">{{ e }}</button>
      </div>

      <h2>{{ t('terrainFilter') }}</h2>
      <button :class="['toggle', 'wide-toggle', { on: ov.filter.on }]" @click="setFilter('on', !ov.filter.on)">
        🎯 {{ ov.filter.on ? t('filterOn') : t('filterOff') }}</button>
      <template v-if="ov.filter.on">
        <p class="hint">{{ t('aspectPick') }}</p>
        <div class="rose">
          <template v-for="(a, i) in ROSE" :key="i">
            <button v-if="a" :class="['toggle', { on: ov.filter.aspects.includes(a) }]" @click="toggleFilterAspect(a)">{{ a }}</button>
            <span v-else class="rose-centre">🧭</span>
          </template>
        </div>
        <p class="hint">{{ t('minSlope') }}</p>
        <div class="grid4">
          <button v-for="s in SLOPE_MIN_CHOICES" :key="s" :class="['toggle', { on: ov.filter.minSlope === s }]"
            @click="setFilter('minSlope', s)">≥ {{ s }}°</button>
        </div>
        <p class="hint">{{ t('minElev') }}</p>
        <div class="grid5">
          <button :class="['toggle', { on: ov.filter.minElev == null }]" @click="setFilter('minElev', null)">{{ t('any') }}</button>
          <button v-for="e in ELEV_CHOICES" :key="e" :class="['toggle', { on: ov.filter.minElev === e }]"
            @click="setFilter('minElev', e)">{{ e }}</button>
        </div>
      </template>
      <p class="hint">{{ t('ovNote') }}</p>
    </div>

    <div v-if="anyOverlay() && !sheet" class="legend">
      <p v-if="zoom < 10 && (ov.slope || ov.aspect || ov.filter.on)" class="legend-zoom">🔍 {{ t('ovZoomIn') }}</p>
      <div v-if="ov.filter.on" class="legend-row">
        <span class="legend-item"><i style="background: rgb(230,20,60)"></i>🎯 {{ filterSummary() }}</span>
      </div>
      <div v-if="ov.slope" class="legend-row">
        <span v-for="s in SLOPE_CLASSES" :key="s.label" class="legend-item">
          <i :style="{ background: rgb(s.color) }"></i>{{ s.label }}</span>
      </div>
      <div v-if="ov.aspect" class="legend-row">
        <span v-for="a in ASPECTS" :key="a.name" class="legend-item"><i :style="{ background: rgb(a.color) }"></i>{{ a.name }}</span>
      </div>
      <div v-if="ov.elev" class="legend-row">
        <span class="legend-item"><i style="background: rgb(60,140,255)"></i>&gt; {{ ov.elev }} m</span>
      </div>
    </div>
    <div v-if="sheet === 'range' && range" class="sheet">
      <h1>{{ rangeName(range, lang) }}</h1>
      <p class="hint">{{ t('summitApprox') }} {{ range.properties.summit_m }} m · {{ range.properties.area_km2 }} km²</p>
      <div class="status">⏳ {{ t('noRatingYet') }} — {{ t('noRatingWhy') }}</div>
      <button class="btn wide" @click="zoomToRange">🔍 {{ t('zoomToRange') }}</button>
      <h2>{{ t('recentObs') }} ({{ t(period) }})</h2>
      <p v-if="!rangeObs().length" class="hint">{{ t('nothingHere') }}</p>
      <router-link v-for="o in rangeObs()" :key="o.id" :to="`/obs/${o.id}`" class="card">
        <strong>{{ o.kind === 'pit' ? t('pitTests') : t('conditions') }}</strong> · {{ when(o.observed_at) }}
        <div class="meta">{{ o.elevation_m ?? '–' }} m · {{ o.slope_deg ?? '–' }}° · {{ aspectName(o.aspect_deg) }}
          <template v-if="(o.signs || []).some((s) => s !== 'none') || o.avalanches?.length"> · ⚠</template></div>
      </router-link>
      <p class="hint">{{ t('outlineDraft') }}</p>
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
