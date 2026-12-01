<!-- Report location: GPS first, always movable on the map, expandable to full screen (O-21).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'
import { BASES, GREECE, gpsIcon, initialBase } from '../lib/mapbase.js'
import { t } from '../lib/i18n.js'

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
  map = L.map(mapEl.value, { zoomControl: true }).setView(loc ? [loc.lat, loc.lon] : GREECE, loc ? 15 : 7)
  BASES[initialBase()].make().addTo(map)
  if (loc) place(loc.lat, loc.lon, false)
  if (!props.readonly) {
    map.on('click', (e) => {
      // A tap on the zoomed-out map only zooms in; the position is set once the map is close enough.
      if (map.getZoom() < 12) { map.setView(e.latlng, Math.min(map.getZoom() + 4, 14)); return }
      move(e.latlng.lat, e.latlng.lng)
    })
    if (!loc || loc.source === 'gps') startGps()
  }
})
onBeforeUnmount(() => { stopGps(); if (map) map.remove() })

function place(lat, lon, pan = true) {
  if (marker) marker.setLatLng([lat, lon])
  else {
    marker = L.marker([lat, lon], { draggable: !props.readonly, icon: gpsIcon() }).addTo(map)
    marker.on('dragend', () => { const p = marker.getLatLng(); move(p.lat, p.lng) })
  }
  if (pan) map.setView([lat, lon], Math.max(map.getZoom(), 15))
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

watch(expanded, async () => { await nextTick(); map.invalidateSize() })
</script>

<template>
  <div :class="['locmap', { expanded }]">
    <div ref="mapEl" class="locmap-map"></div>
    <button class="chip chip-map locmap-expand" @click="expanded = !expanded">
      {{ expanded ? '✕ ' + t('collapseMap') : '⤢' }}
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
    <template v-else>🛰️ {{ t('locating') }}</template>
  </div>
  <button v-if="!readonly && draft.location?.source === 'map'" class="btn wide" @click="backToGps">◎ {{ t('backToGps') }}</button>
</template>
