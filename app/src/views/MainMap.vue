<!-- Main screen: the map (O-20). Pins of published observations, background switch, menu, one ➕ (O-21).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  BASES, FIRST_LABEL, START_ZOOM, baseThumbnail, circlePolygon, createMap, elevationAt, featureBounds, gpsElement, hasInstability, initialBase, maplibregl,
  orbiting, pinElement, rememberBase, setBase as showBase, loadSnow, setMap3d, setRangeGlow, setMapLang, startOrbit, stopOrbit, stored3d,
} from '../lib/mapbase.js'
import { ASPECTS, AVY_COLORS, AVY_MIN_Z, DEM_MAX_Z, FLAT_MAX, FLAT_RGB, PAINT_MAX_Z, SLOPE_CLASSES, addOverlay, removeOverlay, setDangerRanges } from '../lib/overlays.js'
import { POI_KINDS, POI_LAYERS, featureKind, poiImageUrl } from '../lib/pois.js'
import { SKI_DRAWN, SKI_TAP, skiLegend, skiText } from '../lib/ski.js'
import MapLegend from '../components/MapLegend.vue'
import AspectDial from '../components/AspectDial.vue'
import RangeSlider from '../components/RangeSlider.vue'
import { inRange, loadRanges, rangeName } from '../lib/ranges.js'
import { rememberSaved, saveRange, savedRanges } from '../lib/offline.js'
import { ASPECTS4, DANGER_COLORS, forecastBands, loadForecasts, lowBand, mapLevel } from '../lib/danger.js'
import { listDrafts, newDraft, saveDraft } from '../lib/drafts.js'
import { downloadFile, exportObservation } from '../lib/report.js'
import { isReviewer, session, supabase } from '../lib/supabase.js'
import { avatarError, avatarUrl, displayName, initials } from '../lib/user.js'
import Icon from '../components/Icon.vue'
import ProblemIcon from '../components/ProblemIcon.vue'
import GoogleSignIn from '../components/GoogleSignIn.vue'
import ObservationDetail from '../components/ObservationDetail.vue'
import { aspectName } from '../lib/terrain.js'
import { lang, setLang, t } from '../lib/i18n.js'

const router = useRouter()
const route = useRoute()
const mapEl = ref(null)
const period = ref('d7')
const periodPicked = ref(false) // the observer chose the period: never widen it on their behalf
const widened = ref(false)
function pickPeriod(p) { periodPicked.value = true; widened.value = false; period.value = p }
const base = ref(initialBase())
const sheet = ref(null) // null | 'menu' | 'layers'
const draftCount = ref(0)
const error = ref(null)
let map = null
let pins = [] // maplibregl.Marker[]
let me = null
const is3d = ref(stored3d())
let threeDBtn = null
function label3d() {
  if (!threeDBtn) return
  const next = is3d.value ? t('map2d') : t('map3d')
  threeDBtn.textContent = is3d.value ? '2D' : '3D'
  threeDBtn.title = next
  threeDBtn.setAttribute('aria-label', next)
}
let orbitBtn = null
function labelOrbit() {
  if (!orbitBtn) return
  const on = !!map && orbiting(map)
  orbitBtn.classList.toggle('on', on)
  orbitBtn.title = on ? t('orbitStop') : t('orbitStart')
  orbitBtn.setAttribute('aria-label', orbitBtn.title)
}
function orbit() { startOrbit(map, labelOrbit); labelOrbit() }
watch(lang, () => { label3d(); labelOrbit() })

// Terrain filter (O-24), remembered on this phone. It replaced the separate slope, aspect and
// elevation layers (2026-12-02): one filter covers all three.
// slope: 'all' | 'flat' (gentle ground, < FLAT_MAX) | a minimum angle; elevation: a min-max band in
// metres (null at either end = no limit)
const ELEV_MIN = 0, ELEV_MAX = 3000, ELEV_STEP = 100
const SLOPE_OPTIONS = ['all', 'flat', 27, 30, 35, 40]
function storedOverlays() {
  try { return JSON.parse(localStorage.getItem('overlays')) || {} } catch { return {} }
}
const DEFAULT_FILTER = { on: false, aspects: ['N', 'NE', 'E'], slope: 30, minElev: null, maxElev: null }
const stored = storedOverlays()
const storedFilter = { ...(stored.filter || {}) }
if (storedFilter.slope == null && storedFilter.minSlope != null) storedFilter.slope = storedFilter.minSlope // older phones
delete storedFilter.minSlope
const ov = ref({ filter: { ...DEFAULT_FILTER, ...storedFilter }, slopes: stored.slopes === true, avalanche: stored.avalanche === true })
const elevLow = computed({
  get: () => ov.value.filter.minElev ?? ELEV_MIN,
  set: (v) => setFilter('minElev', v <= ELEV_MIN ? null : v),
})
const elevHigh = computed({
  get: () => ov.value.filter.maxElev ?? ELEV_MAX,
  set: (v) => setFilter('maxElev', v >= ELEV_MAX ? null : v),
})
const fmtM = (v) => `${v.toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR')} m`
const elevText = computed(() => {
  const { minElev: lo, maxElev: hi } = ov.value.filter
  if (lo == null && hi == null) return t('any')
  if (hi == null) return `> ${fmtM(lo)}`
  if (lo == null) return `< ${fmtM(hi)}`
  return `${fmtM(lo)} – ${fmtM(hi)}`
})
const zoom = ref(START_ZOOM)

// What the map shows (remembered on this phone): range names, the range highlight (fill), field reports.
// With names and reports both on, names show when zoomed out and reports from SWITCH_ZOOM in, so the
// two don't crowd each other; either one alone shows at every zoom.
const SWITCH_ZOOM = 9
function storedShow() {
  try { return JSON.parse(localStorage.getItem('mapShow')) || {} } catch { return {} }
}
const show = ref({ labels: true, highlight: true, reports: true, forecast: true, ...storedShow() })
const both = () => show.value.labels && show.value.reports

