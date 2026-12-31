<!-- Review queue for the author (O-08): publish or reject, flag implausible values, verify observers.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onMounted, ref, watch } from 'vue'
import { isReviewer, supabase } from '../lib/supabase.js'
import { aspectName } from '../lib/terrain.js'
import { avalancheText } from '../lib/report.js'
import { lang, t } from '../lib/i18n.js'
import Icon from '../components/Icon.vue'
import MediaGallery from '../components/MediaGallery.vue'
import ObservationDetail from '../components/ObservationDetail.vue'
import ReportCheck from '../components/ReportCheck.vue'
import { checkReport } from '../lib/checks.js'

const STATUSES = [
  { key: 'submitted', icon: 'inbox' },
  { key: 'published', icon: 'check' },
  { key: 'rejected', icon: 'close' },
]
const status = ref('submitted')
const rows = ref([])
const loading = ref(false)
const error = ref(null)
const notes = ref({})
const busy = ref({})
const openId = ref(null) // a published report shown in a sheet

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
  // The level the phone sent differs from the one the same check gives now (O-40: points use the sent one)
  if (o.check_level && o.check_level !== checkReport(o).level) f.push('f_level')
  if (!o.signs?.length && o.new_snow_cm == null && o.snowline_m == null && !o.surface?.length && o.wind_transport == null
      && !o.avalanches?.length && !o.no_avalanches && !o.pit && !o.assessment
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
    { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}
function mapLink(o) {
  return `https://www.openstreetmap.org/?mlat=${o.lat}&mlon=${o.lon}#map=15/${o.lat}/${o.lon}`
}
function weatherText(w) {
  if (!w) return ''
  return [[w.sky, w.precip, w.precipIntensity, w.wind].filter(Boolean).map(t).join(', '),
    w.windDir, w.airTemp != null ? `${w.airTemp} °C` : null].filter(Boolean).join(' · ')
}
</script>

<template>
  <div class="acct review">
    <h1 class="page-title">{{ t('reviewTitle') }}</h1>

    <div v-if="!isReviewer" class="empty">
      <Icon name="shield" size="36" />
      <p>{{ t('notReviewer') }}</p>
    </div>

    <template v-else>
      <div class="r-tabs r-tabs-3" role="tablist">
        <button v-for="s in STATUSES" :key="s.key" type="button" role="tab" :aria-selected="status === s.key"
          :class="{ on: status === s.key }" @click="status = s.key">
          <Icon :name="s.icon" size="16" />{{ t(`st_${s.key}`) }}
          <span v-if="status === s.key && !loading" class="tab-count">{{ rows.length }}</span>
        </button>
      </div>

      <p v-if="error" class="r-banner err"><Icon name="alert" size="16" />{{ error }}</p>
      <p v-if="loading" class="fine">…</p>
      <div v-else-if="!rows.length" class="empty">
        <Icon name="inbox" size="36" />
        <p>{{ t('nothingHere') }}</p>
      </div>

      <article v-for="o in rows" :key="o.id" class="acct-card rv-card">
        <!-- Who and what -->
        <header class="rv-head">
          <span :class="['kind', o.kind === 'pit' ? 'kind-pit' : 'kind-cond']">
            <Icon :name="o.kind === 'pit' ? 'pit' : 'snow'" size="18" />
          </span>
          <span class="acct-row-text">
            <strong>{{ o.kind === 'pit' ? t('pitTests') : t('conditions') }}
              <span class="rv-level">· {{ o.detail_level === 'detailed' ? t('detailed') : t('quick') }}</span></strong>
            <small>
              {{ o.nickname || t('noNickname') }}
              <span v-if="o.verified_observer" class="rv-verified"><Icon name="review" size="12" />{{ t('verifiedObserver') }}</span>
            </small>
          </span>
          <button v-if="status === 'published'" type="button" class="rv-open icon-btn" :aria-label="t('more')"
            @click="openId = o.id"><Icon name="chevron" size="16" /></button>
        </header>

        <!-- Where and when -->
        <div class="report-meta rv-meta">
          <span><Icon name="clock" size="12" />{{ when(o.observed_at) }}</span>
          <span class="muted">{{ t('submitted') }} {{ when(o.submitted_at) }}</span>
        </div>
        <div class="report-meta rv-meta">
          <a :href="mapLink(o)" target="_blank" rel="noopener"><Icon name="pin" size="12" />{{ o.lat.toFixed(4) }}, {{ o.lon.toFixed(4) }}</a>
          <span>{{ o.location_source === 'gps' ? `GPS ±${o.gps_accuracy_m ?? '?'} m` : t('openMap') }}</span>
          <span v-if="o.blur_location">~1 km</span>
        </div>
        <div class="report-meta rv-meta">
          <span><Icon name="elevation" size="12" />{{ o.elevation_m ?? '–' }} m</span>
          <span><Icon name="slope" size="12" />{{ o.slope_deg ?? '–' }}°</span>
          <span><Icon name="compass" size="12" />{{ aspectName(o.aspect_deg) }}</span>
          <span v-if="o.overridden?.length" class="rv-edited"><Icon name="ruler" size="12" />{{ o.overridden.join(', ') }}</span>
        </div>

        <!-- Implausible values (O-08) -->
        <div v-if="flags(o).length" class="r-banner err rv-flags">
          <Icon name="alert" size="16" />
          <span><strong>{{ t('flags') }}:</strong> {{ flags(o).map(t).join(' · ') }}</span>
        </div>

        <!-- Consistency and completeness, as the observer saw it before sending (O-39) -->
        <ReportCheck :check="checkReport(o)" compact />

        <!-- What was observed -->
        <ul class="rv-facts">
          <li v-if="o.signs?.length"><Icon name="alert" size="14" /><span>{{ t('signs') }}</span>{{ o.signs.map(t).join(', ') }}</li>
          <li v-if="o.no_avalanches"><Icon name="avalanche" size="14" /><span>{{ t('avalanchesSeen') }}</span>{{ t('none') }}</li>
          <li v-for="(a, i) in o.avalanches || []" :key="'a' + i"><Icon name="avalanche" size="14" />
            <span>{{ i === 0 ? t('avalanchesSeen') : '' }}</span>{{ avalancheText(a, t) }}</li>
          <li v-if="o.assessment"><Icon name="review" size="14" /><span>{{ t('expertOpinion') }}</span>
            {{ [o.assessment.danger && `${t('dangerLevel')} ${o.assessment.danger}`, o.assessment.stability && t(`stab_${o.assessment.stability}`),
                ...(o.assessment.problems || []).map((p) => t(`prob_${p}`))].filter(Boolean).join(' · ') }}</li>
          <li v-if="o.new_snow_cm != null"><Icon name="snow" size="14" /><span>{{ t('newSnow') }}</span>{{ o.new_snow_cm }}</li>
          <li v-if="o.snowline_m != null"><Icon name="elevation" size="14" /><span>{{ t('snowlineObs') }}</span>{{ o.snowline_m }} m</li>
          <li v-if="o.surface?.length"><Icon name="layers" size="14" /><span>{{ t('surface') }}</span>{{ o.surface.map(t).join(', ') }}</li>
          <li v-if="o.wind_transport != null"><Icon name="wind" size="14" /><span>{{ t('windTransport') }}</span>{{ o.wind_transport ? t('yes') : t('no') }}</li>
          <li v-if="weatherText(o.weather)"><Icon name="cloud" size="14" /><span>{{ t('weather') }}</span>{{ weatherText(o.weather) }}</li>
          <li v-if="o.pit"><Icon name="pit" size="14" /><span>{{ t('layers') }}</span>
            {{ o.pit.snowProfileResults?.stratProfile?.layers?.length ?? 0 }} · {{ t('hs') }} {{ o.total_depth_cm ?? '–' }}</li>
          <li v-if="o.pit?.snowProfileResults?.stbTests?.length"><Icon name="test" size="14" /><span>{{ t('tests') }}</span>
            <span class="test-label">{{ o.pit.snowProfileResults.stbTests.map((x) => x.notation).join(' · ') }}</span></li>
        </ul>

        <p v-if="o.notes" class="rv-notes">{{ o.notes }}</p>
        <MediaGallery v-if="o.media_count" :observation-id="o.id" :expected="o.media_count" />

        <p v-if="o.reviewer_note && status !== 'submitted'" class="fine rv-note"><Icon name="note" size="12" />{{ o.reviewer_note }}</p>

        <!-- Decision -->
        <div class="rv-actions">
          <template v-if="status === 'submitted'">
            <input class="r-input rv-note-input" type="text" v-model="notes[o.id]" :placeholder="t('reviewerNote')" />
            <div class="rv-buttons">
              <button class="btn-sm primary" :disabled="busy[o.id]" @click="decide(o, 'published')">
                <Icon name="check" size="16" />{{ t('publish') }}</button>
              <button class="btn-sm danger" :disabled="busy[o.id]" @click="decide(o, 'rejected')">
                <Icon name="close" size="16" />{{ t('reject') }}</button>
            </div>
          </template>
          <button v-else class="btn-sm" :disabled="busy[o.id]" @click="decide(o, 'submitted')">
            <Icon name="back" size="16" />{{ t('backToQueue') }}</button>
          <button class="rv-link" @click="setVerified(o, !o.verified_observer)">
            <Icon name="review" size="14" />{{ o.verified_observer ? t('unmarkVerified') : t('markVerified') }}</button>
        </div>
      </article>
    </template>

    <!-- A published report as the public sees it, in a sheet over the list -->
    <template v-if="openId">
      <div class="sheet-backdrop sheet-fixed" @click="openId = null"></div>
      <div class="sheet sheet-fixed obs-sheet">
        <div class="sheet-bar">
          <span class="sheet-grab"></span>
          <button class="icon-btn" :aria-label="t('close')" @click="openId = null"><Icon name="close" size="18" /></button>
        </div>
        <ObservationDetail :id="openId" />
      </div>
    </template>
  </div>
</template>
