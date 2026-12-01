<!-- Main screen: the map (O-20). Pins of published observations, background switch, menu, one ➕ (O-21).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  BASES, FIRST_LABEL, START_ZOOM, circlePolygon, createMap, featureBounds, gpsElement, initialBase, maplibregl,
  pinElement, rememberBase, setBase as showBase, setMapLang,
} from '../lib/mapbase.js'
import { ASPECTS, SLOPE_CLASSES, addOverlay, removeOverlay } from '../lib/overlays.js'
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
let pins = [] // maplibregl.Marker[]
let me = null

// Terrain overlays (O-24), remembered on this phone
const ELEV_CHOICES = [1600, 1800, 2000, 2200]
function storedOverlays() {
  try { return JSON.parse(localStorage.getItem('overlays')) || {} } catch { return {} }
}
const DEFAULT_FILTER = { on: false, aspects: ['N', 'NE', 'E'], minSlope: 30, minElev: null }
const stored = storedOverlays()
const ov = ref({ slope: false, aspect: false, elev: null, ...stored, filter: { ...DEFAULT_FILTER, ...(stored.filter || {}) } })
const zoom = ref(START_ZOOM)

// Compass layout for the aspect rose (null = centre cell)
const ROSE = ['NW', 'N', 'NE', 'W', null, 'E', 'SW', 'S', 'SE']
const SLOPE_MIN_CHOICES = [27, 30, 35, 40]

// Overlays sit under the labels, in this order (filter on top)
function applyOverlays() {
  for (const k of ['slope', 'aspect', 'elev', 'filter']) removeOverlay(map, k)
  const f = ov.value.filter
  if (ov.value.slope) addOverlay(map, 'slope', {}, FIRST_LABEL)
  if (ov.value.aspect) addOverlay(map, 'aspect', {}, FIRST_LABEL)
  if (ov.value.elev) addOverlay(map, 'elev', { min: ov.value.elev }, FIRST_LABEL)
  if (f.on) addOverlay(map, 'filter', { a: f.aspects.join(','), s: f.minSlope, e: f.minElev }, FIRST_LABEL)
  // Dim the range tint under an overlay so the overlay's colours stay true
  if (map.getLayer('ranges-fill')) map.setPaintProperty('ranges-fill', 'fill-opacity', rangeOpacity(anyOverlay() ? 0.3 : 1))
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
  map.fitBounds(featureBounds(range.value), { padding: 20 })
  sheet.value = null
}

function openRange(f) { range.value = f; sheet.value = 'range' }

// Ranges are the focus of the map: each one is filled with a warm tint (no border), strong when zoomed
// out, lighter close up so relief, contours and paths read through it, and faint while a terrain
// overlay is on, so the overlay's colours stay true. It sits under water, contours, roads and overlays.
// Names are map labels in dark pills: MapLibre hides the ones that would overlap (higher ranges win),
// and only a tap on a name opens the range, so taps on the map itself still pan and zoom.
const RANGE_COLOR = '#c4703f'
const rangeOpacity = (dim) => ['interpolate', ['linear'], ['zoom'],
  5, 0.55 * dim, 8, 0.38 * dim, 11, 0.18 * dim, 14, 0.08 * dim]
let rangeFeatures = []

function pillImage() {
  // 40×40 px at pixel ratio 2: a rounded dark pill that stretches around the text
  const s = 40, r = 18
  const c = document.createElement('canvas')
  c.width = c.height = s
  const g = c.getContext('2d')
  g.fillStyle = 'rgba(11, 29, 46, 0.85)'
  g.beginPath(); g.roundRect(0, 0, s, s, r); g.fill()
  return { image: g.getImageData(0, 0, s, s), options: { pixelRatio: 2, stretchX: [[r, s - r]], stretchY: [[r, s - r]], content: [r - 2, r - 2, s - r + 2, s - r + 2] } }
}