function applyShow() {
  if (!map) return
  const vis = (on) => (on ? 'visible' : 'none')
  for (const id of ['ranges-fill', 'ranges-edge']) if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', vis(show.value.highlight))
  if (rangeFeatures.length) applyGlow(null)
  if (map.getLayer('forecast-fill')) map.setLayoutProperty('forecast-fill', 'visibility', vis(show.value.forecast))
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

// The filter sits under the labels
function filterParams(f) {
  const slope = f.slope === 'flat' ? { s: 0, S: FLAT_MAX, m: 'flat' } : f.slope === 'all' ? { s: 0 } : { s: f.slope }
  return { a: f.aspects.join(','), ...slope, e: f.minElev, x: f.maxElev }
}
function applyOverlays() {
  removeOverlay(map, 'filter')
  removeOverlay(map, 'slopes')
  removeOverlay(map, 'avalanche')
  const f = ov.value.filter
  // Avalanche terrain, then slope classes, then the filter, all under the labels
  if (ov.value.avalanche) addOverlay(map, 'avalanche', {}, FIRST_LABEL)
  if (ov.value.slopes) addOverlay(map, 'slopes', {}, FIRST_LABEL)
  if (f.on) addOverlay(map, 'filter', filterParams(f), FIRST_LABEL)
  // Dim the range tint under the filter so its colour stays true
  applyRangeOpacity()
  try { localStorage.setItem('overlays', JSON.stringify(ov.value)) } catch { /* private mode */ }
}
// Repaint the filter at most once per frame while a slider is dragged
let repaint = null
function setFilter(key, v) {
  ov.value.filter[key] = v
  cancelAnimationFrame(repaint)
  repaint = requestAnimationFrame(applyOverlays)
}
const slopeText = (s) => (s === 'all' ? t('slopeAll') : s === 'flat' ? t('slopeFlat') : `≥ ${s}°`)
// Legend: the selected aspects as coloured dots, then slope and elevation in words
const legendAspects = computed(() => {
  const f = ov.value.filter
  if (f.slope === 'flat') return []
  return ASPECTS.filter((a) => !f.aspects.length || f.aspects.includes(a.name))
})
function filterSummary() {
  const f = ov.value.filter
  const asp = f.slope === 'flat' ? '' : (f.aspects.length && f.aspects.length < 8 ? '' : `${t('allAspects')} · `)
  return `${asp}${slopeText(f.slope)}${f.minElev != null || f.maxElev != null ? ` · ${elevText.value}` : ''}`
}
const rgbCss = (c) => `rgb(${c[0]},${c[1]},${c[2]})`
const anyOverlay = () => ov.value.filter.on || ov.value.slopes || ov.value.avalanche
function toggleSlopes() { ov.value.slopes = !ov.value.slopes; applyOverlays() }
function toggleAvalanche() { ov.value.avalanche = !ov.value.avalanche; applyOverlays() }
const AVY_KEY = [['release', 'avyRelease'], ['possible', 'avyPossible'], ['runout', 'avyRunout']]
const slopeClassText = (k) => (k.to > 90 ? `> ${k.from}°` : `${k.from}–${k.to}°`)
// The filter is drawn from zoom 9: the chip's tap zooms in to it
const zoomToFilter = () => map?.easeTo({ zoom: 9 })

// Ranges (O-27, O-28) and the range panel (O-25): no rating yet, recent observations in the range
const observations = ref([])
const range = ref(null) // selected range feature
const rangeObs = () => (range.value ? observations.value.filter((o) => inRange(range.value, Number(o.lat), Number(o.lon))) : [])

// Focusing a range (author, 2026-12-30): straight to the 3D view around its highest peak, the camera
// turning slowly until the observer touches the map, with the range panel as a drawer at the bottom,
// pulled down to its first lines. 3D is turned on for the visit only (not remembered): a 2D choice
// stays the default. Older outline files have no summit: the whole range.
const PEAK_ZOOM = 13
// The pulled-down drawer's height, kept clear at the bottom of the view: its head, plus the forecast's
// one-line summary when there is one (style.css .peek, .peek.peek-fc)
const PEEK_PX = 84, PEEK_FC_PX = 140
const rangeOpen = ref(false) // the drawer pulled up
function focusRange() {
  if (!is3d.value) { is3d.value = true; setMap3d(map, true, { remember: false, tilt: 0 }); label3d() }
  rangeOpen.value = false
  const peak = range.value.properties.summit
  const padding = { top: 40, bottom: nowForecast(range.value) ? PEEK_FC_PX : PEEK_PX, left: 20, right: 20 }
  if (peak) map.flyTo({ center: peak, zoom: PEAK_ZOOM, pitch: 55, padding, duration: 2200 })
  else map.fitBounds(featureBounds(range.value), { padding, pitch: 55 })
  map.once('moveend', (e) => { if (!e.originalEvent) orbit() })
}

function openRange(f) {
  range.value = f; sheet.value = 'range'; saveNote.value = ''; fcDay.value = 0
  focusRange()
}
// The drawer: a tap on its head toggles it, a swipe up or down pulls it
let swipeY = null
function drawerTouchStart(e) { swipeY = e.touches[0].clientY }
function drawerTouchEnd(e) {
  if (swipeY == null) return
  const dy = e.changedTouches[0].clientY - swipeY
  swipeY = null
  if (dy < -30) rangeOpen.value = true
  else if (dy > 30) rangeOpen.value = false
}
function closeRange() { sheet.value = null }
// Leaving the range (closed, or another panel opened): the view's bottom margin goes back to none
watch(() => sheet.value, (s) => {
  if (s === 'range' || s === 'obs') return
  rangeOpen.value = false
  if (map && map.getPadding().bottom) map.easeTo({ padding: { top: 0, bottom: 0, left: 0, right: 0 }, duration: 300 })
})

// The phone's back gesture (author, 2026-12-30): the range sheet keeps its state in the address
// (?range=id, &open=1 when pulled up, &obs=id for a report opened from it), one history entry per
// step, so back folds an open sheet down, then closes it, and coming back from the expected snowpack
// finds the sheet as it was. The sheet's own controls go back through those entries too.
const sheetLevel = computed(() => (sheet.value === 'range' && range.value ? (rangeOpen.value ? 2 : 1)
  : sheet.value === 'obs' && obsFromRange.value && range.value ? 3 : 0))
const sheetQuery = () => {
  const n = sheetLevel.value
  return n ? { range: range.value.properties.id, ...(n >= 2 ? { open: '1' } : {}), ...(n === 3 ? { obs: String(obsOpen.value?.id) } : {}) } : {}
}
let historyDepth = 0 // our entries above the plain map
let fromHistory = false
watch([sheetLevel, () => range.value?.properties.id], ([n, id], [o, oid]) => {
  if (fromHistory) return
  if (n > o) { router.push({ query: sheetQuery() }); historyDepth += n - o }
  else if (n < o) {
    const steps = Math.min(historyDepth, o - n)
    if (steps) { historyDepth -= steps; router.go(-steps) } else router.replace({ query: sheetQuery() })
  } else if (n && id !== oid) router.replace({ query: sheetQuery() })
})
function applySheetQuery(q) {
  const want = q.range ? (q.obs ? 3 : q.open ? 2 : 1) : 0
  if (want === sheetLevel.value && (!want || q.range === range.value?.properties.id)) return
  const f = want ? rangeFeatures.find((x) => x.properties.id === q.range) : null
  if (want && !f) return // ranges not loaded yet: drawRanges calls this again
  fromHistory = true
  if (!want) { if (sheet.value === 'range' || sheet.value === 'obs') sheet.value = null }
  else {
    if (sheet.value === 'obs' && want < 3) closeObs()
    if (range.value !== f || (sheet.value !== 'range' && sheet.value !== 'obs')) openRange(f)
    if (want < 3) rangeOpen.value = want === 2 // a report is not reopened from the address: its range is
  }
  historyDepth = Math.min(want, 2)
  nextTick(() => { fromHistory = false })
}
watch(() => route.query, (q) => applySheetQuery(q))

// The range under the view's centre, offered as a chip while no panel is open: zoomed in, the labels
// give way to the reports, so the range stays one tap away (author, 2026-12-30)
const hereRange = ref(null)
function updateHere() {
  if (!map || !rangeFeatures.length || map.getZoom() < 8) { hereRange.value = null; return }
  const c = map.getCenter()
  hereRange.value = rangeFeatures.find((f) => inRange(f, c.lat, c.lng)) || null
}

// "Save this range" for use with no signal (lib/offline.js): one range's elevation and map tiles,
// kept by the service worker. The button shows the progress, then when it was last saved.
const saved = ref(savedRanges())
const saving = ref(null) // { id, done, total } while saving
const saveNote = ref('')
const savedInfo = computed(() => range.value && saved.value[range.value.properties.id])
const fmtMB = (b) => `${(b / 1048576).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR', { maximumFractionDigits: 1 })} MB`
const fmtDay = (ms) => new Date(ms).toLocaleDateString(lang.value === 'en' ? 'en-GB' : 'el-GR', { day: 'numeric', month: 'short' })
async function saveThisRange() {
  const f = range.value
  const id = f.properties.id
  if (!navigator.onLine) { saveNote.value = t('saveOffline'); return }
  saveNote.value = ''
  saving.value = { id, done: 0, total: 0 }
  try {
    // The street tiles' current address (OpenFreeMap changes it with each data update)
    const vector = map.getSource('omt')?.tiles?.[0] || null
    const r = await saveRange(f, vector, (done, total) => { saving.value = { id, done, total } })
    if (r.failed) saveNote.value = `${t('saveFailed')} (${r.failed}/${r.tiles})`
    else {
      rememberSaved(id, { at: Date.now(), bytes: r.bytes })
      saved.value = savedRanges()
    }
  } finally { saving.value = null }
}

// A report in full, in a sheet over the map (not a separate page). From a range's list, the sheet's
// back arrow returns to that range.
const obsOpen = ref(null)
const obsFromRange = ref(false)
function openObs(o) {
  obsFromRange.value = sheet.value === 'range'
  obsOpen.value = o
  sheet.value = 'obs'
  for (const m of pins) if (m.getPopup()?.isOpen()) m.togglePopup()
}
function closeObs() { sheet.value = obsFromRange.value ? 'range' : null; obsOpen.value = null }
// "More" in a pin's popup (plain HTML) carries the report id
function onPopupClick(e) {
  const a = e.target.closest?.('[data-obs]')
  if (!a) return
  e.preventDefault()
  const o = observations.value.find((x) => x.id === a.dataset.obs)
  if (o) openObs(o)
}

// Ranges are the focus of the map: each one is filled with a warm tint (no border), strong when zoomed
// out, lighter close up so relief, contours and paths read through it, and faint while a terrain
// overlay is on, so the overlay's colours stay true. It sits under water, contours, roads and overlays.
// Names are map labels in dark pills: MapLibre hides the ones that would overlap (higher ranges win),
// and only a tap on a name opens the range, so taps on the map itself still pan and zoom.
const RANGE_COLOR = '#c4703f'
// On our dark Relief map (author, 2026-12-30: "no border, the terrain glow") a range is a warm glow that
// rises with the ground and fades out at its edge, painted with the snow over it (overlays.js), so no
// fill or line is drawn there. On Topo and Satellite the tint is bold when zoomed out (the ranges are
// what you look for there) and fades as you zoom in.
const RANGE_STOPS = [5, 0.55, 8, 0.38, 11, 0.18, 14, 0.08]
function rangeOpacity(dim) {
  return ['interpolate', ['linear'], ['zoom'], ...RANGE_STOPS.map((v, i) => (i % 2 ? v * dim : v))]
}
let glowShown = null // the glow's state last painted (repainting costs every tile)
function applyGlow(features) {
  const on = base.value === 'relief' && show.value.highlight
  if (!features && on === glowShown) return
  glowShown = on
  setRangeGlow(map, features, on)
}
function applyRangeOpacity() {
  if (map?.getLayer('ranges-fill')) map.setPaintProperty('ranges-fill', 'fill-opacity', rangeOpacity(anyOverlay() ? 0.3 : 1))
}
let rangeFeatures = []
let mapClickBound = false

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
    nextTick(() => applySheetQuery(route.query)) // back from the expected snowpack: the sheet as it was
    const points = { type: 'FeatureCollection', features: fc.features.map((f, i) => ({
      type: 'Feature', id: i, properties: { i, name_el: f.properties.name_el, name_en: f.properties.name_en, summit_m: f.properties.summit_m },
      geometry: { type: 'Point', coordinates: f.properties.label } })) }
    map.addSource('ranges', { type: 'geojson', data: fc })
    map.addSource('range-labels', { type: 'geojson', data: points })
    if (base.value === 'relief') {
      applyGlow(fc.features)
    } else {
      map.addLayer({ id: 'ranges-fill', type: 'fill', source: 'ranges',
        paint: { 'fill-color': RANGE_COLOR, 'fill-opacity': rangeOpacity(anyOverlay() ? 0.3 : 1) } }, 'water')
      // A thin white hairline (not a border style), so neighbouring ranges read as separate
      map.addLayer({ id: 'ranges-edge', type: 'line', source: 'ranges', minzoom: 6.5,
        paint: { 'line-color': '#ffffff', 'line-width': ['interpolate', ['linear'], ['zoom'], 7, 0.6, 12, 1.2], 'line-opacity': 0.7 } }, 'water')
    }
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
    // The taps, once: drawRanges runs again when the style is rebuilt (see the style.load handler)
    if (!mapClickBound) {
      map.on('click', 'ranges-label', (e) => {
        const hit = e.features?.[0]
        if (hit) openRange(rangeFeatures[hit.properties.i])
      })
      // A tap on the map: pulls an open range drawer down; zoomed out, a tap inside a range focuses it
      // (its label may have given way to another one)
      map.on('click', (e) => {
        if (map.getLayer('ranges-label') && map.queryRenderedFeatures(e.point, { layers: ['ranges-label'] }).length) return
        if (sheet.value === 'range' && rangeOpen.value) { rangeOpen.value = false; return }
        if (map.getZoom() >= 11) return
        const f = rangeFeatures.find((r) => inRange(r, e.lngLat.lat, e.lngLat.lng))
        if (f) openRange(f)
      })
      map.on('mouseenter', 'ranges-label', () => { map.getCanvas().style.cursor = 'pointer' })
      map.on('mouseleave', 'ranges-label', () => { map.getCanvas().style.cursor = '' })
    }
    mapClickBound = true
    updateHere()
    drawForecast()
    applyShow()
  } catch (e) {
    error.value = e.message
  }
}
// The danger forecast under test (lib/danger.js): signed-in testers only (O-19, testing phase). Painted
// ground by ground from the elevation tiles (overlays.js `danger`): each band's level (two or three a range,
// one per model point), on the problems' aspects only, not hatched, only on the snow;
// translucent, over the snow and the glow, under water, contours, roads and labels.
const forecasts = ref(new Map())
// The map shows the first day (now); the range sheet lets the day be chosen
const forecastDays = (f) => (f ? forecasts.value.get(f.properties.id) || [] : [])
const fcDay = ref(0)
const forecastOf = (f) => { const d = forecastDays(f); return d.length ? d[Math.min(fcDay.value, d.length - 1)] : null }
const nowForecast = (f) => forecastDays(f)[0] || null
const fmtFcDay = (iso) => new Date(iso).toLocaleDateString(lang.value === 'en' ? 'en-GB' : 'el-GR',
  { weekday: 'short', day: 'numeric', timeZone: 'Europe/Athens' })
