<!-- Public map of published observations (O-06).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'
import { supabase } from '../lib/supabase.js'
import { aspectName } from '../lib/terrain.js'
import { lang, t } from '../lib/i18n.js'

const PERIODS = [7, 30, 365]
const days = ref(30)
const rows = ref([])
const error = ref(null)
const mapEl = ref(null)
let map = null
let layer = null

onMounted(async () => {
  await nextTick()
  map = L.map(mapEl.value).setView([39.0, 22.0], 6)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 17, attribution: '© OpenStreetMap contributors',
  }).addTo(map)
  layer = L.layerGroup().addTo(map)
  load()
})
onBeforeUnmount(() => { if (map) map.remove() })
watch(days, load)

async function load() {
  error.value = null
  const since = new Date(Date.now() - days.value * 86400000).toISOString()
  const { data, error: e } = await supabase.from('published_observations').select('*')
    .gte('observed_at', since).order('observed_at', { ascending: false }).limit(1000)
  if (e) { error.value = e.message; return }
  rows.value = data
  draw()
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])
}
function when(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}

function popup(o) {
  const lines = [
    `<strong>${esc(o.nickname || t('noNickname'))}</strong>${o.verified_observer ? ` ✓ ${esc(t('verifiedObserver'))}` : ''}`,
    esc(when(o.observed_at)),
    `${o.elevation_m ?? '–'} m · ${o.slope_deg ?? '–'}° · ${aspectName(o.aspect_deg)}${o.blur_location ? ' · ~1 km' : ''}`,
  ]
  if (o.signs?.length) lines.push(`${esc(t('signs'))}: ${esc(o.signs.map(t).join(', '))}`)
  if (o.new_snow_cm != null) lines.push(`${esc(t('newSnow'))}: ${o.new_snow_cm}`)
  if (o.surface?.length) lines.push(`${esc(t('surface'))}: ${esc(o.surface.map(t).join(', '))}`)
  if (o.wind_transport != null) lines.push(`${esc(t('windTransport'))}: ${esc(o.wind_transport ? t('yes') : t('no'))}`)
  if (o.notes) lines.push(`<em>${esc(o.notes)}</em>`)
  lines.push(`<small>${esc(t('unverified'))}</small>`)
  return lines.join('<br>')
}

function color(o) {
  if (o.signs?.some((s) => s !== 'none')) return '#ff6b6b' // signs of instability
  return '#ffcc33'
}

function draw() {
  layer.clearLayers()
  for (const o of rows.value) {
    const ll = [Number(o.lat), Number(o.lon)]
    if (o.blur_location) {
      L.circle(ll, { radius: 600, color: color(o), weight: 2, fillOpacity: 0.15 }).bindPopup(popup(o)).addTo(layer)
    } else {
      L.circleMarker(ll, { radius: 10, color: '#0b1d2e', weight: 2, fillColor: color(o), fillOpacity: 0.95 })
        .bindPopup(popup(o)).addTo(layer)
    }
  }
}

</script>

<template>
  <h1>{{ t('mapTitle') }}</h1>
  <div class="grid3">
    <button v-for="d in PERIODS" :key="d" :class="['toggle', { on: days === d }]" @click="days = d">
      {{ d === 365 ? t('lastYear') : `${d} ${t('daysShort')}` }}
    </button>
  </div>
  <div ref="mapEl" class="map" style="height:60vh"></div>
  <div v-if="error" class="status err">{{ error }}</div>
  <p class="hint">
    {{ rows.length }} {{ t('observationsCount') }} ·
    <span style="color:#ff6b6b">●</span> {{ t('legendSigns') }} ·
    <span style="color:#ffcc33">●</span> {{ t('legendOther') }}
  </p>
</template>
