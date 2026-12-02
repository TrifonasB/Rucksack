<!-- Review queue for the author (O-08): publish or reject, flag implausible values, verify observers.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onMounted, ref, watch } from 'vue'
import { isReviewer, supabase } from '../lib/supabase.js'
import { aspectName } from '../lib/terrain.js'
import MediaGallery from '../components/MediaGallery.vue'
import { lang, t } from '../lib/i18n.js'

const STATUSES = ['submitted', 'published', 'rejected']
const status = ref('submitted')
const rows = ref([])
const loading = ref(false)
const error = ref(null)
const notes = ref({})
const busy = ref({})

// Greece with some margin (O-08: implausible values are flagged, not blocked)
const GR = { latMin: 34.5, latMax: 42.0, lonMin: 19.0, lonMax: 30.0 }

function flags(o) {
  const f = []
  const observed = new Date(o.observed_at)
  const sent = new Date(o.submitted_at)
  if (observed > new Date(sent.getTime() + 10 * 60000)) f.push('f_future')
  if (sent - observed > 30 * 86400000) f.push('f_old')
  if (o.gps_accuracy_m != null && o.gps_accuracy_m > 100) f.push('f_gps')
  if (o.elevation_m != null && o.elevation_m < 800) f.push('f_low')
  if (o.slope_deg != null && o.slope_deg > 60) f.push('f_steep')
  if (o.new_snow_cm != null && o.new_snow_cm > 150) f.push('f_snow')
  if (o.lat < GR.latMin || o.lat > GR.latMax || o.lon < GR.lonMin || o.lon > GR.lonMax) f.push('f_outside')
  const a = o.auto_values || {}
  const far = (k, lim) => o.overridden?.includes(k) && a[k] != null && o[k] != null && Math.abs(o[k] - a[k]) > lim
  if (far('elevation_m', 300) || far('slope_deg', 20)) f.push('f_override')
  if (!o.signs?.length && o.new_snow_cm == null && !o.surface?.length && o.wind_transport == null
      && !o.notes && !o.media_count) f.push('f_empty')
  return f
}

async function load() {
  if (!isReviewer.value) return
  loading.value = true
  error.value = null
  const { data, error: e } = await supabase.from('observations_review').select('*')
    .eq('status', status.value).order('submitted_at', { ascending: status.value === 'submitted' }).limit(200)
  loading.value = false
  if (e) { error.value = e.message; return }
  rows.value = data
}

onMounted(load)
watch([status, isReviewer], load)

async function decide(o, newStatus) {
  busy.value[o.id] = true
  const { error: e } = await supabase.rpc('review_observation',
    { obs_id: o.id, new_status: newStatus, note: notes.value[o.id] || null })
  busy.value[o.id] = false
  if (e) { error.value = e.message; return }
  rows.value = rows.value.filter((r) => r.id !== o.id)
}

async function setVerified(o, verified) {
  const { error: e } = await supabase.rpc('set_verified_observer', { target: o.observer_id, verified })
  if (e) { error.value = e.message; return }
  rows.value.filter((r) => r.observer_id === o.observer_id).forEach((r) => { r.verified_observer = verified })
}

function when(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}
function mapLink(o) {
  return `https://www.openstreetmap.org/?mlat=${o.lat}&mlon=${o.lon}#map=15/${o.lat}/${o.lon}`
}
</script>