async function refreshForecasts() {
  try { forecasts.value = session.value ? await loadForecasts() : new Map() } catch (e) { console.warn('forecasts', e.message); forecasts.value = new Map() }
  drawForecast()
}
let dangerVersion = 0
function drawForecast() {
  if (!map || !rangeFeatures.length || !map.getSource('ranges')) return
  setDangerRanges(rangeFeatures.map((f) => {
    const fc = nowForecast(f)
    return fc && mapLevel(fc) ? { geometry: f.geometry, bands: forecastBands(fc.bands) } : null
  }).filter(Boolean))
  const tiles = [`rk-terrain://danger/{z}/{x}/{y}?v=${++dangerVersion}`]
  if (map.getSource('forecast')) { map.getSource('forecast').setTiles(tiles); return }
  map.addSource('forecast', { type: 'raster', tiles, tileSize: 512, maxzoom: PAINT_MAX_Z }) // finer than the elevation tiles: smooth edges up close
  map.addLayer({ id: 'forecast-fill', type: 'raster', source: 'forecast',
    layout: { visibility: show.value.forecast ? 'visible' : 'none' },
    paint: { 'raster-resampling': 'linear', 'raster-fade-duration': 0 } }, 'water')
}
watch(session, refreshForecasts, { immediate: true })
// The forecast's time, as on bulletins
const fmtWhen = (iso) => new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
  { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
// One row per band, highest first, named by its model point's height (author, 2026-12-30: no "above /
// below 1800", just the computed elevation)
const bandRows = (fc) => forecastBands(fc.bands).map(({ k, b, height }) => ({ k, b, label: height ? `${height} m` : '?' }))
// The range sheet (redesign 2026-12-30): the worst band first, each problem once with its heights and
// aspects, and one line on the forecast's status
const worstBand = (fc) => bandRows(fc).reduce((a, r) => (!a || (r.b.danger ?? 0) > (a.b.danger ?? 0) ? r : a), null)
// Rules gr-v1.2: a band may have no level ("no rating": too little snow); level 1 and no rating get the
// field-test note
const lvlText = (b) => b.danger ?? '–'
const lvlName = (b) => t(b.danger ? `dl_${b.danger}` : 'dl_none')
const lvlColor = (b) => DANGER_COLORS[b.danger] || 'var(--line)'
const fieldNote = (fc) => bandRows(fc).some((r) => lowBand(r.b))
function problemRows(fc) {
  const rows = bandRows(fc)
  const by = new Map()
  for (const r of rows) {
    for (const p of r.b.problems || []) {
      const q = by.get(p.type) || { type: p.type, heights: [], aspects: new Set() }
      q.heights.push(r.label)
      ;(p.aspects || []).forEach((a) => q.aspects.add(a))
      by.set(p.type, q)
    }
  }
  return [...by.values()].map((q) => ({ ...q, aspects: ASPECTS4.filter((a) => q.aspects.has(a)),
    where: q.heights.length === rows.length && rows.length > 1 ? t('fcAllHeights') : q.heights.join(', ') }))
}
// The wind-loaded slopes (rules gr-v1.1: shown, not a problem and not in the level): heights and aspects
function loadedRow(fc) {
  const rows = bandRows(fc).filter((r) => r.b.loaded?.length)
  if (!rows.length) return null
  const aspects = ASPECTS4.filter((a) => rows.some((r) => r.b.loaded.includes(a)))
  return { aspects, where: rows.length === bandRows(fc).length && rows.length > 1 ? t('fcAllHeights') : rows.map((r) => r.label).join(', ') }
}
const fewerSetups = (fc) => bandRows(fc).reduce((m, r) => Math.min(m, r.b.setups_run ?? 3), 3)
const setupsTotal = (fc) => bandRows(fc).reduce((m, r) => Math.max(m, r.b.setups_total ?? 3), 0) || 3
const fmtUntil = (iso) => new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
  { weekday: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Athens' })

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
  // The compass shows only in 3D (CSS): it shows the turn and tilt, and a tap sets north up and flat again
  map.addControl(new maplibregl.NavigationControl({ showCompass: true, visualizePitch: true }), 'bottom-right')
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
  // 2D / 3D, on top of the stack. The button names what a tap switches to.
  map.addControl({
    onAdd() {
      const box = document.createElement('div')
      box.className = 'maplibregl-ctrl maplibregl-ctrl-group'
      threeDBtn = document.createElement('button')
      threeDBtn.type = 'button'
      threeDBtn.className = 'btn-3d'
      threeDBtn.addEventListener('click', () => { is3d.value = !is3d.value; setMap3d(map, is3d.value); label3d() })
      label3d()
      box.appendChild(threeDBtn)
      // Turn slowly around the view (3D only, CSS); a touch on the map or the compass stops it
      orbitBtn = document.createElement('button')
      orbitBtn.type = 'button'
      orbitBtn.className = 'btn-orbit'
      orbitBtn.dataset.orbit = ''
      orbitBtn.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        + '<path d="M20 11a8 8 0 0 0-14.3-4.9L4 8"/><path d="M4 3v5h5"/><path d="M4 13a8 8 0 0 0 14.3 4.9L20 16"/><path d="M20 21v-5h-5"/></svg>'
      orbitBtn.addEventListener('click', () => { if (orbiting(map)) stopOrbit(map); else orbit() })
      labelOrbit()
      box.appendChild(orbitBtn)
      return box
    },
    onRemove() {},
  }, 'bottom-right')
  bindPoiTaps()
  map.on('idle', updatePoiKinds)
  map.on('zoomend', () => { zoom.value = map.getZoom(); updatePins() })
  map.on('moveend', updateHere)
  map.on('style.load', () => {
    // This runs again when the phone drops the map's graphics in the background (WebGL context lost) and
    // MapLibre rebuilds the style on return, from a snapshot that already holds this page's layers. Adding
    // them a second time threw and stopped the rest (ranges, snow, danger, 3D): a half-drawn map on
    // return (author, 2027-01-01). So ours are taken out first and set up afresh.
    for (const id of ['blur-line', 'blur-fill', 'ranges-label', 'ranges-edge', 'ranges-fill', 'forecast-fill']) if (map.getLayer(id)) map.removeLayer(id)
    for (const id of ['blur', 'ranges', 'range-labels', 'forecast']) if (map.getSource(id)) map.removeSource(id)
    map.addSource('blur', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
    map.addLayer({ id: 'blur-fill', type: 'fill', source: 'blur', paint: { 'fill-color': '#ffcc33', 'fill-opacity': 0.08 } })
    map.addLayer({ id: 'blur-line', type: 'line', source: 'blur', paint: { 'line-color': '#ffcc33', 'line-width': 1 } })
    applyOverlays()
    drawRanges()
    // The snow on the Relief map, for everyone (migration 0015: public); none loaded, the map stays bare
    // (the danger is drawn only on the snow, so it is repainted once the snow is known)
    loadSnow(map, supabase).then((row) => { snowRow.value = row; snowOn.value = !!row; if (row) { drawForecast(); if (ov.value.avalanche) applyOverlays() } }).catch((e) => console.warn('snow', e.message))
    load()
    if (is3d.value) setMap3d(map, true, { tilt: 0 }) // all of Greece in view: flat until zoomed in
  })
  draftCount.value = (await listDrafts()).filter((d) => d.status !== 'submitted').length
})
onMounted(() => document.addEventListener('click', onPopupClick))
onBeforeUnmount(() => { document.removeEventListener('click', onPopupClick); if (map) { stopOrbit(map); map.remove() } })
watch(period, load)

function setBase(b) {
  base.value = b
  rememberBase(b)
  applyRangeOpacity()
  showBase(map, b).catch((e) => { error.value = e.message; setBase('relief') })
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])
}
function when(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}