async function drawRanges() {
  try {
    const fc = await loadRanges()
    rangeFeatures = fc.features
    const points = { type: 'FeatureCollection', features: fc.features.map((f, i) => ({
      type: 'Feature', id: i, properties: { i, name_el: f.properties.name_el, name_en: f.properties.name_en, summit_m: f.properties.summit_m },
      geometry: { type: 'Point', coordinates: f.properties.label } })) }
    map.addSource('ranges', { type: 'geojson', data: fc })
    map.addSource('range-labels', { type: 'geojson', data: points })
    map.addLayer({ id: 'ranges-fill', type: 'fill', source: 'ranges',
      paint: { 'fill-color': RANGE_COLOR, 'fill-opacity': rangeOpacity(anyOverlay() ? 0.3 : 1) } }, 'water')
    // A thin white hairline (not a border style) so neighbouring ranges read as separate
    map.addLayer({ id: 'ranges-edge', type: 'line', source: 'ranges', minzoom: 6.5,
      paint: { 'line-color': '#ffffff', 'line-width': ['interpolate', ['linear'], ['zoom'], 7, 0.6, 12, 1.2], 'line-opacity': 0.7 } }, 'water')
    const pill = pillImage()
    if (!map.hasImage('rk-pill')) map.addImage('rk-pill', pill.image, pill.options)
    map.addLayer({ id: 'ranges-label', type: 'symbol', source: 'range-labels', minzoom: 5.5,
      layout: {
        'text-field': ['get', lang.value === 'en' ? 'name_en' : 'name_el'],
        'text-font': ['Noto Sans Bold'], 'text-size': 12,
        'icon-image': 'rk-pill', 'icon-text-fit': 'both', 'icon-text-fit-padding': [3, 9, 3, 9],
        'symbol-sort-key': ['-', ['get', 'summit_m']], // higher ranges keep their label first
        'text-padding': 4, 'text-max-width': 16,
      },
      paint: { 'text-color': '#ffffff' } })
    map.on('click', 'ranges-label', (e) => {
      const hit = e.features?.[0]
      if (hit) openRange(rangeFeatures[hit.properties.i])
    })
    map.on('mouseenter', 'ranges-label', () => { map.getCanvas().style.cursor = 'pointer' })
    map.on('mouseleave', 'ranges-label', () => { map.getCanvas().style.cursor = '' })
  } catch (e) {
    error.value = e.message
  }
}
watch(lang, (l) => {
  if (!map) return
  if (map.getLayer('ranges-label')) map.setLayoutProperty('ranges-label', 'text-field', ['get', l === 'en' ? 'name_en' : 'name_el'])
  setMapLang(map, l)
})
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
  map = createMap(mapEl.value, { lang: lang.value, base: base.value })
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right')
  map.on('zoomend', () => { zoom.value = map.getZoom() })
  map.on('style.load', () => {
    map.addSource('blur', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
    map.addLayer({ id: 'blur-fill', type: 'fill', source: 'blur', paint: { 'fill-color': '#ffcc33', 'fill-opacity': 0.08 } })
    map.addLayer({ id: 'blur-line', type: 'line', source: 'blur', paint: { 'line-color': '#ffcc33', 'line-width': 1 } })
    applyOverlays()
    drawRanges()
    load()
  })
  draftCount.value = (await listDrafts()).filter((d) => d.status !== 'submitted').length
})
onBeforeUnmount(() => { if (map) map.remove() })
watch(period, load)

function setBase(b) {
  base.value = b
  rememberBase(b)
  showBase(map, b).catch((e) => { error.value = e.message; setBase('relief') })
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
  for (const m of pins) m.remove()
  pins = []
  const blurred = []
  for (const o of data) {
    const ll = [Number(o.lon), Number(o.lat)]
    if (o.blur_location) blurred.push(circlePolygon(ll, 600))
    const popupEl = new maplibregl.Popup({ offset: 14, maxWidth: '280px' }).setHTML(popup(o))
    pins.push(new maplibregl.Marker({ element: pinElement(o) }).setLngLat(ll).setPopup(popupEl).addTo(map))
  }
  map.getSource('blur')?.setData({ type: 'FeatureCollection', features: blurred })
}

function locateMe() {
  if (!('geolocation' in navigator)) return
  navigator.geolocation.getCurrentPosition((p) => {
    const ll = [p.coords.longitude, p.coords.latitude]
    if (me) me.setLngLat(ll); else me = new maplibregl.Marker({ element: gpsElement() }).setLngLat(ll).addTo(map)
    map.easeTo({ center: ll, zoom: Math.max(map.getZoom(), 12) })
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
      <p v-if="zoom < 9 && (ov.slope || ov.aspect || ov.filter.on)" class="legend-zoom">🔍 {{ t('ovZoomIn') }}</p>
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
