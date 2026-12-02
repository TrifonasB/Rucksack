<!-- Report location: GPS first, always movable on the map, expandable to full screen (O-21).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { GREECE, START_ZOOM, createMap, gpsElement, maplibregl } from '../lib/mapbase.js'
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

onMounted(async () => {
  await nextTick()
  const loc = props.draft.location
  map = createMap(mapEl.value, { center: loc ? [loc.lon, loc.lat] : GREECE, zoom: loc ? 14 : START_ZOOM,
    lang: lang.value })
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-left')
  if (loc) place(loc.lat, loc.lon, false)
  if (!props.readonly) {
    map.on('click', (e) => {
      // A tap on the zoomed-out map only zooms in; the position is set once the map is close enough.
      if (map.getZoom() < 11) { map.easeTo({ center: e.lngLat, zoom: Math.min(map.getZoom() + 4, 13) }); return }
      move(e.lngLat.lat, e.lngLat.lng)
    })
    if (!loc || loc.source === 'gps') startGps()
  }
})
onBeforeUnmount(() => { stopGps(); if (map) map.remove() })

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

watch(expanded, async () => { await nextTick(); map.resize() })
</script>

<template>
  <div :class="['locmap', { expanded }]">
    <div ref="mapEl" class="locmap-map"></div>
    <button class="chip chip-map locmap-expand" :aria-label="expanded ? t('collapseMap') : t('expandMap')" @click="expanded = !expanded">
      <Icon :name="expanded ? 'close' : 'expand'" size="18" /><span v-if="expanded">{{ t('collapseMap') }}</span>
    </button>
  </div>
  <div class="loc-line">
    <template v-if="draft.location">
      {{ t('lat') }} {{ draft.location.lat.toFixed(5) }} · {{ t('lon') }} {{ draft.location.lon.toFixed(5) }}
      · {{ t('elev') }} {{ draft.override.elevation_m ?? draft.auto.elevation_m ?? '…' }} m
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