// The legend (components/MapLegend.vue): a section for each thing the map draws now
const snowOn = ref(false)
// The range sheet's snowline note (author, 2026-12-31: "the snowline elevation and when it was updated"):
// the range's line from the snowline row (the satellite's, corrected by the model), and when it was written
const snowRow = ref(null)
function snowNote(f) {
  const r = snowRow.value?.ranges?.[f?.properties?.id]
  if (!r) return null
  const when = new Date(snowRow.value.issued_at).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Athens' })
  const src = r.model != null && r.sat != null ? t('snowSrcBoth') : r.model != null ? t('snowSrcModel') : r.sat != null ? t('snowSrcSat') : null
  const line = r.m == null ? t('snowNone') : `${t('snowLineNote')} ≈ ${fmtM(Math.round(r.m / 50) * 50)}`
  return `${line}${src ? ` (${src})` : ''} · ${t('snowUpdated')} ${when}`
}
const poiKinds = ref([]) // the kinds of point of interest in view
const skiItems = ref([]) // the piste classes and lifts in view (lib/ski.js)
function updatePoiKinds() {
  if (!map || map.getZoom() < 11) {
    if (poiKinds.value.length) poiKinds.value = []
    if (skiItems.value.length) skiItems.value = []
    return
  }
  const seen = new Set(map.queryRenderedFeatures({ layers: POI_LAYERS.filter((id) => map.getLayer(id)) }).map(featureKind).filter(Boolean))
  const kinds = Object.keys(POI_KINDS).filter((k) => seen.has(k))
  if (kinds.join() !== poiKinds.value.join()) poiKinds.value = kinds
  const ski = skiLegend(map.queryRenderedFeatures({ layers: SKI_DRAWN.filter((id) => map.getLayer(id)) }), lang.value === 'en')
  if (ski.map((x) => x.label).join() !== skiItems.value.map((x) => x.label).join()) skiItems.value = ski
}
const legendSections = computed(() => {
  const out = []
  const en = lang.value === 'en'
  if (snowOn.value && base.value === 'relief') out.push({ key: 'snow', title: t('seasonSnow'), items: [{ color: '#f4f8fb', label: t('lgSnow') }] })
  if (session.value && show.value.forecast && forecasts.value.size) {
    const levels = new Set()
    for (const f of rangeFeatures) {
      const fc = nowForecast(f)
      if (fc && mapLevel(fc)) for (const { b } of forecastBands(fc.bands)) if (b.danger) levels.add(b.danger)
    }
    if (levels.size) out.push({ key: 'danger', title: t('lgDanger'), note: t('lgDangerNote'),
      items: [...levels].sort().map((l) => ({ color: DANGER_COLORS[l], label: `${l} · ${t(`dl_${l}`)}` })) })
  }
  if (ov.value.avalanche) out.push({ key: 'avy', title: t('avyTerrain'), note: zoom.value < AVY_MIN_Z ? t('avyZoomIn') : null,
    items: AVY_KEY.map(([k, label]) => ({ color: rgbCss(AVY_COLORS[k]), label: t(label) })) })
  if (ov.value.slopes) out.push({ key: 'slopes', title: t('slopeClasses'), note: zoom.value < 9 ? t('slopesZoomIn') : null,
    items: SLOPE_CLASSES.map((k) => ({ color: rgbCss(k.color), label: slopeClassText(k) })) })
  if (ov.value.filter.on) {
    const f = ov.value.filter
    const items = f.slope === 'flat' ? [{ color: rgbCss(FLAT_RGB), label: t('lgFlat') }]
      : legendAspects.value.map((a) => ({ color: rgbCss(a.color), label: a.name }))
    out.push({ key: 'filter', title: t('terrainFilter'), items, note: zoom.value < 9 ? t('ovZoomIn') : filterSummary() })
  }
  if (show.value.highlight && base.value !== 'relief') out.push({ key: 'ranges', title: t('showHighlight'), items: [{ color: RANGE_COLOR, label: t('showHighlight') }] })
  if (show.value.reports && observations.value.length && (!both() || zoom.value >= SWITCH_ZOOM)) {
    const items = [{ shape: 'dot', color: '#ffcc33', label: t('conditions') }, { shape: 'square', color: '#ffcc33', label: t('pitTests') }]
    if (observations.value.some(hasInstability)) items.push({ shape: 'dot', color: '#ff4d4d', label: t('lgUnstable') })
    if (observations.value.some((o) => o.blur_location)) items.push({ shape: 'ring', color: '#ffcc33', label: t('lgBlur') })
    out.push({ key: 'reports', title: t('lgReports'), items })
  }
  if (skiItems.value.length) out.push({ key: 'ski', title: t('lgSki'), items: skiItems.value, note: t('lgSkiNote') })
  if (poiKinds.value.length) out.push({ key: 'pois', title: t('lgPois'),
    items: poiKinds.value.map((k) => ({ shape: 'img', src: poiImageUrl(k), label: POI_KINDS[k].name[en ? 1 : 0] })) })
  return out
})

