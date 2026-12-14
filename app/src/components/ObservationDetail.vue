<!-- A published observation in full: shown in a sheet over the map or the review list, and on its own
     page for direct links (#/obs/:id). Pass `obs` when the row is already loaded, else `id`.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref, watch } from 'vue'
import LocationMap from './LocationMap.vue'
import MediaGallery from './MediaGallery.vue'
import Icon from './Icon.vue'
import { supabase } from '../lib/supabase.js'
import PitProfile from './PitProfile.vue'
import { aspectName } from '../lib/terrain.js'
import { lang, t } from '../lib/i18n.js'
import { avalancheText, downloadFile, exportObservation } from '../lib/report.js'
import { toCaamlXml } from '../lib/caaml.js'
import { shortNotation, testSets } from '../lib/pit.js'

const props = defineProps({ id: String, obs: Object, showMap: Boolean })
const o = ref(props.obs || null)
const error = ref(null)

async function load(id) {
  if (props.obs && props.obs.id === id) { o.value = props.obs; return }
  o.value = null
  const { data, error: e } = await supabase.from('published_observations').select('*').eq('id', id).maybeSingle()
  if (e) error.value = e.message
  else if (!data) error.value = t('nothingHere')
  else o.value = data
}
watch(() => props.obs?.id ?? props.id, (id) => { if (id) load(id) }, { immediate: true })

const mapDraft = computed(() => o.value && ({
  location: { lat: Number(o.value.lat), lon: Number(o.value.lon), source: 'map', accuracy: null },
  auto: { elevation_m: o.value.elevation_m }, override: {},
}))
const layers = computed(() => o.value?.pit?.snowProfileResults?.stratProfile?.layers || [])
const tests = computed(() => o.value?.pit?.snowProfileResults?.stbTests || [])
const temps = computed(() => o.value?.pit?.snowProfileResults?.tempProfile?.obs || [])
const signs = computed(() => o.value?.signs || []) // ['none'] = looked and saw none (O-33)
const opinion = computed(() => {
  const a = o.value?.assessment
  if (!a) return ''
  return [a.danger && `${t('dangerLevel')} ${a.danger}`, a.stability && t(`stab_${a.stability}`),
    a.problems?.length && a.problems.map((p) => t(`prob_${p}`)).join(', ')].filter(Boolean).join(' · ')
})

// Downloads (O-38): the report in the Rucksack export format; a pit also as CAAML v6 XML
const fileBase = computed(() => `rucksack-${o.value.observed_at.slice(0, 10)}-${o.value.id.slice(0, 8)}`)
function downloadJson() {
  downloadFile(`${fileBase.value}.json`, JSON.stringify(exportObservation(o.value), null, 2), 'application/json')
}
function downloadCaaml() {
  downloadFile(`${fileBase.value}.caaml`, toCaamlXml(o.value), 'application/xml')
}

function when(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}
function weatherText(w) {
  if (!w) return ''
  return [[w.sky, w.precip, w.precipIntensity, w.wind].filter(Boolean).map(t).join(', '),
    w.windDir, w.airTemp != null ? `${w.airTemp} °C` : null].filter(Boolean).join(' · ')
}
</script>

<template>
  <p v-if="error" class="r-banner err"><Icon name="alert" size="16" />{{ error }}</p>
  <p v-else-if="!o" class="fine">…</p>
  <div v-else class="obs">
    <header class="rv-head">
      <span :class="['kind', o.kind === 'pit' ? 'kind-pit' : 'kind-cond']">
        <Icon :name="o.kind === 'pit' ? 'pit' : 'snow'" size="18" />
      </span>
      <span class="acct-row-text">
        <strong>{{ o.kind === 'pit' ? t('pitTests') : t('conditions') }}</strong>
        <small>
          <router-link v-if="o.nickname" :to="`/observer/${encodeURIComponent(o.nickname)}`">{{ o.nickname }}</router-link>
          <template v-else>{{ t('noNickname') }}</template>
          <span v-if="o.verified_observer" class="rv-verified"><Icon name="review" size="12" />{{ t('verifiedObserver') }}</span>
        </small>
      </span>
    </header>

    <div class="report-meta rv-meta">
      <span><Icon name="clock" size="12" />{{ when(o.observed_at) }}</span>
      <span v-if="o.blur_location">~1 km</span>
    </div>
    <div class="report-meta rv-meta">
      <span><Icon name="elevation" size="12" />{{ o.elevation_m ?? '–' }} m</span>
      <span><Icon name="slope" size="12" />{{ o.slope_deg ?? '–' }}°</span>
      <span><Icon name="compass" size="12" />{{ aspectName(o.aspect_deg) }}</span>
    </div>

    <LocationMap v-if="showMap" :draft="mapDraft" readonly />

    <ul class="rv-facts">
      <li v-if="signs.length"><Icon name="alert" size="14" /><span>{{ t('signs') }}</span>{{ signs.map(t).join(', ') }}</li>
      <li v-if="o.wind_transport"><Icon name="wind" size="14" /><span>{{ t('blowingSnow') }}</span>{{ t('yes') }}</li>
      <li v-if="o.new_snow_cm != null"><Icon name="snow" size="14" /><span>{{ t('newSnow') }}</span>{{ o.new_snow_cm }}</li>
      <li v-if="o.surface?.length"><Icon name="layers" size="14" /><span>{{ t('surface') }}</span>{{ o.surface.map(t).join(', ') }}</li>
      <li v-if="weatherText(o.weather)"><Icon name="cloud" size="14" /><span>{{ t('weather') }}</span>{{ weatherText(o.weather) }}</li>
      <li v-if="o.penetration && (o.penetration.foot_cm != null || o.penetration.ski_cm != null)"><Icon name="boot" size="14" />
        <span>{{ t('penetration') }}</span>
        {{ [o.penetration.foot_cm != null && `${t('foot')} ${o.penetration.foot_cm}`, o.penetration.ski_cm != null && `${t('ski')} ${o.penetration.ski_cm}`].filter(Boolean).join(' · ') }}</li>
      <li v-if="o.no_avalanches"><Icon name="avalanche" size="14" /><span>{{ t('avalanchesSeen') }}</span>{{ t('none') }}</li>
      <li v-for="(a, i) in o.avalanches || []" :key="'a' + i"><Icon name="avalanche" size="14" />
        <span>{{ i === 0 ? t('avalanchesSeen') : '' }}</span>{{ avalancheText(a, t) }}</li>
      <li v-if="opinion"><Icon name="review" size="14" /><span>{{ t('expertOpinion') }}</span>{{ opinion }}</li>
    </ul>

    <template v-if="o.pit">
      <h2 class="obs-h"><Icon name="pit" size="16" />{{ t('layers') }}
        <small v-if="o.total_depth_cm" class="muted">· {{ t('hs') }} {{ o.total_depth_cm }} cm</small></h2>
      <PitProfile v-if="layers.length" :layers="layers" :tests="tests" :hs="o.total_depth_cm" />
      <table class="pit-table">
        <tbody>
          <tr v-for="(l, i) in layers" :key="i">
            <td>{{ l.depthTop }}–{{ l.depthTop + l.thickness }} cm</td>
            <td><strong>{{ l.hardness ?? '' }}</strong></td>
            <td>{{ [l.grainFormPrimary, l.grainFormSecondary].filter(Boolean).join('/') }}{{ l.grainSize ? ` ${l.grainSize.avg}${l.grainSize.avgMax != null && l.grainSize.avgMax !== l.grainSize.avg ? `–${l.grainSize.avgMax}` : ''} mm` : '' }}</td>
            <td>{{ (l.rucksackMarks || []).map((m) => t(`m_${m}`)).join(', ') }}</td>
          </tr>
        </tbody>
      </table>
      <template v-if="tests.length">
        <h2 class="obs-h"><Icon name="test" size="16" />{{ t('tests') }}</h2>
        <p v-for="g in testSets(tests)" :key="g.n" class="test-label">{{ g.n }}. {{ g.type }}: {{ g.results.map(shortNotation).join(', ') }}</p>
      </template>
      <template v-if="temps.length">
        <h2 class="obs-h"><Icon name="thermo" size="16" />{{ t('temps') }}</h2>
        <p class="fine">{{ temps.map((x) => `${x.depth} cm: ${x.snowTemp} °C`).join(' · ') }}</p>
      </template>
    </template>

    <p v-if="o.notes" class="rv-notes">{{ o.notes }}</p>
    <MediaGallery v-if="o.media_count" :observation-id="o.id" :expected="o.media_count" />
    <div class="r-dl">
      <router-link :to="`/obs/${o.id}/print`" class="btn-sm primary"><Icon name="note" size="16" />{{ t('openReport') }}</router-link>
      <button type="button" class="btn-sm" @click="downloadJson"><Icon name="download" size="16" />{{ t('downloadJson') }}</button>
      <button v-if="o.pit" type="button" class="btn-sm" @click="downloadCaaml"><Icon name="download" size="16" />{{ t('downloadCaaml') }}</button>
    </div>
    <p class="fine">{{ t('unverified') }} · CC BY 4.0</p>
  </div>
</template>
