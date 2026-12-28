<!-- A published report as a document to read, print or save as PDF (#/obs/:id/print, O-38).
     Paper colours on screen too; the toolbar disappears when printing.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import MediaGallery from '../components/MediaGallery.vue'
import QrCode from '../components/QrCode.vue'
import SimpleProfile from '../components/SimpleProfile.vue'
import SnowProfileChart from '../components/SnowProfileChart.vue'
import { shortNotation, testSets } from '../lib/pit.js'
import { waterEquivalent } from '../lib/profile.js'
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
    format.value = fullSheet.value ? 'full' : 'simple'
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
const sets = computed(() => testSets(tests.value))
const water = computed(() => waterEquivalent(layers.value))
// Two formats: the full sheet (dense, as avalanche services print profiles) and the simple one
// (each value that was given, as a tile or a small chart). A pit with more than a quick look
// (grain sizes, densities or a temperature profile) opens as the full sheet.
const format = ref('full')
const fullSheet = computed(() => layers.value.some((l) => l.grainSize?.avg != null || l.density != null)
  || temps.value.length >= 2)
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
// Simple format: one tile per value given, unknowns left out. Form labels carry their unit in
// brackets ("New snow, last 24 h (cm)"); the tile shows the unit with the value instead.
const lab = (k) => t(k).replace(/\s*\([^)]*\)$/, '')
const tiles = computed(() => {
  const x = o.value
  if (!x) return []
  const w = x.weather || {}, p = x.penetration || {}, a = x.assessment || {}
  return [
    ['HS', x.pit && x.total_depth_cm != null && `${x.total_depth_cm} cm`],
    [lab('newSnow'), x.new_snow_cm != null && `${x.new_snow_cm} cm`],
    [`${lab('penetration')} · ${t('foot')}`, p.foot_cm != null && `${p.foot_cm} cm`],
    [`${lab('penetration')} · ${t('ski')}`, p.ski_cm != null && `${p.ski_cm} cm`],
    [t('swe'), water.value && `${water.value.swe} mm`],
    [t('meanDensity'), water.value && `${water.value.density} kg/m³`],
    [lab('airTemp'), w.airTemp != null && `${w.airTemp} °C`],
    [t('sky'), w.sky && t(w.sky)],
    [t('precip'), w.precip && [t(w.precip), w.precipIntensity && t(w.precipIntensity)].filter(Boolean).join(', ')],
    [t('windSpeed'), w.wind && [t(w.wind), w.windDir].filter(Boolean).join(' · ')],
    [t('dangerLevel'), a.danger],
    [t('stability'), a.stability && t(`stab_${a.stability}`)],
  ].filter((r) => r[1])
})
const chipRows = computed(() => {
  const x = o.value
  if (!x) return []
  return [
    [t('signs'), signsText.value && signsText.value.split(', ')],
    [t('surface'), x.surface?.length && x.surface.map(t)],
    [t('avProblems'), x.assessment?.problems?.length && x.assessment.problems.map((p) => t(`prob_${p}`))],
  ].filter((r) => r[1])
})
const placeLine = computed(() => {
  const x = o.value
  return [[siteName.value, rangeName.value].filter(Boolean).join(', '),
    x.elevation_m != null && `${Math.round(x.elevation_m)} m`,
    [x.aspect_deg != null && aspectName(x.aspect_deg), x.slope_deg != null && `${Math.round(x.slope_deg)}°`].filter(Boolean).join(' '),
  ].filter(Boolean).join(' · ')
})

const precision = computed(() => {
  const u = o.value?.location_uncertainty_m
  if (o.value?.blur_location) return t('roundedKm')
  return u != null ? `± ${Math.round(u)} m` : ''
})
const mapLink = computed(() => o.value && `https://www.openstreetmap.org/?mlat=${o.value.lat}&mlon=${o.value.lon}#map=14/${o.value.lat}/${o.value.lon}`)
const pageLink = computed(() => o.value && `${location.origin}${location.pathname}#/obs/${o.value.id}`)