// A tap on a point of interest (lib/pois.js): what it is, its name, its height. The tiles' points have
// no height, so it is read from the elevation tiles; OSM's own height first, where it has one.
let poiPopup = null
function bindPoiTaps() {
  map.on('click', POI_LAYERS, async (e) => {
    const f = e.features?.[0]
    const k = f && POI_KINDS[featureKind(f)]
    if (!k) return
    const en = lang.value === 'en'
    const p = f.properties
    const name = f.layer.id.startsWith('poi-file') ? (en ? p.ne || p.n : p.n) : (en ? p.name_en || p['name:latin'] || p.name : p['name:el'] || p.name)
    const [lon, lat] = f.geometry.coordinates
    const html = (m) => `<strong>${esc(k.name[en ? 1 : 0])}</strong>${name ? `<br>${esc(name)}` : ''}`
      + `<br>${m != null ? `${m} m` : '–'}`
    poiPopup?.remove()
    poiPopup = new maplibregl.Popup({ offset: 12, maxWidth: '240px' }).setLngLat([lon, lat]).setHTML(html(p.e ?? p.ele ?? null)).addTo(map)
    if (p.e == null && p.ele == null) {
      const popupNow = poiPopup
      const m = await elevationAt(lon, lat)
      if (popupNow === poiPopup && popupNow.isOpen()) popupNow.setHTML(html(m))
    }
  })
  map.on('mouseenter', POI_LAYERS, () => { map.getCanvas().style.cursor = 'pointer' })
  map.on('mouseleave', POI_LAYERS, () => { map.getCanvas().style.cursor = '' })
  // A tap on a lift or piste (lib/ski.js): its type or grade and name, and the height where tapped.
  // A point of interest under the finger wins.
  map.on('click', SKI_TAP, async (e) => {
    if (map.queryRenderedFeatures(e.point, { layers: POI_LAYERS.filter((id) => map.getLayer(id)) }).length) return
    const fs = e.features || []
    const f = fs.find((x) => x.properties.t === 'lift') || fs[0]
    if (!f) return
    const { title, name } = skiText(f.properties, lang.value === 'en')
    const { lng, lat } = e.lngLat
    const html = (m) => `<strong>${esc(title)}</strong>${name ? `<br>${esc(name)}` : ''}<br>${m != null ? `${m} m` : '–'}`
    poiPopup?.remove()
    const popupNow = poiPopup = new maplibregl.Popup({ offset: 6, maxWidth: '240px' }).setLngLat([lng, lat]).setHTML(html(null)).addTo(map)
    const m = await elevationAt(lng, lat)
    if (popupNow === poiPopup && popupNow.isOpen()) popupNow.setHTML(html(m))
  })
  map.on('mouseenter', SKI_TAP, () => { map.getCanvas().style.cursor = 'pointer' })
  map.on('mouseleave', SKI_TAP, () => { map.getCanvas().style.cursor = '' })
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
  if (o.snowline_m != null) bits.push(`${esc(t('snowlineObs'))}: ${o.snowline_m} m`)
  const tests = o.pit?.snowProfileResults?.stbTests || []
  if (tests.length) bits.push(esc(tests.map((x) => x.notation).join(' · ')))
  return `${head}${bits.length ? '<br>' + bits.join('<br>') : ''}`
    + `<br><a href="#/obs/${o.id}" data-obs="${o.id}">${esc(t('more'))} →</a>`
}

