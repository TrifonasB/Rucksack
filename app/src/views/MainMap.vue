<!-- Main screen: the map (O-20). Pins of published observations, background switch, menu, one ➕ (O-21).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  BASES, FIRST_LABEL, START_ZOOM, baseThumbnail, circlePolygon, createMap, featureBounds, gpsElement, initialBase, maplibregl,
  pinElement, rememberBase, setBase as showBase, setMapLang,
} from '../lib/mapbase.js'
import { ASPECTS, addOverlay, removeOverlay } from '../lib/overlays.js'
import { inRange, loadRanges, rangeName } from '../lib/ranges.js'
import { listDrafts, newDraft, saveDraft } from '../lib/drafts.js'
import { isReviewer, profile, session, signInWithGoogle, supabase } from '../lib/supabase.js'
import Icon from '../components/Icon.vue'
import { aspectName } from '../lib/terrain.js'
import { lang, setLang, t } from '../lib/i18n.js'

const router = useRouter()
const mapEl = ref(null)
const period = ref('d7')
const base = ref(initialBase())
const sheet = ref(null) // null | 'menu' | 'layers'
const draftCount = ref(0)
const error = ref(null)
const baseUrl = import.meta.env.BASE_URL

// Who is signed in: Google picture (if any), public nickname, initials as the fallback avatar
const avatarFailed = ref(false)
const avatarUrl = computed(() => {
  const m = session.value?.user?.user_metadata
  return !avatarFailed.value && (m?.avatar_url || m?.picture) || null
})
const displayName = computed(() => profile.value?.nickname || session.value?.user?.user_metadata?.full_name
  || session.value?.user?.email || '')
const initials = computed(() => displayName.value.split(/[\s@._-]+/).filter(Boolean).slice(0, 2)
  .map((w) => w[0].toUpperCase()).join('') || '?')
watch(() => session.value?.user?.id, () => { avatarFailed.value = false })

let map = null
let pins = [] // maplibregl.Marker[]
let me = null

// Terrain filter (O-24), remembered on this phone. It replaced the separate slope, aspect and
// elevation layers (2026-12-02): one filter covers all three.
const ELEV_CHOICES = [1600, 1800, 2000, 2200]
function storedOverlays() {
  try { return JSON.parse(localStorage.getItem('overlays')) || {} } catch { return {} }
}
const DEFAULT_FILTER = { on: false, aspects: ['N', 'NE', 'E'], minSlope: 30, minElev: null }
const stored = storedOverlays()
const ov = ref({ filter: { ...DEFAULT_FILTER, ...(stored.filter || {}) } })
const zoom = ref(START_ZOOM)

// What the map shows (remembered on this phone): range names, the range highlight (fill), field reports.
// With names and reports both on, names show when zoomed out and reports from SWITCH_ZOOM in, so the
// two don't crowd each other; either one alone shows at every zoom.
const SWITCH_ZOOM = 9
function storedShow() {
  try { return JSON.parse(localStorage.getItem('mapShow')) || {} } catch { return {} }
}
const show = ref({ labels: true, highlight: true, reports: true, ...storedShow() })
const both = () => show.value.labels && show.value.reports

function applyShow() {
  if (!map) return
  const vis = (on) => (on ? 'visible' : 'none')
  for (const id of ['ranges-fill', 'ranges-edge']) if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', vis(show.value.highlight))
  if (map.getLayer('ranges-label')) {
    map.setLayoutProperty('ranges-label', 'visibility', vis(show.value.labels))
    map.setLayerZoomRange('ranges-label', 5.5, both() ? SWITCH_ZOOM : 24)
  }
  for (const id of ['blur-fill', 'blur-line']) {
    if (!map.getLayer(id)) continue
    map.setLayoutProperty(id, 'visibility', vis(show.value.reports))
    map.setLayerZoomRange(id, both() ? SWITCH_ZOOM : 0, 24)
  }
  updatePins()
  try { localStorage.setItem('mapShow', JSON.stringify(show.value)) } catch { /* private mode */ }
}
function updatePins() {
  const visible = show.value.reports && (!both() || (map && map.getZoom() >= SWITCH_ZOOM))
  for (const m of pins) m.getElement().style.display = visible ? '' : 'none'
  if (!visible) for (const m of pins) if (m.getPopup()?.isOpen()) m.togglePopup()
}
function toggleShow(k) { show.value[k] = !show.value[k]; applyShow() }

// Background thumbnails, loaded the first time the map settings open
const thumbs = ref({})
watch(() => sheet.value, (s) => {
  if (s !== 'layers') return
  for (const key of Object.keys(BASES)) {
    if (thumbs.value[key]) continue
    Promise.resolve(baseThumbnail(key)).then((u) => { if (u) thumbs.value = { ...thumbs.value, [key]: u } }).catch(() => {})
  }
})