const REPO = 'https://github.com/TrifonasB/Rucksack'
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
      <div v-if="o" class="seg-mini" role="radiogroup" :aria-label="t('reportFormat')">
        <button :class="{ on: format === 'full' }" @click="format = 'full'">{{ t('fmtFull') }}</button>
        <button :class="{ on: format === 'simple' }" @click="format = 'simple'">{{ t('fmtSimple') }}</button>
      </div>
      <button v-if="o" class="btn-sm primary" @click="printIt"><Icon name="download" size="16" />{{ t('printSave') }}</button>
    </div>

    <p v-if="error" class="r-banner err no-print">{{ error }}</p>
    <p v-else-if="!o" class="fine no-print">…</p>

    <article v-else class="paper">
      <header class="paper-head">
        <div>
          <p class="paper-kicker">Rucksack · {{ t('fieldReport') }}</p>
          <h1>{{ o.pit && (siteName || rangeName) ? `${t('snowProfileOf')}: ${siteName || rangeName}` : title }}</h1>
        </div>
      </header>

      <!-- Simple format: a line of who, when and where, then tiles, chips and small charts -->
      <template v-if="format === 'simple'">
        <p class="simple-meta">
          <router-link v-if="o.nickname" :to="`/observer/${encodeURIComponent(o.nickname)}`">{{ o.nickname }}</router-link>
          <template v-else>{{ t('noNickname') }}</template><template v-if="o.verified_observer"> ✓</template>
          · {{ dateText(o.observed_at) }}<template v-if="placeLine"> · {{ placeLine }}</template>
        </p>
        <div v-if="tiles.length" class="tiles">
          <div v-for="x in tiles" :key="x[0]" class="tile"><span>{{ x[0] }}</span><b>{{ x[1] }}</b></div>
        </div>
        <dl v-if="chipRows.length || o.avalanches?.length || o.no_avalanches" class="chip-rows">
          <template v-for="c in chipRows" :key="c[0]"><dt>{{ c[0] }}</dt><dd><span v-for="v in c[1]" :key="v" class="chip">{{ v }}</span></dd></template>
          <template v-if="o.avalanches?.length || o.no_avalanches"><dt>{{ t('avalanchesSeen') }}</dt>
            <dd><span v-if="o.no_avalanches" class="chip">{{ t('none') }}</span>
              <span v-for="(a, i) in o.avalanches || []" :key="i" class="chip">{{ avalancheText(a, t) }}</span></dd></template>
        </dl>
        <section v-if="o.pit && layers.length" class="paper-pit">
          <div ref="chartBox"><SimpleProfile :layers="layers" :tests="tests" :temps="temps" :hs="o.total_depth_cm" /></div>
          <p v-if="tests.length" class="test-line">
            <span v-for="g in sets" :key="g.n"><b>{{ g.n }}. {{ g.type }}</b> {{ g.results.map(shortNotation).join(', ') }}</span></p>
        </section>
      </template>

      <template v-else>
      <!-- Header block in three columns, as the avalanche services' profile sheets have it:
           who and when · where · snow and weather -->
      <section class="meta-cols">
        <dl>
          <dt>{{ t('observer') }}</dt><dd><router-link v-if="o.nickname" :to="`/observer/${encodeURIComponent(o.nickname)}`">{{ o.nickname }}</router-link><template v-else>{{ t('noNickname') }}</template><template v-if="o.verified_observer"> · {{ t('verifiedObserver') }}</template></dd>
          <dt>{{ t('observedAt') }}</dt><dd>{{ dateText(o.observed_at) }}</dd>
          <template v-if="o.assessment?.stability"><dt>{{ t('stability') }}</dt><dd>{{ t(`stab_${o.assessment.stability}`) }}</dd></template>
          <template v-if="o.assessment?.danger"><dt>{{ t('dangerLevel') }}</dt><dd>{{ o.assessment.danger }}</dd></template>
        </dl>
        <dl>
          <template v-if="siteName"><dt>{{ t('placeLabel') }}</dt><dd>{{ siteName }}</dd></template>
          <template v-if="rangeName"><dt>{{ t('rangeLabel') }}</dt><dd>{{ rangeName }}</dd></template>
          <dt>{{ t('latLon') }}</dt><dd>{{ Number(o.lat).toFixed(o.blur_location ? 2 : 5) }}° / {{ Number(o.lon).toFixed(o.blur_location ? 2 : 5) }}°
            <small v-if="precision">({{ precision }})</small>
            <a class="no-print-link" :href="mapLink" target="_blank" rel="noopener">OSM</a></dd>
          <dt>{{ t('elev') }}</dt><dd>{{ o.elevation_m != null ? `${Math.round(o.elevation_m)} m` : '–' }}</dd>
          <dt>{{ t('aspectPick') }} · {{ t('slopeLabel') }}</dt><dd>{{ aspectName(o.aspect_deg) }} · {{ o.slope_deg != null ? `${Math.round(o.slope_deg)}°` : '–' }}</dd>
        </dl>
        <dl>
          <template v-if="o.pit"><dt>HS</dt><dd>{{ o.total_depth_cm != null ? `${o.total_depth_cm} cm` : '–' }}</dd></template>
          <template v-if="water"><dt>{{ t('swe') }}</dt><dd>{{ water.swe }} mm · Ø ρ {{ water.density }} kg/m³</dd></template>
          <template v-for="w in weatherRows" :key="w[0]"><dt>{{ w[0] }}</dt><dd>{{ w[1] }}</dd></template>
        </dl>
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
        <h2>{{ t('snowProfile') }}</h2>
        <div ref="chartBox">
          <SnowProfileChart v-if="layers.length" :layers="layers" :tests="tests" :temps="temps" :hs="o.total_depth_cm" />
        </div>
        <p v-if="!layers.length" class="muted">{{ t('noLayers') }}</p>
        <p v-if="tests.length" class="test-line">
          <span v-for="g in sets" :key="g.n"><b>{{ g.n }}. {{ g.type }}</b> {{ g.results.map(shortNotation).join(', ') }}</span></p>
      </section>

      <section v-if="opinionRows.length">
        <h2>{{ t('expertOpinion') }}</h2>
        <table class="kv"><tbody><tr v-for="w in opinionRows" :key="w[0]"><th>{{ w[0] }}</th><td>{{ w[1] }}</td></tr></tbody></table>
      </section>
      </template>

      <section v-if="o.notes">
        <h2>{{ t('notes') }}</h2>
        <p class="paper-notes">{{ o.notes }}</p>
      </section>

      <section v-if="o.media_count" class="paper-media">
        <h2>{{ t('media') }}</h2>
        <MediaGallery :observation-id="o.id" :expected="o.media_count" />
      </section>

      <!-- Credits as two codes: this report online, and the open-source project -->
      <footer class="paper-foot">
        <figure><QrCode :text="pageLink" /><figcaption>{{ t('qrReport') }}</figcaption></figure>
        <figure><QrCode :text="REPO" /><figcaption>Rucksack</figcaption></figure>
        <p class="muted">{{ t('qrFoot') }}</p>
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
/* Paper colours for the whole page, toolbars included: the app's dark theme would give them white
   text on the light background */