async function load() {
  error.value = null
  const { data, error: e } = await supabase.from('published_observations').select('*')
    .gte('observed_at', since().toISOString()).order('observed_at', { ascending: false }).limit(1000)
  if (e) { error.value = e.message; return }
  // Nothing in the default 7 days: widen to 30 days, then the season, and say so (the observer didn't choose it)
  if (!data.length && !periodPicked.value && period.value !== 'season') {
    widened.value = true
    period.value = period.value === 'd7' ? 'd30' : 'season' // the watch on period loads again
    return
  }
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

// All reports loaded for the chosen period, in the export format (O-38); CC BY 4.0
function downloadShown() {
  const data = {
    format: 'rucksack-observations/1',
    licence: 'CC BY 4.0, attribute each report to its observer and Rucksack',
    downloaded_at: new Date().toISOString(),
    period: { from: since().toISOString(), to: new Date().toISOString() },
    observations: observations.value.map(exportObservation),
  }
  downloadFile(`rucksack-observations-${new Date().toISOString().slice(0, 10)}.json`,
    JSON.stringify(data, null, 2), 'application/json')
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
          <img v-if="avatarUrl" :src="avatarUrl" alt="" referrerpolicy="no-referrer" @error="avatarError">
          <Icon v-else name="menu" />
          <span v-if="draftCount" class="count">{{ draftCount }}</span>
        </button>
      </div>
      <div class="chips chips-right">
        <button class="chip chip-map" @click="sheet = sheet === 'layers' ? null : 'layers'" :aria-label="t('mapLayers')">
          <Icon name="layers" /></button>
        <!-- The terrain filter, when on: a small chip under the layers button, out of the way of the
             map. Its colour dots are the aspects shown. Zoomed out (the filter is drawn from zoom 9)
             it is faded, with no text, and a tap zooms in -->
        <button v-if="ov.filter.on" type="button" :class="['chip', 'chip-map', 'filter-chip', { far: zoom < 9 }]"
          :aria-label="`${t('terrainFilter')}: ${zoom < 9 ? t('ovZoomIn') : filterSummary()}`" :title="zoom < 9 ? t('ovZoomIn') : filterSummary()"
          @click="zoom < 9 ? zoomToFilter() : (sheet = 'layers')">
          <Icon name="filter" size="16" />
          <i v-if="ov.filter.slope === 'flat'" class="fc-dot" :style="{ background: rgbCss(FLAT_RGB) }"></i>
          <span v-else-if="ov.filter.aspects.length && ov.filter.aspects.length < 8" class="fc-dots">
            <i v-for="a in legendAspects" :key="a.name" class="fc-dot" :style="{ background: rgbCss(a.color) }"></i></span>
          <span class="fc-text">{{ slopeText(ov.filter.slope) }}</span>
        </button>
      </div>
    </div>

    <div class="rating-banner">
      <template v-if="!session"><Icon name="user" size="13" />{{ t('dangerSignIn') }}</template>
      <template v-else-if="forecasts.size"><Icon name="alert" size="13" />{{ t('dangerUnderTest') }}</template>
      <template v-else><Icon name="clock" size="13" />{{ t('noDangerYet') }}</template>
    </div>
    <div v-if="error" class="status err map-msg">{{ error }}</div>
    <div v-else-if="show.reports && widened && !sheet" class="status map-msg">
      <template v-if="observations.length">{{ t('noReportsWidened') }} {{ t(period) }} ({{ observations.length }})</template>
      <template v-else>{{ t('noReportsSeason') }}</template>
    </div>

    <MapLegend v-if="!sheet" :sections="legendSections" />

    <button class="fab" @click="newReport"><Icon name="plus" size="20" /><span>{{ t('newReport') }}</span></button>

    <!-- The range under the view, one tap away: while no panel is open, and over the pulled-down drawer
         once the map has been moved to another range (author, 2026-12-30) -->
    <button v-if="hereRange && (!sheet || (sheet === 'range' && !rangeOpen && hereRange !== range))" type="button"
      :class="['here-chip', { 'over-drawer': sheet === 'range', 'over-fc': sheet === 'range' && range && forecastOf(range) }]" @click="openRange(hereRange)">
      <Icon name="mountain" size="16" /><template v-if="sheet === 'range'">{{ t('goToRange') }}&nbsp;</template>{{ rangeName(hereRange, lang) }}<Icon name="chevronUp" size="16" />
    </button>

    <!-- The range drawer keeps the map in use: no dark backdrop -->
    <div v-if="sheet && sheet !== 'range'" class="sheet-backdrop" @click="sheet = null"></div>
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
      <div v-for="row in [['labels', 'tag', 'showLabels'], ['highlight', 'area', 'showHighlight'], ['reports', 'pin', 'showReports'], ...(session ? [['forecast', 'alert', 'showForecast']] : [])]"
        :key="row[0]" class="show-row">
        <span class="row-label"><Icon :name="row[1]" size="18" class="muted" />{{ t(row[2]) }}</span>
        <button :class="['switch', { on: show[row[0]] }]" role="switch" :aria-checked="show[row[0]]" :aria-label="t(row[2])"
          @click="toggleShow(row[0])"><span></span></button>
      </div>
      <div v-if="show.reports" class="period-row" role="radiogroup" :aria-label="t('reportsFrom')">
        <span class="period-label">{{ t('reportsFrom') }}</span>
        <div class="seg-mini">
          <button v-for="p in ['d7', 'd30', 'season']" :key="p" :class="{ on: period === p }" role="radio"
            :aria-checked="period === p" @click="pickPeriod(p)">{{ t(p) }}</button>
        </div>
      </div>
      <button v-if="show.reports && observations.length" type="button" class="btn-sm wide-sm r-gap" @click="downloadShown">
        <Icon name="download" size="16" />{{ t('downloadShown') }} ({{ observations.length }})</button>
      <p v-if="show.labels && show.reports" class="hint">{{ t('showBoth') }}</p>

      <!-- Avalanche terrain: release slopes and their runout, from the terrain alone -->
      <div class="filter-head">
        <span class="row-label strong"><Icon name="alert" size="18" />{{ t('avyTerrain') }}</span>
        <button :class="['switch', { on: ov.avalanche }]" role="switch" :aria-checked="ov.avalanche"
          :aria-label="t('avyTerrain')" @click="toggleAvalanche"><span></span></button>
      </div>
      <div class="slope-key">
        <span v-for="[k, label] in AVY_KEY" :key="k"><i :style="{ background: rgbCss(AVY_COLORS[k]) }"></i>{{ t(label) }}</span>
      </div>
      <p class="hint">{{ ov.avalanche && zoom < AVY_MIN_Z ? t('avyZoomIn') : t('avyWhat') }}</p>

      <!-- Slope classes: the swatches under the switch are the legend (nothing floats over the map) -->
      <div class="filter-head">
        <span class="row-label strong"><Icon name="slope" size="18" />{{ t('slopeClasses') }}</span>
        <button :class="['switch', { on: ov.slopes }]" role="switch" :aria-checked="ov.slopes"
          :aria-label="t('slopeClasses')" @click="toggleSlopes"><span></span></button>
      </div>
      <div class="slope-key">
        <span v-for="k in SLOPE_CLASSES" :key="k.from"><i :style="{ background: rgbCss(k.color) }"></i>{{ slopeClassText(k) }}</span>
      </div>
      <p v-if="ov.slopes && zoom < 9" class="hint">{{ t('slopesZoomIn') }}</p>

      <div class="filter-head">
        <span class="row-label strong"><Icon name="filter" size="18" />{{ t('terrainFilter') }}</span>
        <button :class="['switch', { on: ov.filter.on }]" role="switch" :aria-checked="ov.filter.on"
          :aria-label="t('terrainFilter')" @click="setFilter('on', !ov.filter.on)"><span></span></button>
      </div>
      <p v-if="!ov.filter.on" class="hint">{{ t('filterWhat') }}</p>
      <template v-if="ov.filter.on">
        <div class="f-block">
          <div class="f-label"><Icon name="compass" size="16" />{{ t('aspectPick') }}</div>
          <AspectDial :model-value="ov.filter.aspects" :disabled="ov.filter.slope === 'flat'"
            @update:model-value="(v) => setFilter('aspects', v)" />
          <p v-if="ov.filter.slope === 'flat'" class="hint center">{{ t('flatNoAspect') }}</p>
        </div>

        <div class="f-block">
          <div class="f-label"><Icon name="slope" size="16" />{{ t('slopeLabel') }}</div>
          <div class="chips-row" role="radiogroup" :aria-label="t('slopeLabel')">
            <button v-for="s in SLOPE_OPTIONS" :key="s" :class="['chip-opt', { on: ov.filter.slope === s, flat: s === 'flat' }]"
              role="radio" :aria-checked="ov.filter.slope === s" @click="setFilter('slope', s)">{{ slopeText(s) }}</button>
          </div>
        </div>

        <div class="f-block">
          <div class="f-label"><Icon name="elevation" size="16" />{{ t('elevLabel') }}<span class="f-value">{{ elevText }}</span></div>
          <RangeSlider v-model:low="elevLow" v-model:high="elevHigh" :min="ELEV_MIN" :max="ELEV_MAX" :step="ELEV_STEP"
            :label-low="t('elevFrom')" :label-high="t('elevTo')" />
          <div class="range-ends"><span>{{ fmtM(ELEV_MIN) }}</span><span>{{ fmtM(ELEV_MAX) }}</span></div>
        </div>
      </template>
      <p class="hint">{{ t('ovNote') }}</p>
    </div>

    <!-- The range sheet (redesign 2026-12-30): how dangerous, where, why. Pulled down: the name and the
         worst band in one row. Pulled up: the days, one row per height, each problem once, the actions,
         the reports. -->
    <div v-if="sheet === 'range' && range" :class="['sheet', 'range-drawer', { peek: !rangeOpen, 'peek-fc': !rangeOpen && forecastOf(range) }]">
      <div class="drawer-top" @touchstart.passive="drawerTouchStart" @touchend="drawerTouchEnd">
        <button type="button" class="drawer-pull" :aria-expanded="rangeOpen" :aria-label="rangeOpen ? t('showLess') : t('showMore')"
          @click="rangeOpen = !rangeOpen"><span class="sheet-grab"></span></button>
        <div class="drawer-title" @click="rangeOpen = !rangeOpen">
          <h1>{{ rangeName(range, lang) }}</h1>
          <p v-if="rangeOpen" class="hint">{{ t('summit') }} {{ range.properties.summit_m }} m</p>
          <p v-if="rangeOpen && snowNote(range)" class="hint snow-note"><Icon name="snow" size="13" />{{ snowNote(range) }}</p>
        </div>
        <button class="icon-btn" :aria-label="t('close')" @click="closeRange"><Icon name="close" /></button>
      </div>
      <template v-if="forecastOf(range)">
        <!-- Pulled down: the worst band of the chosen day -->
        <button v-if="!rangeOpen" type="button" class="rs-summary" @click="rangeOpen = true">
          <span class="rs-level" :style="{ '--lvl': lvlColor(worstBand(forecastOf(range)).b) }">{{ lvlText(worstBand(forecastOf(range)).b) }}</span>
          <span class="rs-text">
            <b>{{ lvlName(worstBand(forecastOf(range)).b) }} {{ t('fcAt') }} {{ worstBand(forecastOf(range)).label }}</b>
            <span>{{ problemRows(forecastOf(range)).map((p) => t(`prob_${p.type}`)).join(' · ')
              || (lowBand(worstBand(forecastOf(range)).b) ? t('fcFieldShort') : t('fcNoProblem')) }}</span>
          </span>
          <Icon name="chevronUp" size="20" />
        </button>
        <section v-else class="rs-block">
          <!-- The days, each with its highest level -->
          <div v-if="forecastDays(range).length > 1" class="rs-days" role="tablist">
            <button v-for="(d, i) in forecastDays(range)" :key="d.valid_from" type="button" role="tab"
              :aria-selected="Math.min(fcDay, forecastDays(range).length - 1) === i"
              :class="{ on: Math.min(fcDay, forecastDays(range).length - 1) === i }" @click="fcDay = i">
              {{ i === 0 ? t('fcToday') : fmtFcDay(d.valid_from) }}
              <i :style="{ background: DANGER_COLORS[mapLevel(d)?.danger] || 'transparent' }"></i>
            </button>
          </div>
          <!-- One row per model height, highest first -->
          <div class="rs-bands">
            <!-- a tap: why this level (WhyLevel.vue) -->
            <router-link v-for="row in bandRows(forecastOf(range))" :key="row.k" class="rs-band rs-band-link"
              :to="{ path: `/why/${range.properties.id}`, query: { day: forecastOf(range).valid_from, band: row.k } }"
              :aria-label="`${t('whyLevel')}: ${lvlName(row.b)}, ${row.label}`">
              <span class="rs-level" :style="{ '--lvl': lvlColor(row.b) }">{{ lvlText(row.b) }}</span>
              <span class="rs-text"><b>{{ lvlName(row.b) }}</b><span>{{ row.label }}<template v-if="!row.b.danger"> · {{ t('dl_none_why') }}</template></span></span>
              <ProblemIcon v-for="p in row.b.problems || []" :key="p.type" :type="p.type" />
              <Icon name="chevron" size="18" class="rs-band-go" />
            </router-link>
          </div>
          <!-- Level 1 or no rating: low is not safe (author, 2026-12-31) -->
          <p v-if="fieldNote(forecastOf(range))" class="rs-field"><Icon name="info" size="16" />
            <span>{{ t('fcFieldNote') }} <router-link to="/guide">{{ t('guide') }}</router-link></span></p>
          <!-- Each problem once: its heights and aspects -->
          <ul v-if="problemRows(forecastOf(range)).length" class="rs-problems">
            <li v-for="p in problemRows(forecastOf(range))" :key="p.type">
              <svg class="rs-rose" viewBox="0 0 24 24" role="img" :aria-label="p.aspects.join(', ')">
                <path v-for="(a, i) in ASPECTS4" :key="a" d="M12 12 L5 5 A10 10 0 0 1 19 5 Z" :transform="`rotate(${i * 90} 12 12)`"
                  :class="{ on: p.aspects.includes(a) }" />
              </svg>
              <span class="rs-text"><b>{{ t(`prob_${p.type}`) }}</b><span>{{ p.where }}<template v-if="p.aspects.length"> · {{ p.aspects.join(' ') }}</template></span></span>
            </li>
          </ul>
          <p v-if="loadedRow(forecastOf(range))" class="rs-loaded"><Icon name="wind" size="16" />
            <span><b>{{ t('fcWindLoaded') }}</b> {{ loadedRow(forecastOf(range)).where }} · {{ loadedRow(forecastOf(range)).aspects.join(' ') }}
              <small>{{ t('fcWindLoadedNote') }}</small></span></p>
          <p v-if="lang === 'en' ? forecastOf(range).note_en : forecastOf(range).note_el" class="rs-note">{{ lang === 'en' ? forecastOf(range).note_en : forecastOf(range).note_el }}</p>
          <!-- The forecast's status, once: under test, until when, and fewer models when some did not run -->
          <p class="rs-status"><Icon name="info" size="14" />{{ t('fcUnderTest') }} · {{ t('fcUntil') }} {{ fmtUntil(forecastOf(range).valid_to) }}<template
            v-if="fewerSetups(forecastOf(range)) < setupsTotal(forecastOf(range))"> · {{ fewerSetups(forecastOf(range)) }} {{ t('fcSetupsOf') }} {{ setupsTotal(forecastOf(range)) }} {{ t('fcSetups') }}</template></p>
        </section>
      </template>
      <p v-else-if="!session" class="r-note"><Icon name="user" size="16" />{{ t('dangerSignIn') }}</p>
      <p v-else class="r-note"><Icon name="clock" size="16" />{{ t('noRatingYet') }} — {{ t('noRatingWhy') }}</p>
      <div class="rs-actions">
        <router-link v-if="session && range.properties.model" :to="`/snowpack/${range.properties.id}`" class="btn rs-main">
          <Icon name="pit" size="18" />{{ t('expectedSnowpack') }}</router-link>
        <router-link v-if="range.properties.model" :to="`/weather/${range.properties.id}`" class="btn-sm rs-wide">
          <Icon name="snow" size="16" />{{ t('mountainWeather') }}</router-link>
        <div class="rs-row">
          <button type="button" class="btn-sm" @click="focusRange"><Icon name="expand" size="16" />{{ t('zoomToRange') }}</button>
          <button type="button" class="btn-sm save-range" :disabled="!!saving" @click="saveThisRange">
            <Icon name="download" size="16" />
            <template v-if="saving?.id === range.properties.id">{{ saving.total ? Math.round((saving.done / saving.total) * 100) : 0 }}%</template>
            <template v-else>{{ savedInfo ? t('saveAgain') : t('saveForOffline') }}</template>
            <i v-if="saving?.id === range.properties.id" class="save-bar" :style="{ width: `${saving.total ? (saving.done / saving.total) * 100 : 0}%` }"></i>
          </button>
        </div>
        <p v-if="saveNote" class="hint save-note">{{ saveNote }}</p>
        <p v-else-if="savedInfo && !saving" class="hint">{{ t('savedOn') }} {{ fmtDay(savedInfo.at) }} · {{ fmtMB(savedInfo.bytes) }}</p>
      </div>
      <h2 class="rs-h2">{{ t('rangeReports') }}, {{ t(period) }}</h2>
      <p v-if="!rangeObs().length" class="hint">{{ t('nothingHere') }}</p>
      <button v-for="o in rangeObs()" :key="o.id" type="button" class="rs-report" @click="openObs(o)">
        <span class="rs-text"><b>{{ o.kind === 'pit' ? t('pitTests') : t('conditions') }}<template
          v-if="(o.signs || []).some((s) => s !== 'none') || o.avalanches?.length"> <em>· {{ t('warningSigns') }}</em></template></b>
          <span>{{ o.elevation_m ?? '–' }} m · {{ aspectName(o.aspect_deg) }} · {{ o.slope_deg ?? '–' }}°</span></span>
        <span class="rs-when">{{ when(o.observed_at) }}</span>
      </button>
    </div>
    <div v-if="sheet === 'obs' && obsOpen" class="sheet obs-sheet">
      <div class="sheet-bar">
        <button v-if="obsFromRange" class="icon-btn" :aria-label="t('back')" @click="closeObs"><Icon name="back" size="18" /></button>
        <span class="sheet-grab"></span>
        <button class="icon-btn" :aria-label="t('close')" @click="obsFromRange = false; closeObs()"><Icon name="close" size="18" /></button>
      </div>
      <ObservationDetail :obs="obsOpen" />
    </div>
    <!-- App menu: a panel from the left with the profile on top, the main pages, small settings at the foot -->
    <nav v-if="sheet === 'menu'" class="drawer" :aria-label="t('menu')">
      <div class="drawer-head">
        <span class="drawer-brand">Rucksack</span>
        <button class="icon-btn" :aria-label="t('close')" @click="sheet = null"><Icon name="close" /></button>
      </div>

      <router-link v-if="session" to="/account" class="profile-card">
        <span class="avatar">
          <img v-if="avatarUrl" :src="avatarUrl" alt="" referrerpolicy="no-referrer" @error="avatarError">
          <template v-else>{{ initials }}</template>
        </span>
        <span class="profile-text">
          <strong>{{ displayName }}</strong>
          <small>{{ session.user.email }}</small>
        </span>
        <Icon name="chevron" size="18" class="muted" />
      </router-link>
      <GoogleSignIn v-else />

      <div class="drawer-list">
        <router-link to="/drafts" class="drawer-item">
          <Icon name="drafts" /><span>{{ t('drafts') }}</span>
          <span v-if="draftCount" class="pill">{{ draftCount }}</span>
        </router-link>
        <router-link to="/rules" class="drawer-item">
          <Icon name="note" /><span>{{ t('rulesTitle') }}</span>
        </router-link>
        <router-link v-if="isReviewer" to="/review" class="drawer-item">
          <Icon name="review" /><span>{{ t('review') }}</span>
        </router-link>
        <router-link v-if="isReviewer" to="/scorecard" class="drawer-item">
          <Icon name="target" /><span>{{ t('scorecard') }}</span>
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
        <router-link to="/guide" class="foot-link"><Icon name="compass" size="16" />{{ t('guide') }}</router-link>
        <router-link to="/credits" class="foot-link"><Icon name="info" size="16" />{{ t('credits') }}</router-link>
        <p class="fine">{{ t('unverified') }}</p>
      </div>
    </nav>
  </div>
</template>
