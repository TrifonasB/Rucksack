<!-- A published report as a document to read, print or save as PDF (#/obs/:id/print, O-38).
     Paper colours on screen too; the toolbar disappears when printing.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import MediaGallery from '../components/MediaGallery.vue'
import SnowProfileChart from '../components/SnowProfileChart.vue'
import { supabase } from '../lib/supabase.js'
import { inRange, loadRanges, rangeName as rangeLabel } from '../lib/ranges.js'
import { svgToPng } from '../lib/svgpng.js'
import { aspectName } from '../lib/terrain.js'
import { lang, setLang, t } from '../lib/i18n.js'
import { avalancheText, downloadFile, exportObservation } from '../lib/report.js'
import { toCaamlXml } from '../lib/caaml.js'

const props = defineProps({ id: String })
const router = useRouter()
const o = ref(null)
const error = ref(null)

watch(() => props.id, async (id) => {
  o.value = null
  error.value = null
  const { data, error: e } = await supabase.from('published_observations').select('*').eq('id', id).maybeSingle()
  if (e) error.value = e.message
  else if (!data) error.value = t('nothingHere')
  else {
    o.value = data
    document.title = `Rucksack · ${title.value} · ${dateText(data.observed_at)}`
    try {
      const fc = await loadRanges()
      range.value = fc.features.find((f) => inRange(f, Number(data.lat), Number(data.lon))) || null
    } catch { range.value = null }
  }
}, { immediate: true })

// The mountain range the report falls in, for the header (O-28 outlines)
const range = ref(null)
const rangeName = computed(() => (range.value ? rangeLabel(range.value, lang.value) : ''))

// The snow profile as a PNG image (as SnowPilot offers), drawn from the chart's SVG
const chartBox = ref(null)
async function downloadPng() {
  const svg = chartBox.value?.querySelector('svg')
  if (!svg) return
  const blob = await svgToPng(svg, 2)
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${fileBase.value}-profile.png`
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

const title = computed(() => (o.value?.kind === 'pit' ? t('pitTests') : t('conditions')))
const r = computed(() => o.value?.pit?.snowProfileResults || {})
const siteName = computed(() => o.value?.pit?.locRef?.name || '')
const layers = computed(() => r.value.stratProfile?.layers || [])
const tests = computed(() => r.value.stbTests || [])
const temps = computed(() => r.value.tempProfile?.obs || [])

function dateText(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { weekday: 'short', day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}
const signsText = computed(() => {
  const s = o.value?.signs || []
  if (s.includes('none')) return t('none')
  return [...s.map(t), ...(o.value?.wind_transport ? [t('blowingSnow')] : [])].join(', ')
})
const weatherRows = computed(() => {
  const w = o.value?.weather || {}
  return [
    [t('sky'), w.sky && t(w.sky)],
    [t('precip'), w.precip && [t(w.precip), w.precipIntensity && t(w.precipIntensity)].filter(Boolean).join(', ')],
    [t('windSpeed'), w.wind && [t(w.wind), w.windDir && `${t('windDir').toLowerCase()} ${w.windDir}`].filter(Boolean).join(', ')],
    [t('airTemp'), w.airTemp != null && `${w.airTemp} °C`],
  ].filter((x) => x[1])
})
const opinionRows = computed(() => {
  const a = o.value?.assessment
  if (!a) return []
  return [
    [t('dangerLevel'), a.danger],
    [t('avProblems'), a.problems?.length && a.problems.map((p) => t(`prob_${p}`)).join(', ')],
    [t('stability'), a.stability && t(`stab_${a.stability}`)],
  ].filter((x) => x[1])
})
const precision = computed(() => {
  const u = o.value?.location_uncertainty_m
  if (o.value?.blur_location) return t('roundedKm')
  return u != null ? `± ${Math.round(u)} m` : ''
})
const mapLink = computed(() => o.value && `https://www.openstreetmap.org/?mlat=${o.value.lat}&mlon=${o.value.lon}#map=14/${o.value.lat}/${o.value.lon}`)
const pageLink = computed(() => o.value && `${location.origin}${location.pathname}#/obs/${o.value.id}`)

const fileBase = computed(() => `rucksack-${o.value.observed_at.slice(0, 10)}-${o.value.id.slice(0, 8)}`)
function printIt() { window.print() }
function back() { if (window.history.length > 1) router.back(); else router.push(`/obs/${props.id}`) }
</script>

<template>
  <div class="paper-wrap">
    <div class="paper-tools no-print">
      <button class="btn-sm" @click="back"><Icon name="back" size="16" />{{ t('back') }}</button>
      <div class="seg-mini" role="radiogroup" :aria-label="t('language')">
        <button :class="{ on: lang === 'el' }" @click="setLang('el')">EL</button>
        <button :class="{ on: lang === 'en' }" @click="setLang('en')">EN</button>
      </div>
      <button v-if="o" class="btn-sm primary" @click="printIt"><Icon name="download" size="16" />{{ t('printSave') }}</button>
    </div>

    <p v-if="error" class="r-banner err no-print">{{ error }}</p>
    <p v-else-if="!o" class="fine no-print">…</p>

    <article v-else class="paper">
      <header class="paper-head">
        <div>
          <p class="paper-kicker">Rucksack · {{ t('fieldReport') }}</p>
          <h1>{{ title }}</h1>
          <p class="paper-sub">{{ dateText(o.observed_at) }}</p>
        </div>
        <div class="paper-who">
          <strong>{{ o.nickname || t('noNickname') }}</strong>
          <span v-if="o.verified_observer">{{ t('verifiedObserver') }}</span>
        </div>
      </header>

      <!-- Site and conditions at a glance, as snow-profile sheets have them (avalanche.report, SnowPilot) -->
      <section class="meta-grid">
        <div><span>{{ rangeName || t('where') }}</span>
          <b v-if="siteName">{{ siteName }}</b>
          <b>{{ Number(o.lat).toFixed(o.blur_location ? 2 : 5) }}, {{ Number(o.lon).toFixed(o.blur_location ? 2 : 5) }}</b>
          <small v-if="precision">{{ precision }}</small>
          <a class="no-print-link" :href="mapLink" target="_blank" rel="noopener">OpenStreetMap</a></div>
        <div><span>{{ t('elev') }}</span><b>{{ o.elevation_m != null ? `${Math.round(o.elevation_m)} m` : '–' }}</b></div>
        <div><span>{{ t('aspectPick') }}</span><b>{{ aspectName(o.aspect_deg) }}</b></div>
        <div><span>{{ t('slopeLabel') }}</span><b>{{ o.slope_deg != null ? `${Math.round(o.slope_deg)}°` : '–' }}</b></div>
        <div v-if="o.pit"><span>HS</span><b>{{ o.total_depth_cm != null ? `${o.total_depth_cm} cm` : '–' }}</b></div>
        <div v-for="w in weatherRows" :key="w[0]"><span>{{ w[0] }}</span><b>{{ w[1] }}</b></div>
        <div v-if="o.assessment?.stability"><span>{{ t('stability') }}</span><b>{{ t(`stab_${o.assessment.stability}`) }}</b></div>
        <div v-if="o.assessment?.danger"><span>{{ t('dangerLevel') }}</span><b>{{ o.assessment.danger }}</b></div>
      </section>

      <section>
        <h2>{{ t('observed') }}</h2>
        <table class="kv">
          <tbody>
            <tr v-if="signsText"><th>{{ t('signs') }}</th><td>{{ signsText }}</td></tr>
            <tr v-if="o.new_snow_cm != null"><th>{{ t('newSnow') }}</th><td>{{ o.new_snow_cm }}</td></tr>
            <tr v-if="o.surface?.length"><th>{{ t('surface') }}</th><td>{{ o.surface.map(t).join(', ') }}</td></tr>
            <tr v-if="o.penetration && (o.penetration.foot_cm != null || o.penetration.ski_cm != null)"><th>{{ t('penetration') }}</th>
              <td>{{ [o.penetration.foot_cm != null && `${t('foot')} ${o.penetration.foot_cm}`, o.penetration.ski_cm != null && `${t('ski')} ${o.penetration.ski_cm}`].filter(Boolean).join(' · ') }}</td></tr>
            <tr v-if="o.no_avalanches"><th>{{ t('avalanchesSeen') }}</th><td>{{ t('none') }}</td></tr>
            <tr v-for="(a, i) in o.avalanches || []" :key="'a' + i"><th>{{ i === 0 ? t('avalanchesSeen') : '' }}</th><td>{{ avalancheText(a, t) }}</td></tr>
          </tbody>
        </table>
        <p v-if="!signsText && o.new_snow_cm == null && !o.surface?.length && !o.avalanches?.length && !o.no_avalanches && !o.penetration"
          class="muted">–</p>
      </section>

      <section v-if="o.pit" class="paper-pit">
        <h2>{{ t('snowProfile') }}<span v-if="siteName || rangeName" class="muted"> · {{ [siteName, rangeName].filter(Boolean).join(', ') }}</span></h2>
        <div ref="chartBox">
          <SnowProfileChart v-if="layers.length" :layers="layers" :tests="tests" :temps="temps" :hs="o.total_depth_cm" />
        </div>
        <p v-if="!layers.length" class="muted">{{ t('noLayers') }}</p>
        <template v-if="tests.length">
          <h3>{{ t('tests') }}</h3>
          <ul class="paper-list"><li v-for="(x, i) in tests" :key="i" class="test-label">{{ x.notation }}</li></ul>
        </template>
        <p v-if="layers.some((l) => l.rucksackMarks?.length)" class="muted">
          {{ t('marksNote') }} {{ layers.filter((l) => l.rucksackMarks?.length).map((l) => `${l.depthTop}–${l.depthTop + l.thickness} cm: ${l.rucksackMarks.map((m) => t(`m_${m}`)).join(', ')}`).join(' · ') }}</p>
      </section>

      <section v-if="opinionRows.length">
        <h2>{{ t('expertOpinion') }}</h2>
        <table class="kv"><tbody><tr v-for="w in opinionRows" :key="w[0]"><th>{{ w[0] }}</th><td>{{ w[1] }}</td></tr></tbody></table>
        <p class="muted">{{ t('opinionNote') }}</p>
      </section>

      <section v-if="o.notes">
        <h2>{{ t('notes') }}</h2>
        <p class="paper-notes">{{ o.notes }}</p>
      </section>

      <section v-if="o.media_count" class="paper-media">
        <h2>{{ t('media') }}</h2>
        <MediaGallery :observation-id="o.id" :expected="o.media_count" />
      </section>

      <footer class="paper-foot">
        <p>{{ t('unverified') }} {{ t('printLicence') }}</p>
        <p class="muted">{{ pageLink }} · {{ t('printedOn') }} {{ dateText(new Date().toISOString()) }}</p>
      </footer>
    </article>

    <div v-if="o" class="paper-tools no-print">
      <button class="btn-sm" @click="downloadFile(`${fileBase}.json`, JSON.stringify(exportObservation(o), null, 2), 'application/json')">
        <Icon name="download" size="16" />{{ t('downloadJson') }}</button>
      <button v-if="o.pit" class="btn-sm" @click="downloadFile(`${fileBase}.caaml`, toCaamlXml(o), 'application/xml')">
        <Icon name="download" size="16" />{{ t('downloadCaaml') }}</button>
      <button v-if="o.pit && layers.length" class="btn-sm" @click="downloadPng">
        <Icon name="download" size="16" />{{ t('downloadPng') }}</button>
    </div>
  </div>
</template>

<style scoped>
.paper-wrap { min-height: 100vh; background: #e9edf1; padding: 12px 12px 32px; }
.paper-tools { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
  max-width: 820px; margin: 0 auto 12px; }
/* Paper colours, also for the shared components inside (PitProfile reads these variables) */
.paper {
  --bg: #fff; --panel: #f3f5f7; --text: #15202b; --muted: #5b6b7a; --line: #c9d2da; --accent: #d89b00; --danger: #c62828;
  max-width: 820px; margin: 0 auto; background: #fff; color: #15202b; padding: 28px 32px;
  border-radius: 6px; box-shadow: 0 1px 6px rgba(0, 0, 0, .15); font-size: 14px; line-height: 1.45;
}
.paper a { color: #0b5cad; }
.paper-head { display: flex; justify-content: space-between; gap: 16px; border-bottom: 2px solid #15202b; padding-bottom: 10px; margin-bottom: 14px; }
.paper-kicker { margin: 0; font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: #5b6b7a; }
.paper h1 { margin: 2px 0; font-size: 24px; }
.paper-sub { margin: 0; color: #5b6b7a; }
.paper-who { text-align: right; display: flex; flex-direction: column; gap: 2px; font-size: 13px; }
.paper-who span { color: #5b6b7a; }
.paper h2 { font-size: 15px; margin: 18px 0 6px; padding-bottom: 3px; border-bottom: 1px solid #c9d2da; }
.paper h3 { font-size: 14px; margin: 12px 0 4px; }
.meta-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px 16px;
  padding: 10px 12px; border: 1px solid #c9d2da; border-radius: 4px; background: #f7f9fa; }
.meta-grid div { display: flex; flex-direction: column; min-width: 0; }
.meta-grid span { font-size: 11px; text-transform: uppercase; letter-spacing: .04em; color: #5b6b7a; }
.meta-grid b { font-weight: 600; }
.meta-grid small { color: #5b6b7a; }
.kv { border-collapse: collapse; width: 100%; }
.kv th { text-align: left; font-weight: 600; width: 34%; padding: 3px 10px 3px 0; vertical-align: top; color: #33414e; }
.kv td { padding: 3px 0; }
.grid { border-collapse: collapse; width: 100%; font-size: 13px; }
.grid th, .grid td { border: 1px solid #c9d2da; padding: 3px 6px; text-align: left; }
.grid th { background: #f3f5f7; }
.paper-list { margin: 0; padding-left: 18px; }
.paper-notes { white-space: pre-wrap; }
.muted { color: #5b6b7a; }
.paper-foot { margin-top: 22px; padding-top: 8px; border-top: 1px solid #c9d2da; font-size: 12px; }
.paper-foot p { margin: 2px 0; }
.paper-pit, .paper-media { break-inside: avoid; }

@media print {
  .no-print { display: none !important; }
  .paper-wrap { background: #fff; padding: 0; min-height: 0; }
  .paper { box-shadow: none; border-radius: 0; padding: 0; max-width: none; }
  .paper a { color: inherit; text-decoration: none; }
  .no-print-link { display: none; }
  .meta-grid { background: none; }
}
</style>