.paper-wrap { min-height: 100vh; background: #e9edf1; padding: 12px 12px 32px; color-scheme: light;
  --bg: #fff; --panel: #f3f5f7; --text: #15202b; --muted: #5b6b7a; --line: #9aa7b3; --accent: #d89b00; --accent-text: #111; --danger: #c62828;
  color: #15202b; }
.paper-tools .btn-sm:not(.primary) { background: #fff; }
.paper-tools { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
  max-width: 820px; margin: 0 auto 12px; }
.paper {
  --line: #c9d2da;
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
.meta-cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0;
  border: 1px solid #c9d2da; border-radius: 4px; background: #f7f9fa; }
.meta-cols dl { margin: 0; padding: 8px 12px; display: grid; grid-template-columns: auto 1fr; gap: 2px 10px; align-content: start; }
.meta-cols dl + dl { border-left: 1px solid #c9d2da; }
.meta-cols dt { font-weight: 600; color: #33414e; font-size: 12px; padding-top: 1px; }
.meta-cols dd { margin: 0; min-width: 0; }
.meta-cols small { color: #5b6b7a; }
.simple-meta { margin: 0 0 12px; color: #33414e; }
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(130px, 1fr)); gap: 8px; margin-bottom: 12px; }
.tile { border: 1px solid #c9d2da; border-radius: 4px; padding: 6px 10px; display: flex; flex-direction: column; gap: 2px; }
.tile span { font-size: 11px; color: #5b6b7a; line-height: 1.25; }
.tile b { font-size: 17px; font-weight: 600; }
.chip-rows { display: grid; grid-template-columns: auto 1fr; gap: 6px 12px; margin: 0 0 12px; align-items: baseline; }
.chip-rows dt { font-size: 12px; font-weight: 600; color: #33414e; }
.chip-rows dd { margin: 0; display: flex; flex-wrap: wrap; gap: 4px; }
.chip { border: 1px solid #c9d2da; border-radius: 12px; padding: 1px 9px; font-size: 13px; background: #f7f9fa; }
.test-line { display: flex; flex-wrap: wrap; gap: 4px 16px; margin: 4px 0 0; font-size: 13px; }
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
.paper-foot { display: flex; align-items: flex-end; gap: 14px; }
.paper-foot figure { margin: 0; display: flex; flex-direction: column; align-items: center; gap: 2px; font-size: 11px; color: #5b6b7a; }
.paper-foot figure svg { display: block; }
.paper-foot p { margin: 0 0 0 auto; text-align: right; max-width: 260px; }
.paper-pit, .paper-media { break-inside: avoid; }

@media print {
  .no-print { display: none !important; }
  .paper-wrap { background: #fff; padding: 0; min-height: 0; }
  .paper-foot { break-inside: avoid; }
  .paper { box-shadow: none; border-radius: 0; padding: 0; max-width: none; }
  .paper a { color: inherit; text-decoration: none; }
  .no-print-link { display: none; }
  .meta-cols { background: none; }
}
</style>
