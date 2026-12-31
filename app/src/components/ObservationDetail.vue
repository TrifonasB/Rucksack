<!-- A published observation in full: shown in a sheet over the map or the review list, and on its own
     page for direct links (#/obs/:id). Pass `obs` when the row is already loaded, else `id`.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref, watch } from 'vue'
import LocationMap from './LocationMap.vue'
import MediaGallery from './MediaGallery.vue'
import Icon from './Icon.vue'
import { session, supabase } from '../lib/supabase.js'
import PitProfile from './PitProfile.vue'
import ProfileCompare from './ProfileCompare.vue'
import ChartZoom from './ChartZoom.vue'
import { compareLayers, modelDay, modelPointFor, slopeFor } from '../lib/modelMatch.js'
import { aspectName } from '../lib/terrain.js'
import { lang, t } from '../lib/i18n.js'
import { avalancheText, usesForecast } from '../lib/report.js'
import ExportMenu from './ExportMenu.vue'
import ShareButton from './ShareButton.vue'
import { shortNotation, testSets } from '../lib/pit.js'
import { signsLevel } from '../lib/signs.js'
import WarnMark from './WarnMark.vue'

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
// The pit's level of signs of instability (lib/signs.js)
const level = computed(() => (o.value?.pit ? signsLevel({ tests: tests.value, layers: layers.value, seen: signs.value }) : null))
const opinion = computed(() => {
  const a = o.value?.assessment
  if (!a) return ''
  return [a.danger && `${t('dangerLevel')} ${a.danger}`, a.stability && t(`stab_${a.stability}`),
    a.problems?.length && a.problems.map((p) => t(`prob_${p}`)).join(', ')].filter(Boolean).join(' · ')
})

// The model at this spot (lib/modelMatch.js): signed-in users only, as the model's tables
const cmpPoint = ref(null)
const cmpDay = ref(null)
watch([() => o.value?.id, session], async () => {
  cmpPoint.value = cmpDay.value = null
  if (!o.value?.pit || !session.value) return
  const p = await modelPointFor(o.value).catch(() => null)
  if (!p) return
  cmpPoint.value = p
  cmpDay.value = await modelDay(p.range.properties.id, p.day)
}, { immediate: true })
const cmpSlope = computed(() => {
  const p = cmpPoint.value, d = cmpDay.value
  if (!p || !d || p.elevation == null || !p.aspect) return null
  const s = slopeFor(d, p)
  return s?.layers?.length ? s : null
})
const cmpMissing = computed(() => {
  const p = cmpPoint.value
  if (!p) return ''
  if (p.elevation == null || !p.aspect) return t('cmpNeedsSpot')
  if (!cmpDay.value) return t('cmpNoRun')
  return t('mspNoSnow')
})
const cmp = computed(() => (cmpSlope.value ? compareLayers(layers.value, cmpSlope.value.layers, o.value.total_depth_cm) : null))

const shareUrl = computed(() => o.value && `${location.origin}${location.pathname}#/obs/${o.value.id}`)

function when(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}
// Values the observer left as the forecast filled them are marked "(forecast)" (O-42)
function weatherText(w) {
  if (!w) return ''
  const fc = (k, text) => (text && w.fromForecast?.includes(k) ? `${text} (${t('fcTag')})` : text)
  return [[fc('sky', w.sky && t(w.sky)), fc('precip', w.precip && t(w.precip)), w.precipIntensity && t(w.precipIntensity),
    fc('wind', w.wind && t(w.wind))].filter(Boolean).join(', '),
  fc('windDir', w.windDir), fc('airTemp', w.airTemp != null ? `${w.airTemp} °C` : null),
  fc('snowLine', w.snowLine != null ? `${t('snowLineShort')} ${w.snowLine} m` : null)].filter(Boolean).join(' · ')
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
      <!-- The place name (O-43); older snow profiles have it only in their CAAML -->
      <span v-if="o.site_name || o.pit?.locRef?.name"><Icon name="tag" size="12" />{{ o.site_name || o.pit.locRef.name }}</span>
      <span v-if="o.blur_location">~1 km</span>
    </div>
    <div class="report-meta rv-meta">
      <span v-if="o.elevation_m != null"><Icon name="elevation" size="12" />{{ o.elevation_m }} m</span>
      <span v-if="o.slope_deg != null"><Icon name="slope" size="12" />{{ o.slope_deg }}°</span>
      <span v-if="o.aspect_deg != null"><Icon name="compass" size="12" />{{ aspectName(o.aspect_deg) }}</span>
    </div>

    <LocationMap v-if="showMap" :draft="mapDraft" readonly />

    <ul class="rv-facts">
      <li v-if="signs.length"><Icon name="alert" size="14" /><span>{{ t('signs') }}</span>{{ signs.map(t).join(', ') }}</li>
      <li v-if="o.wind_transport"><Icon name="wind" size="14" /><span>{{ t('blowingSnow') }}</span>{{ t('yes') }}</li>
      <li v-if="o.new_snow_cm != null"><Icon name="snow" size="14" /><span>{{ t('newSnow') }}</span>{{ o.new_snow_cm }}</li>
      <li v-if="o.snowline_m != null"><Icon name="elevation" size="14" /><span>{{ t('snowlineObs') }}</span>{{ o.snowline_m }} m</li>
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
      <!-- Only the parts that were reported get a heading -->
      <template v-if="layers.length">
        <h2 class="obs-h"><Icon name="pit" size="16" />{{ t('layers') }}
          <small v-if="o.total_depth_cm" class="muted">· {{ t('hs') }} {{ o.total_depth_cm }} cm</small>
          <small v-else-if="o.pit.snowProfileResults?.rucksackDeepSnow" class="muted">· {{ t('hs') }} > 200 cm</small></h2>
        <ChartZoom :title="t('layers')"><PitProfile :layers="layers" :tests="tests" :temps="temps" :hs="o.total_depth_cm" /></ChartZoom>
      </template>
      <p v-else-if="o.total_depth_cm" class="fine">{{ t('hs') }} {{ o.total_depth_cm }} cm</p>
      <template v-if="tests.length">
        <h2 class="obs-h"><Icon name="test" size="16" />{{ t('tests') }}</h2>
        <p v-for="g in testSets(tests)" :key="g.n" class="test-label">{{ g.n }}. {{ g.type }}: {{ g.results.map(shortNotation).join(', ') }}</p>
      </template>
      <p v-if="level" class="obs-level"><WarnMark v-if="level !== 'none'" :level="level === 'few' ? 1 : 2" size="16" />
        {{ t('lvlHead') }}: <b>{{ t(`lvl_${level}`) }}</b></p>
      <!-- With layers the temperatures are drawn in the chart; without, listed -->
      <template v-if="temps.length && !layers.length">
        <h2 class="obs-h"><Icon name="thermo" size="16" />{{ t('temps') }}</h2>
        <p class="fine">{{ temps.map((x) => `${x.depth} cm: ${x.snowTemp} °C`).join(' · ') }}</p>
      </template>
      <!-- The model at this spot (mock-up 3.4): signed-in testers, pits in a model range -->
      <template v-if="cmpPoint && layers.length">
        <h2 class="obs-h"><Icon name="layers" size="16" />{{ t('cmpHead') }}</h2>
        <template v-if="cmpSlope">
          <p class="fine">{{ t('cmpWhat') }} {{ cmpSlope.height_m }} m · {{ cmpSlope.aspect }} · 30° · {{ t('cmpSameDay') }}</p>
          <ChartZoom :title="t('cmpHead')"><ProfileCompare :pit="layers" :model="cmpSlope.layers" :pit-hs="o.total_depth_cm" :model-hs="cmpSlope.hs" :cmp="cmp" /></ChartZoom>
          <p class="fine"><span class="cmp-key agree"></span>{{ t('cmpAgree') }} {{ cmp.agree }} ·
            <span class="cmp-key partly"></span>{{ t('cmpPartly') }} {{ cmp.partly }} · ✕ {{ t('cmpNot') }} {{ cmp.not }}<template
              v-if="cmp.onlyModel.length"> · {{ t('cmpOnlyModel') }} {{ cmp.onlyModel.length }}</template></p>
          <router-link :to="`/snowpack/${cmpPoint.range.properties.id}`" class="fine">{{ t('expectedSnowpack') }} →</router-link>
        </template>
        <p v-else class="fine">{{ cmpMissing }}</p>
      </template>
    </template>

    <p v-if="o.notes" class="rv-notes">{{ o.notes }}</p>
    <MediaGallery v-if="o.media_count" :observation-id="o.id" :expected="o.media_count" />
    <div class="r-dl">
      <router-link :to="`/obs/${o.id}/print`" class="btn-sm primary"><Icon name="note" size="16" />{{ t('openReport') }}</router-link>
      <ExportMenu :o="o" up />
      <ShareButton :url="shareUrl" :title="o.kind === 'pit' ? t('pitTests') : t('conditions')" />
    </div>
    <p class="fine">{{ t('unverified') }} · CC BY 4.0</p>
    <!-- Credit for data from other services (O-43) -->
    <p class="fine">{{ t('creditElev') }}<template v-if="usesForecast(o)"> · {{ t('creditWeather') }}</template> · CC BY 4.0</p>
  </div>
</template>
