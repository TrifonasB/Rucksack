<!-- Report location: GPS first, always movable on the map, expandable to full screen (O-21).
     Layers (2026-12-02): background, steep slopes by aspect (≥ 30°) and nearby published reports.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  BASES, FIRST_LABEL, GREECE, START_ZOOM, baseThumbnail, createMap, gpsElement, initialBase, maplibregl,
  pinElement, rememberBase, setBase as showBase,
} from '../lib/mapbase.js'
import { ASPECTS, addOverlay, removeOverlay } from '../lib/overlays.js'
import { supabase } from '../lib/supabase.js'
import { lang, t } from '../lib/i18n.js'
import Icon from './Icon.vue'

const props = defineProps({ draft: Object, readonly: Boolean })
const emit = defineEmits(['moved'])
const mapEl = ref(null)
const expanded = ref(false)
const gpsState = ref('idle') // idle | waiting | fix | error
let map = null
let marker = null
let watchId = null
let stopTimer = null

// Layers, remembered on this phone (the background is shared with the home map)
const STEEP = 30 // degrees: avalanche terrain starts about here
const panel = ref(false)
const base = ref(initialBase())
const thumbs = ref({})
const stored = (k, d) => { try { const v = localStorage.getItem(k); return v == null ? d : v === '1' } catch { return d } }
const steep = ref(stored('loc-steep', true))
const nearby = ref(stored('loc-nearby', true))
let pins = []

onMounted(async () => {
  await nextTick()
  const loc = props.draft.location
  map = createMap(mapEl.value, { center: loc ? [loc.lon, loc.lat] : GREECE, zoom: loc ? 14 : START_ZOOM,
    lang: lang.value, base: base.value })
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-left')
  map.once('load', () => { applySteep(); applyNearby() })
  if (loc) place(loc.lat, loc.lon, false)
  if (!props.readonly) {
    map.on('click', (e) => {
      if (panel.value) { panel.value = false; return }
      // A tap on the zoomed-out map only zooms in; the position is set once the map is close enough.
      if (map.getZoom() < 11) { map.easeTo({ center: e.lngLat, zoom: Math.min(map.getZoom() + 4, 13) }); return }
      move(e.lngLat.lat, e.lngLat.lng)
    })
    if (!loc || loc.source === 'gps') startGps()
  }
})
// The map can start hidden (the report's time-and-place box opens closed): it redraws when it gets a size
let sized = null
onMounted(() => {
  sized = new ResizeObserver(() => { if (map && mapEl.value?.clientWidth) map.resize() })
  sized.observe(mapEl.value)
})
onBeforeUnmount(() => { sized?.disconnect(); stopGps(); if (map) map.remove() })

function place(lat, lon, pan = true) {
  if (marker) marker.setLngLat([lon, lat])
  else {
    marker = new maplibregl.Marker({ element: gpsElement(), draggable: !props.readonly }).setLngLat([lon, lat]).addTo(map)
    marker.on('dragend', () => { const p = marker.getLngLat(); move(p.lat, p.lng) })
  }
  if (pan) map.easeTo({ center: [lon, lat], zoom: Math.max(map.getZoom(), 14) })
}

// The observer moved the position: it now comes from the map, and GPS stops overriding it.
function move(lat, lon) {
  stopGps()
  props.draft.location = { lat, lon, accuracy: null, source: 'map' }
  place(lat, lon, false)
  emit('moved')
}

function startGps() {
  if (!('geolocation' in navigator)) { gpsState.value = 'error'; return }
  gpsState.value = 'waiting'
  watchId = navigator.geolocation.watchPosition((p) => {
    const { latitude: lat, longitude: lon, accuracy } = p.coords
    const cur = props.draft.location
    if (!cur || cur.source !== 'gps' || accuracy < (cur.accuracy ?? Infinity)) {
      props.draft.location = { lat, lon, accuracy: Math.round(accuracy), source: 'gps' }
      place(lat, lon)
      emit('moved')
    }
    gpsState.value = 'fix'
    if (accuracy <= 15) stopGps()
  }, () => { if (gpsState.value !== 'fix') gpsState.value = 'error' },
  { enableHighAccuracy: true, maximumAge: 0, timeout: 60000 })
  stopTimer = setTimeout(stopGps, 60000)
}

function stopGps() {
  clearTimeout(stopTimer)
  if (watchId != null) { navigator.geolocation.clearWatch(watchId); watchId = null }
}

function backToGps() {
  props.draft.location = null
  startGps()
}

// ---------------------------------------------------------------- layers
function remember(k, v) { try { localStorage.setItem(k, v ? '1' : '0') } catch { /* private mode */ } }