<template>
  <h1>{{ t('reviewTitle') }}</h1>
  <p v-if="!isReviewer" class="status err">{{ t('notReviewer') }}</p>
  <template v-else>
    <div class="grid3">
      <button v-for="s in STATUSES" :key="s" :class="['toggle', { on: status === s }]" @click="status = s">
        {{ t(`st_${s}`) }}
      </button>
    </div>
    <div v-if="error" class="status err">{{ error }}</div>
    <p v-if="loading" class="hint">…</p>
    <p v-else-if="!rows.length" class="hint">{{ t('nothingHere') }}</p>

    <article v-for="o in rows" :key="o.id" class="card">
      <div>
        <strong>{{ o.nickname || t('noNickname') }}</strong>
        <span v-if="o.verified_observer" class="badge sent"> ✓ {{ t('verifiedObserver') }}</span>
      </div>
      <div class="meta">
        {{ t('observed') }}: {{ when(o.observed_at) }} · {{ t('submitted') }}: {{ when(o.submitted_at) }}
      </div>
      <div class="meta">
        {{ o.lat.toFixed(5) }}, {{ o.lon.toFixed(5) }}
        ({{ o.location_source === 'gps' ? `GPS ±${o.gps_accuracy_m ?? '?'} m` : 'map' }}{{ o.blur_location ? ', ~1 km public' : '' }})
        · <a :href="mapLink(o)" target="_blank" rel="noopener">{{ t('openMap') }}</a>
      </div>
      <div class="meta">
        {{ o.elevation_m ?? '–' }} m · {{ o.slope_deg ?? '–' }}° · {{ aspectName(o.aspect_deg) }}
        <template v-if="o.overridden?.length"> · {{ o.overridden.join(', ') }} ✎</template>
      </div>

      <ul style="margin:10px 0;padding-left:20px">
        <li><strong>{{ o.kind === 'pit' ? t('pitTests') : t('conditions') }}</strong> · {{ o.detail_level === 'detailed' ? t('detailed') : t('quick') }}
          · <router-link :to="`/obs/${o.id}`" v-if="status === 'published'">{{ t('more') }}</router-link></li>
        <li v-if="o.pit?.snowProfileResults?.stbTests?.length" class="test-label">
          {{ o.pit.snowProfileResults.stbTests.map((x) => x.notation).join(' · ') }}</li>
        <li v-if="o.pit">{{ t('layers') }}: {{ o.pit.snowProfileResults?.stratProfile?.layers?.length ?? 0 }} · {{ t('hs') }}: {{ o.total_depth_cm ?? '–' }}</li>
        <li v-if="o.avalanches?.length">⚠ {{ t('avalanchesSeen') }}: {{ o.avalanches.length }}</li>
        <li v-if="o.signs?.length">{{ t('signs') }}: {{ o.signs.map(t).join(', ') }}</li>
        <li v-if="o.new_snow_cm != null">{{ t('newSnow') }}: {{ o.new_snow_cm }}</li>
        <li v-if="o.surface?.length">{{ t('surface') }}: {{ o.surface.map(t).join(', ') }}</li>
        <li v-if="o.wind_transport != null">{{ t('windTransport') }}: {{ o.wind_transport ? t('yes') : t('no') }}</li>
        <li v-if="o.media_count">{{ o.media_count }} {{ t('mediaOnPhone') }}</li>
      </ul>
      <p v-if="o.notes" style="white-space:pre-wrap">{{ o.notes }}</p>
      <MediaGallery v-if="o.media_count" :observation-id="o.id" :expected="o.media_count" />

      <div v-if="flags(o).length" class="status err">
        ⚠ {{ t('flags') }}: {{ flags(o).map(t).join(' · ') }}
      </div>
      <p v-if="o.reviewer_note && status !== 'submitted'" class="hint">✎ {{ o.reviewer_note }}</p>

      <template v-if="status === 'submitted'">
        <label class="field"><span>{{ t('reviewerNote') }}</span>
          <input type="text" v-model="notes[o.id]" /></label>
        <div class="row">
          <button class="btn primary" :disabled="busy[o.id]" @click="decide(o, 'published')">✓ {{ t('publish') }}</button>
          <button class="btn danger" :disabled="busy[o.id]" @click="decide(o, 'rejected')">✕ {{ t('reject') }}</button>
        </div>
      </template>
      <button v-else class="btn wide" :disabled="busy[o.id]" @click="decide(o, 'submitted')">{{ t('backToQueue') }}</button>

      <button class="btn wide" @click="setVerified(o, !o.verified_observer)">
        {{ o.verified_observer ? t('unmarkVerified') : t('markVerified') }}
      </button>
    </article>
  </template>
</template>