// Compass layout for the aspect rose (null = centre cell)
const ROSE = ['NW', 'N', 'NE', 'W', null, 'E', 'SW', 'S', 'SE']
const SLOPE_MIN_CHOICES = [27, 30, 35, 40]

// The filter sits under the labels
function applyOverlays() {
  removeOverlay(map, 'filter')
  const f = ov.value.filter
  if (f.on) addOverlay(map, 'filter', { a: f.aspects.join(','), s: f.minSlope, e: f.minElev }, FIRST_LABEL)
  // Dim the range tint under the filter so its colour stays true
  if (map.getLayer('ranges-fill')) map.setPaintProperty('ranges-fill', 'fill-opacity', rangeOpacity(anyOverlay() ? 0.3 : 1))
  try { localStorage.setItem('overlays', JSON.stringify(ov.value)) } catch { /* private mode */ }
}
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
const anyOverlay = () => ov.value.filter.on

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
    applyShow()
  } catch (e) {
    error.value = e.message
  }
}
watch(lang, (l) => {
  if (!map) return
  if (map.getLayer('ranges-label')) map.setLayoutProperty('ranges-label', 'text-field', ['get', l === 'en' ? 'name_en' : 'name_el'])
  setMapLang(map, l)
})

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
  // "My location", in the same stack: MapLibre puts later bottom controls above earlier ones
  map.addControl({
    onAdd() {
      const box = document.createElement('div')
      box.className = 'maplibregl-ctrl maplibregl-ctrl-group'
      const b = document.createElement('button')
      b.type = 'button'
      b.className = 'locate-btn'
      b.title = t('myLocation')
      b.setAttribute('aria-label', t('myLocation'))
      b.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">'
        + '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2" fill="currentColor" stroke="none"/>'
        + '<path d="M12 1v4M12 19v4M1 12h4M19 12h4"/></svg>'
      b.addEventListener('click', locateMe)
      box.appendChild(b)
      return box
    },
    onRemove() {},
  }, 'bottom-right')
  map.on('zoomend', () => { zoom.value = map.getZoom(); updatePins() })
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
  updatePins()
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
        <button :class="['chip', 'chip-map', 'menu-btn', { 'has-avatar': avatarUrl }]" @click="sheet = sheet === 'menu' ? null : 'menu'"
          :aria-label="t('menu')">
          <img v-if="avatarUrl" :src="avatarUrl" alt="" referrerpolicy="no-referrer" @error="avatarFailed = true">
          <Icon v-else name="menu" />
          <span v-if="draftCount" class="count">{{ draftCount }}</span>
        </button>
      </div>
      <div class="chips">
        <button class="chip chip-map" @click="sheet = sheet === 'layers' ? null : 'layers'" :aria-label="t('mapLayers')">
          <Icon name="layers" /></button>
      </div>
    </div>

    <div class="rating-banner">⏳ {{ t('noDangerYet') }}</div>
    <div v-if="error" class="status err map-msg">{{ error }}</div>

    <button class="fab" @click="newReport">＋ <span>{{ t('newReport') }}</span></button>

    <div v-if="sheet" class="sheet-backdrop" @click="sheet = null"></div>
    <div v-if="sheet === 'layers'" class="sheet layers-sheet">
      <!-- Background: one row of thumbnails with a short name; the full name is the tooltip -->
      <div class="base-row" role="radiogroup" :aria-label="t('mapLayers')">
        <button v-for="(b, key) in BASES" :key="key" :class="['base-btn', { on: base === key }]" role="radio"
          :aria-checked="base === key" :aria-label="b.label[lang === 'en' ? 1 : 0]" :title="b.label[lang === 'en' ? 1 : 0]"
          @click="setBase(key)">
          <span class="base-thumb"><img v-if="thumbs[key]" :src="thumbs[key]" alt="" loading="lazy"></span>
          <span class="base-name">{{ b.short[lang === 'en' ? 1 : 0] }}</span>
        </button>
      </div>

      <!-- What the map shows -->
      <div v-for="row in [['labels', '🏷️', 'showLabels'], ['highlight', '🟧', 'showHighlight'], ['reports', '📍', 'showReports']]"
        :key="row[0]" class="show-row">
        <span>{{ row[1] }} {{ t(row[2]) }}</span>
        <button :class="['switch', { on: show[row[0]] }]" role="switch" :aria-checked="show[row[0]]" :aria-label="t(row[2])"
          @click="toggleShow(row[0])"><span></span></button>
      </div>
      <div v-if="show.reports" class="period-row" role="radiogroup" :aria-label="t('reportsFrom')">
        <span class="period-label">{{ t('reportsFrom') }}</span>
        <div class="seg-mini">
          <button v-for="p in ['d7', 'd30', 'season']" :key="p" :class="{ on: period === p }" role="radio"
            :aria-checked="period === p" @click="period = p">{{ t(p) }}</button>
        </div>
      </div>
      <p v-if="show.labels && show.reports" class="hint">{{ t('showBoth') }}</p>

      <div class="filter-head">
        <h2>🎯 {{ t('terrainFilter') }}</h2>
        <button :class="['switch', { on: ov.filter.on }]" role="switch" :aria-checked="ov.filter.on"
          :aria-label="t('terrainFilter')" @click="setFilter('on', !ov.filter.on)"><span></span></button>
      </div>
      <p v-if="!ov.filter.on" class="hint">{{ t('filterWhat') }}</p>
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
      <p v-if="zoom < 9" class="legend-zoom">🔍 {{ t('ovZoomIn') }}</p>
      <div class="legend-row">
        <span class="legend-item"><i style="background: rgb(230,20,60)"></i>🎯 {{ filterSummary() }}</span>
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
    <!-- App menu: a panel from the left with the profile on top, the main pages, small settings at the foot -->
    <nav v-if="sheet === 'menu'" class="drawer" :aria-label="t('menu')">
      <div class="drawer-head">
        <span class="drawer-brand">Rucksack</span>
        <button class="icon-btn" :aria-label="t('close')" @click="sheet = null"><Icon name="close" /></button>
      </div>

      <router-link v-if="session" to="/account" class="profile-card">
        <span class="avatar">
          <img v-if="avatarUrl" :src="avatarUrl" alt="" referrerpolicy="no-referrer" @error="avatarFailed = true">
          <template v-else>{{ initials }}</template>
        </span>
        <span class="profile-text">
          <strong>{{ displayName }}</strong>
          <small>{{ session.user.email }}</small>
        </span>
        <Icon name="chevron" size="18" class="muted" />
      </router-link>
      <div v-else class="signin-card">
        <p>{{ t('signInShare') }}</p>
        <button class="google-btn" @click="signInWithGoogle">
          <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true">
            <path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9.1 3.6l6.8-6.8C35.8 2.4 30.3 0 24 0 14.6 0 6.6 5.4 2.7 13.3l7.9 6.1C12.5 13.6 17.8 9.5 24 9.5z"/>
            <path fill="#4285F4" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.6c-.5 2.9-2.2 5.4-4.7 7l7.6 5.9c4.4-4.1 7-10.1 7-17.4z"/>
            <path fill="#FBBC05" d="M10.6 28.6c-.5-1.4-.8-3-.8-4.6s.3-3.2.8-4.6l-7.9-6.1C1 16.6 0 20.2 0 24s1 7.4 2.7 10.7l7.9-6.1z"/>
            <path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.6-5.9c-2.1 1.4-4.9 2.3-8.3 2.3-6.2 0-11.5-4.1-13.4-9.8l-7.9 6.1C6.6 42.6 14.6 48 24 48z"/>
          </svg>
          {{ t('continueWithGoogle') }}
        </button>
        <p class="fine">{{ t('signInNotice') }}
          <a :href="`${baseUrl}privacy.html`" target="_blank" rel="noopener">{{ t('privacyPolicy') }}</a> ·
          <a :href="`${baseUrl}terms.html`" target="_blank" rel="noopener">{{ t('termsOfUse') }}</a></p>
      </div>

      <div class="drawer-list">
        <router-link to="/drafts" class="drawer-item">
          <Icon name="drafts" /><span>{{ t('drafts') }}</span>
          <span v-if="draftCount" class="pill">{{ draftCount }}</span>
        </router-link>
        <router-link v-if="isReviewer" to="/review" class="drawer-item">
          <Icon name="review" /><span>{{ t('review') }}</span>
        </router-link>
      </div>

      <div class="drawer-foot">
        <div class="foot-row">
          <Icon name="globe" size="16" />
          <div class="seg-mini" role="radiogroup" :aria-label="t('language')">
            <button :class="{ on: lang === 'el' }" role="radio" :aria-checked="lang === 'el'" @click="setLang('el')">EL</button>
            <button :class="{ on: lang === 'en' }" role="radio" :aria-checked="lang === 'en'" @click="setLang('en')">EN</button>
          </div>
        </div>
        <router-link to="/credits" class="foot-link"><Icon name="info" size="16" />{{ t('credits') }}</router-link>
        <p class="fine">{{ t('unverified') }}</p>
      </div>
    </nav>
  </div>
</template>