function openPanel() {
  panel.value = !panel.value
  if (!panel.value) return
  for (const key of Object.keys(BASES)) {
    if (thumbs.value[key]) continue
    Promise.resolve(baseThumbnail(key)).then((u) => { if (u) thumbs.value = { ...thumbs.value, [key]: u } }).catch(() => {})
  }
}

function pickBase(key) {
  base.value = key
  rememberBase(key)
  showBase(map, key).catch(() => { base.value = 'relief'; showBase(map, 'relief') })
}

function applySteep() {
  removeOverlay(map, 'filter')
  if (steep.value) addOverlay(map, 'filter', { s: STEEP }, FIRST_LABEL)
}
function toggleSteep() { steep.value = !steep.value; remember('loc-steep', steep.value); applySteep() }

// Published reports of the last 30 days, as on the home map (only public fields, O-06)
let nearbyLoaded = null
async function applyNearby() {
  pins.forEach((m) => m.remove())
  pins = []
  if (!nearby.value) return
  if (!nearbyLoaded) {
    const since = new Date(Date.now() - 30 * 86400000).toISOString()
    nearbyLoaded = supabase.from('published_observations').select('*').gte('observed_at', since).limit(500)
      .then(({ data }) => data || []).catch(() => [])
  }
  for (const o of await nearbyLoaded) {
    if (!nearby.value) return
    const el = pinElement(o)
    el.title = new Date(o.observed_at).toLocaleDateString(lang.value === 'en' ? 'en-GB' : 'el-GR')
    pins.push(new maplibregl.Marker({ element: el }).setLngLat([Number(o.lon), Number(o.lat)]).addTo(map))
  }
}
function toggleNearby() { nearby.value = !nearby.value; remember('loc-nearby', nearby.value); applyNearby() }

const rgb = (c) => `rgb(${c[0]},${c[1]},${c[2]})`

watch(expanded, async () => { await nextTick(); map.resize() })
</script>

<template>
  <div :class="['locmap', { expanded }]">
    <div ref="mapEl" class="locmap-map"></div>
    <div class="locmap-tools">
      <button :class="['chip', 'chip-map', { on: panel }]" :aria-label="t('mapLayers')" :aria-expanded="panel" @click="openPanel">
        <Icon name="layers" size="18" /></button>
      <button class="chip chip-map" :aria-label="expanded ? t('collapseMap') : t('expandMap')" @click="expanded = !expanded">
        <Icon :name="expanded ? 'close' : 'expand'" size="18" /><span v-if="expanded">{{ t('collapseMap') }}</span>
      </button>
    </div>

    <div v-if="panel" class="locmap-panel" @click.stop>
      <div class="base-row base-row-sm" role="radiogroup" :aria-label="t('mapLayers')">
        <button v-for="(b, key) in BASES" :key="key" :class="['base-btn', { on: base === key }]" role="radio"
          :aria-checked="base === key" :title="b.label[lang === 'en' ? 1 : 0]" @click="pickBase(key)">
          <span class="base-thumb"><img v-if="thumbs[key]" :src="thumbs[key]" alt="" loading="lazy"></span>
          <span class="base-name">{{ b.short[lang === 'en' ? 1 : 0] }}</span>
        </button>
      </div>
      <div class="show-row">
        <span class="row-label"><Icon name="slope" size="16" class="muted" />{{ t('steepSlopes') }}</span>
        <button :class="['switch', { on: steep }]" role="switch" :aria-checked="steep" :aria-label="t('steepSlopes')"
          @click="toggleSteep"><span></span></button>
      </div>
      <div v-if="steep" class="aspect-key">
        <span v-for="a in ASPECTS" :key="a.name"><i :style="{ background: rgb(a.color) }"></i>{{ a.name }}</span>
      </div>
      <div class="show-row">
        <span class="row-label"><Icon name="pin" size="16" class="muted" />{{ t('nearbyReports') }}</span>
        <button :class="['switch', { on: nearby }]" role="switch" :aria-checked="nearby" :aria-label="t('nearbyReports')"
          @click="toggleNearby"><span></span></button>
      </div>
    </div>
  </div>
  <div class="loc-line">
    <template v-if="draft.location">
      {{ t('lat') }} {{ draft.location.lat.toFixed(5) }} · {{ t('lon') }} {{ draft.location.lon.toFixed(5) }}
      <span class="hint">
        ({{ draft.location.source === 'gps' ? `GPS ±${draft.location.accuracy} m` : t('mapLayers') }})
      </span>
    </template>
    <template v-else-if="gpsState === 'error'">{{ t('gpsError') }}</template>
    <template v-else><Icon name="target" size="14" class="inline-icon" /> {{ t('locating') }}</template>
  </div>
  <button v-if="!readonly && draft.location?.source === 'map'" class="btn-sm wide-sm" @click="backToGps">
    <Icon name="target" size="16" />{{ t('backToGps') }}</button>
</template>
