<!-- The mountain weather (author, 2026-12-30: "the historic weather of the past 10 days at least ... did it
     snow? how long? how much? with how much wind? what conditions?"), with the field rules applied to it
     ("this section will help someone apply those empirical rules"). From model_weather (migration 0018),
     read by everyone. Logic: lib/mountainWeather.js.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref, watch } from 'vue'
import { FIELD_RULES } from '../lib/fieldRules.js'
import { lang, t } from '../lib/i18n.js'
import { DRIFT_KMH, EVENT_SNOW_CM, FACET_CLOUD, FACET_DAYS, FACET_LO, FREEZE_C, HOAR_KMH, PAST_DAYS, RAIN_MM, SNOW12_CM, SNOW_CM,
  STORM_KMH, THAW_C, WARM_RISE, applyRules, beaufort, compass, daysOf, hoursOf, seasonEvents, seasonOf, snowfalls } from '../lib/mountainWeather.js'
import { loadRanges, rangeName } from '../lib/ranges.js'
import { session, supabase } from '../lib/supabase.js'
import Icon from '../components/Icon.vue'
import ChartZoom from '../components/ChartZoom.vue'

const props = defineProps({ id: String })
const L = (el, en) => (lang.value === 'en' ? en : el)
const loc = () => (lang.value === 'en' ? 'en-GB' : 'el-GR')

const range = ref(null)
loadRanges().then((g) => { range.value = g.features.find((f) => f.properties.id === props.id) || null }).catch(() => {})

const row = ref(null)
const loading = ref(true)
const error = ref('')
async function load() {
  loading.value = true
  // season and wind_src come with migration 0019; without it, the row as 0018 made it
  let { data, error: e } = await supabase.from('model_weather').select('issued_at, model, start, heights, season, wind_src').eq('range_id', props.id).maybeSingle()
  if (e) ({ data, error: e } = await supabase.from('model_weather').select('issued_at, model, start, heights').eq('range_id', props.id).maybeSingle())
  loading.value = false
  // an error (no table yet, offline) shows as "no weather yet", not as a database message
  if (e) { console.warn('model_weather', e.message); row.value = null; return }
  row.value = data
}
load().catch((e) => { loading.value = false; error.value = e.message })

// The model heights, highest first; the highest chosen at first
const heights = computed(() => Object.keys(row.value?.heights || {}).map(Number).sort((a, b) => b - a))
const height = ref(null)
watch(heights, (hs) => { if (!hs.includes(height.value)) height.value = hs[0] ?? null }, { immediate: true })

const hours = computed(() => (row.value && height.value ? hoursOf(row.value, height.value) : []))
// The last PAST_DAYS days and today, then the forecast's days
const days = computed(() => {
  const all = daysOf(hours.value)
  const past = all.filter((d) => d.past)
  return [...past.slice(-(PAST_DAYS + 1)), ...all.filter((d) => !d.past)]
})
const firstShown = computed(() => (days.value[0] ? days.value[0].hours[0].at : null))
const falls = computed(() => snowfalls(hours.value).filter((f) => f.end > firstShown.value).reverse())
const rules = computed(() => applyRules(hours.value).map((r) => ({ ...r, rule: FIELD_RULES.find((x) => x.id === r.id) })))
// Only the rules that apply now (author, 2026-12-31: "show only the applied rules that are active now")
const activeRules = computed(() => rules.value.filter((r) => r.state === 'reached'))
// Snowfalls: the forecast ones first, a "now" line, then the past ones (newest first)
const fallGroups = computed(() => [
  { key: 'ahead', title: L('Πρόγνωση', 'Forecast'), list: falls.value.filter((f) => !f.past) },
  { key: 'past', title: L('Έχουν πέσει', 'Past'), list: falls.value.filter((f) => f.past) },
].filter((g) => g.list.length))
const nowText = computed(() => `${L('Τώρα', 'Now')} · ${new Date().toLocaleDateString(loc(), { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'Europe/Athens' })}`)
// The free wind (wind_src "free ..."), or the 10 m wind of rows made before 2026-12-30
const freeWind = computed(() => !!row.value?.wind_src?.startsWith('free'))
const events = computed(() => (row.value && height.value ? seasonEvents(seasonOf(row.value, height.value)) : []))
const showAll = ref(false)
const EVENTS_SHOWN = 6
const fmtD = (d) => new Date(`${d}T12:00:00`).toLocaleDateString(loc(), { day: 'numeric', month: 'short' })
const fmtSpan = (e) => (e.from === e.to ? fmtD(e.from) : `${fmtD(e.from)} – ${fmtD(e.to)}`)
const bft = (kmh) => L(`${beaufort(kmh)} Μποφόρ`, `Beaufort ${beaufort(kmh)}`)
const EVENT = {
  snow: { icon: 'snow', title: ['Χιονόπτωση', 'Snowfall'] },
  storm: { icon: 'wind', title: ['Δυνατός άνεμος σε φρέσκο χιόνι', 'Strong wind on fresh snow'] },
  crust: { icon: 'thermo', title: ['Κρούστα', 'Crust'] },
  facets: { icon: 'cloud', title: ['Κρύες, αίθριες ημέρες', 'Cold, clear days'] },
}
function eventText(e) {
  const f = e.facts
  switch (e.kind) {
    case 'snow': return L(`${r0(f.cm)} εκ. σε ${f.days} ${f.days === 1 ? 'ημέρα' : 'ημέρες'}· άνεμος έως ${f.windMax} χλμ/ώ (${bft(f.windMax)}) από ${pt(f.from)}.`,
      `${r0(f.cm)} cm in ${f.days} ${f.days === 1 ? 'day' : 'days'}; wind up to ${f.windMax} km/h (${bft(f.windMax)}) from the ${f.from}.`)
    case 'storm': return L(`Έως ${f.windMax} χλμ/ώ (${bft(f.windMax)}) από ${pt(f.from)}, με ${r0(f.fresh)} εκ. φρέσκο χιόνι: συσσωρεύσεις στις πλαγιές ${pt(f.lee)}.`,
      `Up to ${f.windMax} km/h (${bft(f.windMax)}) from the ${f.from}, with ${r0(f.fresh)} cm of fresh snow: wind slabs on ${f.lee}-facing slopes.`)
    case 'crust': {
      const parts = []
      if (f.rainDays) parts.push(L(`βροχή ${f.rainDays} ${f.rainDays === 1 ? 'ημέρα' : 'ημέρες'} (${r0(f.mm)} χλστ.)`, `rain on ${f.rainDays} ${f.rainDays === 1 ? 'day' : 'days'} (${r0(f.mm)} mm)`))
      if (f.thawDays) parts.push(L(`ξεπαγωνιά ${f.thawDays} ${f.thawDays === 1 ? 'ημέρα' : 'ημέρες'} (έως ${r0(f.high)}°)`, `a thaw on ${f.thawDays} ${f.thawDays === 1 ? 'day' : 'days'} (up to ${r0(f.high)}°)`))
      return L(`Στο χιόνι: ${parts.join(' και ')}, μετά παγετός: η επιφάνεια παγώνει σε κρούστα.`, `On the snow: ${parts.join(' and ')}, then a frost: the surface freezes into a crust.`)
    }
    case 'facets': return L(`${f.days} ημέρες χωρίς χιόνι, με λίγα σύννεφα και χαμηλή έως ${r0(f.low)}°: η επιφάνεια του χιονιού γίνεται κοκκώδης (facets), περισσότερο όπου είναι λεπτό.${f.calm ? ` ${f.calm} από αυτές με άπνοια: και πάχνη.` : ''}`,
      `${f.days} days without snow, little cloud and lows to ${r0(f.low)}°: the snow surface turns to facets, more where it is thin.${f.calm ? ` ${f.calm} of them calm: surface hoar too.` : ''}`)
  }
  return ''
}
const pt = (c) => (c ? L({ N: 'Β', NE: 'ΒΑ', E: 'Α', SE: 'ΝΑ', S: 'Ν', SW: 'ΝΔ', W: 'Δ', NW: 'ΒΔ' }[c], c) : '–')
function buriedText(b) {
  return L(`Θάφτηκε από τη χιονόπτωση ${b.from === b.to ? `της ${fmtD(b.from)}` : `${fmtD(b.from)} – ${fmtD(b.to)}`} (${r0(b.cm)} εκ.)· από πάνω έχουν πέσει συνολικά ${r0(b.since)} εκ. νέο χιόνι.`,
    `Buried by the snowfall of ${b.from === b.to ? fmtD(b.from) : `${fmtD(b.from)} – ${fmtD(b.to)}`} (${r0(b.cm)} cm); ${r0(b.since)} cm of new snow in all have fallen on it since.`)
}

const r0 = (v) => Math.round(v)
const fmtDay = (d) => new Date(`${d}T12:00:00`).toLocaleDateString(loc(), { weekday: 'short', day: 'numeric', month: 'short' })
const fmtAt = (at) => at.toLocaleString(loc(), { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Athens' })
const fmtDate = (at) => at.toLocaleDateString(loc(), { day: 'numeric', month: 'short', timeZone: 'Europe/Athens' })
const ago = (at) => {
  const d = (new Date(row.value.issued_at) - at) / 864e5
  return d < 1 ? L(`${r0(d * 24)} ώρες πριν`, `${r0(d * 24)} h ago`) : L(`${d.toFixed(d < 3 ? 1 : 0)} ημέρες πριν`, `${d.toFixed(d < 3 ? 1 : 0)} days ago`)
}
const dir = (deg) => {
  const c = compass(deg)
  return c && L({ N: 'Β', NE: 'ΒΑ', E: 'Α', SE: 'ΝΑ', S: 'Ν', SW: 'ΝΔ', W: 'Δ', NW: 'ΒΔ' }[c], c)
}

// What the day was like, in a word
function sky(d) {
  if (d.snowH >= 3) return L('Χιόνι', 'Snow')
  if (d.rainH >= 3) return L('Βροχή', 'Rain')
  if (d.snowH || d.rainH) return L('Λίγος υετός', 'Some precipitation')
  if (d.cloud >= 70) return L('Συννεφιά', 'Overcast')
  if (d.cloud >= 30) return L('Αραιή συννεφιά', 'Some cloud')
  return L('Αίθριος', 'Clear')
}

// The field rules, each as the facts that apply it
const STATE = { reached: ['Ισχύει', 'Applies'], near: ['Εν μέρει', 'Partly'], no: ['Δεν ισχύει τώρα', 'Not now'] }
function ruleText(r) {
  const f = r.facts
  switch (r.id) {
    case 'new-snow': {
      const out = [L(`${r0(f.d3)} εκ. νέο χιόνι τις τελευταίες 3 ημέρες (${r0(f.d1)} εκ. το τελευταίο 24ωρο).`,
        `${r0(f.d3)} cm of new snow in the last 3 days (${r0(f.d1)} cm in the last 24 h).`)]
      if (f.serious) out.push(L(`${r0(f.most12)} εκ. μέσα σε 12 ώρες: πάνω από ${SNOW12_CM}.`, `${r0(f.most12)} cm within 12 hours: more than ${SNOW12_CM}.`))
      if (f.last && f.d3 < SNOW_CM) out.push(L(`Τελευταία χιονόπτωση: ${r0(f.last.cm)} εκ., έως ${r0(f.last.most12)} εκ. σε 12 ώρες, τελείωσε ${ago(f.last.end)}.`,
        `Last snowfall: ${r0(f.last.cm)} cm, up to ${r0(f.last.most12)} cm in 12 h, ended ${ago(f.last.end)}.`))
      return out
    }
    case 'wind':
      if (!f.snowCm) return [L('Καμία χιονόπτωση τις τελευταίες 3 ημέρες.', 'No snowfall in the last 3 days.')]
      if (!f.driftH) return [L(`Μετά τα ${r0(f.snowCm)} εκ. της τελευταίας χιονόπτωσης ο άνεμος του μοντέλου έμεινε κάτω από ${DRIFT_KMH} χλμ/ώ (έως ${r0(f.windMax)}).`,
        `After the last snowfall's ${r0(f.snowCm)} cm the model's wind stayed under ${DRIFT_KMH} km/h (up to ${r0(f.windMax)}).`)]
      return [L(`${f.driftH} ώρες ανέμου πάνω από ${DRIFT_KMH} χλμ/ώ, που μετακινεί χιόνι, μετά από ${r0(f.snowCm)} εκ. χιονιού.`,
        `${f.driftH} h of wind over ${DRIFT_KMH} km/h, which moves snow, after ${r0(f.snowCm)} cm of snow.`),
      L(`Από ${dir(f.from)}: φορτώνει τις πλαγιές με προσανατολισμό ${dir(f.lee)}.`, `From the ${f.from}: it loads ${f.lee}-facing slopes.`)]
    case 'warming': {
      const out = [L(`Μέγιστη της ημέρας: από ${r0(f.from)}° σε ${r0(f.high)}° μέσα σε 3 ημέρες (απότομη άνοδος: ${WARM_RISE}° ή παραπάνω πάνω από το μηδέν).`,
        `Daily high: from ${r0(f.from)}° to ${r0(f.high)}° in 3 days (a sharp rise: ${WARM_RISE}° or more, to above zero).`)]
      if (f.rainH) out.push(L(`Βροχή μετά τη χιονόπτωση: ${f.rainH} ώρες, ${r0(f.rain)} χλστ.`, `Rain after the snowfall: ${f.rainH} h, ${r0(f.rain)} mm.`))
      else if (f.thaw) out.push(L('Πάνω από 0 °C μετά την τελευταία χιονόπτωση.', 'Above 0 °C since the last snowfall.'))
      return out
    }
    case 'crust':
      if (!f.fall) return [L('Καμία ξεπαγωνιά με παγετό λίγο πριν από χιονόπτωση τις τελευταίες 14 ημέρες.', 'No thaw and frost just before a snowfall in the last 14 days.')]
      return [L(`Βροχή ή ξεπαγωνιά στις ${fmtDate(f.wet)}, παγετός, μετά ${r0(f.fall.cm)} εκ. χιονιού από τις ${fmtDate(f.fall.start)}.`,
        `Rain or thaw on ${fmtDate(f.wet)}, a frost, then ${r0(f.fall.cm)} cm of snow from ${fmtDate(f.fall.start)}.`),
      ...(f.cmSince >= 1 ? [L(`Από πάνω έχουν πέσει άλλα ${r0(f.cmSince)} εκ.`, `${r0(f.cmSince)} cm more have fallen on top since.`)] : [])]
    case 'ice':
      return f.wet ? [L(`Ξεπαγωνιά στις ${fmtDate(f.wet)}, μετά παγετός, χωρίς νέο χιόνι από πάνω: οι επιφάνειες μπορεί να έχουν παγώσει.`,
        `Thaw on ${fmtDate(f.wet)}, then frost, with no new snow over it: surfaces can be frozen hard.`)]
        : [L('Καμία ξεπαγωνιά με παγετό χωρίς χιόνι από πάνω.', 'No thaw then frost without snow over it.')]
    case 'durations':
      if (f.daysSince == null) return [L('Καμία χιονόπτωση τις τελευταίες 14 ημέρες.', 'No snowfall in the last 14 days.')]
      return [L(`Η τελευταία χιονόπτωση (${r0(f.lastCm)} εκ.) τελείωσε πριν από ${f.daysSince.toFixed(1)} ημέρες.`,
        `The last snowfall (${r0(f.lastCm)} cm) ended ${f.daysSince.toFixed(1)} days ago.`),
      f.daysSince <= 3 ? L('Μέσα στις συνήθεις 1–3 ημέρες του κινδύνου από νέο χιόνι.', 'Within the usual 1–3 days of new-snow danger.')
        : L('Πέρα από τις συνήθεις 1–3 ημέρες· τα ασθενή στρώματα κρατούν περισσότερο.', 'Past the usual 1–3 days; weak layers last longer.')]
  }
  return []
}

// Charts: one per measure, the same days across (each its own axis)
const W = 340
const slot = computed(() => W / Math.max(1, days.value.length))
const todayIdx = computed(() => days.value.findLastIndex((d) => d.past)) // the run's day: the last with past hours
const snowMax = computed(() => Math.max(10, ...days.value.map((d) => d.snow)))
const tLo = computed(() => Math.min(-5, ...days.value.map((d) => d.tMin)))
const tHi = computed(() => Math.max(5, ...days.value.map((d) => d.tMax)))
const tY = (v) => 8 + ((tHi.value - v) / (tHi.value - tLo.value)) * 84
const windMax = computed(() => Math.max(DRIFT_KMH + 10, ...days.value.map((d) => d.windMax)))
const wY = (v) => 92 - (v / windMax.value) * 80
// Full screen has room for every day's date
const fullLabel = (d, i) => (i === todayIdx.value ? L('Σήμ.', 'Today') : new Date(`${d.day}T12:00:00`).getDate())
const dayLabel = (d, i) => (i % 2 === (days.value.length - 1) % 2 ? new Date(`${d.day}T12:00:00`).getDate() : '')
</script>

<template>
  <div class="acct mw">
    <h1 class="page-title">{{ t('mountainWeather') }}<template v-if="range"> · {{ rangeName(range, lang) }}</template></h1>
    <p class="hint">{{ t('mwAbout') }}</p>

    <p v-if="loading" class="hint">{{ t('loading') }}</p>
    <p v-else-if="error" class="r-banner err"><Icon name="alert" size="16" />{{ error }}</p>
    <p v-else-if="!row" class="r-note"><Icon name="clock" size="16" />{{ t('mwNone') }}</p>

    <template v-else>
      <!-- The height, always in sight while scrolling (author, 2026-12-31) -->
      <div class="mw-sticky">
        <span class="mw-sticky-label">{{ t('mwHeight') }}</span>
        <div class="fc-days" role="tablist" :aria-label="t('mwHeight')">
          <button v-for="h in heights" :key="h" role="tab" :aria-selected="height === h" :class="{ on: height === h }" @click="height = h">{{ h }} m</button>
        </div>
      </div>

      <!-- Did it snow, how long, how much, with what wind -->
      <section class="acct-card">
        <h2 class="mw-h2"><Icon name="snow" size="18" />{{ t('mwSnowfalls') }}</h2>
        <p v-if="!falls.length" class="hint">{{ t('mwNoSnowfall') }}</p>
        <template v-for="g in fallGroups" :key="g.key">
        <div v-if="g.key === 'past' && fallGroups.length > 1" class="mw-now-row">{{ nowText }}</div>
        <p class="mw-group">{{ g.title }}</p>
        <ul class="mw-falls">
          <li v-for="f in g.list" :key="f.start.getTime()" :class="{ ahead: !f.past }">
            <div class="mw-fall-when">{{ fmtAt(f.start) }} → {{ fmtAt(f.end) }}<span v-if="!f.past" class="mw-tag">{{ t('mwForecast') }}</span></div>
            <div class="mw-fall-main"><b>{{ r0(f.cm) }} cm</b> · {{ f.hours }} {{ L('ώρες χιόνι', 'h of snow') }} · {{ L('έως', 'up to') }} {{ r0(f.most12) }} cm {{ L('σε 12 ώρες', 'in 12 h') }}</div>
            <div class="mw-fall-sub"><Icon name="wind" size="14" />{{ dir(f.windFrom) || '–' }} {{ f.wind }}–{{ f.windMax }} km/h ({{ bft(f.windMax) }}) · <Icon name="thermo" size="14" />{{ r0(f.tMin) }}° {{ L('έως', 'to') }} {{ r0(f.tMax) }}°</div>
            <div v-if="f.driftH >= 3 && f.cm >= 10" class="mw-fall-sub"><Icon name="alert" size="14" />{{ L(`${f.driftH} ώρες ανέμου που μετακινεί χιόνι, μέσα σε αυτήν και 3 ημέρες μετά: συσσωρεύσεις στις πλαγιές ${pt(compass((f.driftFrom + 180) % 360))}`, `${f.driftH} h of wind that moves snow, during it and the 3 days after: wind slabs on ${compass((f.driftFrom + 180) % 360)}-facing slopes`) }}</div>
          </li>
        </ul>
        </template>
      </section>

      <!-- The days: snow, temperature, wind -->
      <section class="acct-card mw-charts">
        <h2 class="mw-h2">{{ L(`Οι τελευταίες ${PAST_DAYS} ημέρες και οι επόμενες`, `The last ${PAST_DAYS} days and the next`) }}</h2>
        <ChartZoom :title="`${t('mwNewSnow')} · ${height} m`" v-slot="{ full }">
        <div class="mw-label">{{ t('mwNewSnow') }}</div>
        <svg :viewBox="`0 0 ${W} 100`" role="img" :aria-label="days.map((d) => `${d.day}: ${r0(d.snow)} cm`).join(', ')">
          <line x1="0" :x2="W" y1="80" y2="80" class="mw-axis" />
          <line v-if="todayIdx >= 0" :x1="(todayIdx + 1) * slot" :x2="(todayIdx + 1) * slot" y1="0" y2="100" class="mw-now" />
          <g v-for="(d, i) in days" :key="d.day">
            <rect v-if="d.snow >= 0.5" :x="i * slot + slot * 0.18" :y="80 - (d.snow / snowMax) * 64" :width="slot * 0.64" :height="(d.snow / snowMax) * 64"
              rx="2" :class="['mw-snow', { ahead: !d.past }]" />
            <text v-if="d.snow >= 0.5" :x="(i + 0.5) * slot" :y="76 - (d.snow / snowMax) * 64" class="mw-val">{{ r0(d.snow) }}</text>
            <text v-if="d.rain >= 1" :x="(i + 0.5) * slot" y="94" class="mw-rain">{{ r0(d.rain) }}</text>
          </g>
        </svg>
        <svg v-if="full" :viewBox="`0 0 ${W} 14`" aria-hidden="true"><text v-for="(d, i) in days" :key="d.day" :x="(i + 0.5) * slot" y="11" :class="['mw-day', { now: i === todayIdx }]">{{ fullLabel(d, i) }}</text></svg>
        <div class="mw-legend"><i class="sw snow"></i>{{ L('χιόνι, εκ.', 'snow, cm') }} <i class="sw rain"></i>{{ L('βροχή, χλστ.', 'rain, mm') }}</div>
        </ChartZoom>

        <ChartZoom :title="`${t('mwTemp')} · ${height} m`" v-slot="{ full }">
        <div class="mw-label">{{ t('mwTemp') }}</div>
        <svg :viewBox="`0 0 ${W} 100`" role="img" :aria-label="days.map((d) => `${d.day}: ${r0(d.tMin)} to ${r0(d.tMax)} °C`).join(', ')">
          <line x1="0" :x2="W" :y1="tY(0)" :y2="tY(0)" class="mw-zero" />
          <text x="2" :y="tY(0) - 3" class="mw-tick">0°</text>
          <line v-if="todayIdx >= 0" :x1="(todayIdx + 1) * slot" :x2="(todayIdx + 1) * slot" y1="0" y2="100" class="mw-now" />
          <g v-for="(d, i) in days" :key="d.day">
            <rect :x="i * slot + slot * 0.3" :y="tY(d.tMax)" :width="slot * 0.4" :height="Math.max(2, tY(d.tMin) - tY(d.tMax))" rx="3"
              :class="['mw-t', { warm: d.tMax > 0, ahead: !d.past }]" />
          </g>
        </svg>
        <svg v-if="full" :viewBox="`0 0 ${W} 14`" aria-hidden="true"><text v-for="(d, i) in days" :key="d.day" :x="(i + 0.5) * slot" y="11" :class="['mw-day', { now: i === todayIdx }]">{{ fullLabel(d, i) }}</text></svg>
        <div class="mw-legend">{{ L('η χαμηλότερη και η υψηλότερη της ημέρας', "the day's low to high") }}; <i class="sw warm"></i>{{ L('πάνω από 0°', 'above 0°') }}</div>
        </ChartZoom>

        <ChartZoom :title="`${t('mwWind')} · ${height} m`" v-slot="{ full }">
        <div class="mw-label">{{ t('mwWind') }}</div>
        <svg :viewBox="`0 0 ${W} 112`" role="img" :aria-label="days.map((d) => `${d.day}: ${d.wind} up to ${d.windMax} km/h from ${compass(d.windFrom) || '-'}`).join(', ')">
          <line x1="0" :x2="W" :y1="wY(DRIFT_KMH)" :y2="wY(DRIFT_KMH)" class="mw-drift" />
          <text :x="W - 2" :y="wY(DRIFT_KMH) - 3" class="mw-tick end">{{ L('μετακινεί χιόνι', 'moves snow') }} {{ DRIFT_KMH }}</text>
          <line x1="0" :x2="W" y1="92" y2="92" class="mw-axis" />
          <line v-if="todayIdx >= 0" :x1="(todayIdx + 1) * slot" :x2="(todayIdx + 1) * slot" y1="0" y2="112" class="mw-now" />
          <g v-for="(d, i) in days" :key="d.day">
            <rect :x="i * slot + slot * 0.25" :y="wY(d.wind)" :width="slot * 0.5" :height="92 - wY(d.wind)" rx="2" :class="['mw-w', { ahead: !d.past }]" />
            <line :x1="i * slot + slot * 0.2" :x2="i * slot + slot * 0.8" :y1="wY(d.windMax)" :y2="wY(d.windMax)" class="mw-wmax" />
            <!-- where it blew to: the arrow points downwind -->
            <path v-if="d.windFrom != null" d="M0 -5L3.5 3L0 1L-3.5 3Z" class="mw-arrow"
              :transform="`translate(${(i + 0.5) * slot} 103) rotate(${(d.windFrom + 180) % 360})`" />
          </g>
        </svg>
        <svg v-if="full" :viewBox="`0 0 ${W} 14`" aria-hidden="true"><text v-for="(d, i) in days" :key="d.day" :x="(i + 0.5) * slot" y="11" :class="['mw-day', { now: i === todayIdx }]">{{ fullLabel(d, i) }}</text></svg>
        <div class="mw-legend">{{ L('μέσος (στήλη) και ισχυρότερος (γραμμή), χλμ/ώ· το βέλος δείχνει πού φυσά', 'mean (bar) and strongest (line), km/h; the arrow points downwind') }}</div>
        </ChartZoom>
        <svg :viewBox="`0 0 ${W} 14`" aria-hidden="true">
          <text v-for="(d, i) in days" :key="d.day" :x="(i + 0.5) * slot" y="11" :class="['mw-day', { now: i === todayIdx }]">{{ i === todayIdx ? L('Σήμ.', 'Today') : dayLabel(d, i) }}</text>
        </svg>
        <p class="hint">{{ freeWind ? t('mwWindFree') : t('mwWindNote') }}</p>
      </section>

      <!-- The season: what can have left a layer in the snow (migration 0019) -->
      <section v-if="row.season" class="acct-card">
        <h2 class="mw-h2"><Icon name="pit" size="18" />{{ t('mwSeason') }}</h2>
        <p class="hint">{{ t('mwSeasonAbout') }}</p>
        <p v-if="!events.length" class="hint">{{ t('mwNoEvents') }}</p>
        <article v-for="e in (showAll ? events : events.slice(0, EVENTS_SHOWN))" :key="e.kind + e.from" :class="['mw-event', e.kind]">
          <div class="mw-rule-head">
            <Icon :name="EVENT[e.kind].icon" size="18" />
            <strong>{{ L(...EVENT[e.kind].title) }}</strong>
            <span class="mw-when">{{ fmtSpan(e) }}</span>
          </div>
          <p class="mw-fact">{{ eventText(e) }}</p>
          <p v-if="e.buried" class="mw-fact mw-buried">{{ buriedText(e.buried) }}</p>
          <p v-else-if="e.kind === 'crust' || e.kind === 'facets'" class="mw-fact mw-buried">{{ L('Ακόμα στην επιφάνεια: θα θαφτεί από την επόμενη χιονόπτωση.', 'Still at the surface: the next snowfall will bury it.') }}</p>
        </article>
        <button v-if="events.length > EVENTS_SHOWN" type="button" class="btn-sm" @click="showAll = !showAll">
          {{ showAll ? L('Λιγότερα', 'Fewer') : L(`Όλη η σεζόν (${events.length})`, `The whole season (${events.length})`) }}</button>
        <router-link v-if="session" :to="`/snowpack/${id}`" class="btn-sm rs-wide mw-link"><Icon name="pit" size="16" />{{ t('mwSeeLayers') }}</router-link>
        <p class="hint">{{ L(
          `Πώς: χιονόπτωση ${EVENT_SNOW_CM} εκ. και πάνω· άνεμος ${STORM_KMH} χλμ/ώ και πάνω με ${EVENT_SNOW_CM} εκ. φρέσκο χιόνι· κρούστα: βροχή ${RAIN_MM} χλστ. ή μέγιστη ${THAW_C}° και πάνω, μετά ελάχιστη ${FREEZE_C}° ή κάτω· κρύες ημέρες: ${FACET_DAYS} ή περισσότερες χωρίς χιόνι, σύννεφα ως ${FACET_CLOUD}%, ελάχιστη ${FACET_LO}° ή κάτω (πάχνη: άνεμος ως ${HOAR_KMH} χλμ/ώ). Το χιόνι όπως έπεσε στο μοντέλο, πριν συμπιεστεί.`,
          `How: a snowfall of ${EVENT_SNOW_CM} cm or more; wind of ${STORM_KMH} km/h or more with ${EVENT_SNOW_CM} cm of fresh snow; a crust: rain of ${RAIN_MM} mm or a high of ${THAW_C}° or more, then a low of ${FREEZE_C}° or less; cold days: ${FACET_DAYS} or more without snow, cloud up to ${FACET_CLOUD}%, a low of ${FACET_LO}° or less (surface hoar: wind up to ${HOAR_KMH} km/h). The model's snow as it fell, before settling.`) }}</p>
      </section>

      <!-- The field rules, applied -->
      <section class="acct-card">
        <h2 class="mw-h2"><Icon name="alert" size="18" />{{ t('mwRules') }}</h2>
        <p class="hint">{{ t('mwRulesAbout') }}</p>
        <p v-if="!activeRules.length" class="hint">{{ L('Κανένας κανόνας δεν ισχύει τώρα σε αυτό το ύψος.', 'No field rule applies now at this height.') }}</p>
        <article v-for="r in activeRules" :key="r.id" class="mw-rule">
          <div class="mw-rule-head">
            <Icon :name="r.rule?.icon || 'alert'" size="18" />
            <strong>{{ r.rule ? r.rule.title[lang === 'en' ? 1 : 0] : r.id }}</strong>
            <span :class="['mw-state', r.state]">{{ L(...STATE[r.state]) }}</span>
          </div>
          <p v-for="(s, k) in ruleText(r)" :key="k" class="mw-fact">{{ s }}</p>
          <p v-if="r.rule" class="mw-rule-text">{{ r.rule.text[lang === 'en' ? 1 : 0] }}<template v-if="r.rule.basis === 'empirical'"> · <i>{{ t('basisField') }}</i></template></p>
        </article>
      </section>

      <!-- Day by day -->
      <section class="acct-card">
        <h2 class="mw-h2">{{ t('mwDays') }}</h2>
        <table class="mw-table">
          <tbody>
            <template v-for="d in [...days].reverse()" :key="d.day">
            <tr v-if="d.past && days.indexOf(d) === todayIdx && todayIdx < days.length - 1"><td colspan="4" class="mw-now-cell"><div class="mw-now-row">{{ nowText }}</div></td></tr>
            <tr :class="{ ahead: !d.past, today: days.indexOf(d) === todayIdx }">
              <th scope="row">{{ fmtDay(d.day) }}<small>{{ days.indexOf(d) === todayIdx ? L('σήμερα', 'today') : d.past ? L('παρελθόν', 'past') : t('mwForecast') }}</small></th>
              <td>{{ sky(d) }}<small v-if="d.snow >= 0.5">{{ r0(d.snow) }} cm · {{ d.snowH }} {{ L('ώρ.', 'h') }}</small><small v-else-if="d.rain >= 1">{{ r0(d.rain) }} mm</small></td>
              <td>{{ r0(d.tMin) }}° / {{ r0(d.tMax) }}°</td>
              <td>{{ dir(d.windFrom) || '–' }} {{ d.wind }}<small>{{ L('έως', 'up to') }} {{ d.windMax }} · {{ beaufort(d.windMax) }} Bft</small></td>
            </tr>
            </template>
          </tbody>
        </table>
        <p class="hint">{{ L('Υπολογισμός', 'Model run') }} {{ new Date(row.issued_at).toLocaleString(loc(), { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) }} · {{ row.model }} · Open-Meteo</p>
      </section>
    </template>
  </div>
</template>

<style scoped>
.mw { display: flex; flex-direction: column; gap: 12px; }
.mw-sticky { position: sticky; top: 0; z-index: 5; display: flex; align-items: center; gap: 10px; padding: calc(6px + env(safe-area-inset-top)) 0 6px;
  background: var(--bg); border-bottom: 1px solid var(--line); }
.mw-sticky .fc-days { margin: 0; }
.mw-sticky-label { font-size: var(--fs-xs); color: var(--muted); white-space: nowrap; }
/* Past and forecast: a "now" line between them, forecast rows marked */
.mw-now-row { display: flex; align-items: center; gap: 8px; margin: 6px 0; font-size: var(--fs-xs); font-weight: 700; color: #ffcc33; }
.mw-now-row::before, .mw-now-row::after { content: ''; flex: 1; border-top: 1px dashed #ffcc33; }
.mw-group { font-size: var(--fs-2xs); text-transform: uppercase; letter-spacing: .06em; color: var(--muted); margin: 8px 0 0; }
.mw-table td.mw-now-cell { padding: 4px 0; border-bottom: 0; }
.mw-table tr.today th { color: #ffcc33; }
.mw-h2 { display: flex; align-items: center; gap: 8px; font-size: var(--fs-md); margin: 0 0 6px; }
.mw-falls { list-style: none; margin: 0; padding: 0; }
.mw-falls li { padding: 10px 0; border-bottom: 1px solid var(--line); }
.mw-falls li:last-child { border-bottom: 0; }
.mw-falls li.ahead { opacity: .75; }
.mw-fall-when { font-size: var(--fs-sm); color: var(--muted); display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.mw-fall-main { margin: 2px 0; }
.mw-fall-main b { font-size: var(--fs-lg); }
.mw-fall-sub { display: flex; align-items: center; gap: 4px; font-size: var(--fs-sm); color: var(--muted); }
.mw-tag { font-size: var(--fs-2xs); padding: 1px 8px; border-radius: 9px; border: 1px dashed var(--muted); }
.mw-charts svg { display: block; width: 100%; height: auto; }
.mw-label { font-size: var(--fs-xs); color: var(--muted); margin: 10px 0 2px; }
.mw-legend { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; font-size: var(--fs-2xs); color: var(--muted); }
.sw { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-left: 6px; }
.sw.snow { background: #e8f0f6; } .sw.rain { background: #5aa9e6; } .sw.warm { background: #ff9900; }
.mw-axis { stroke: var(--line); }
.mw-now { stroke: #ffcc33; stroke-dasharray: 3 3; }
.mw-zero { stroke: var(--muted); stroke-dasharray: 2 3; }
.mw-drift { stroke: #ff9900; stroke-dasharray: 4 3; }
.mw-snow { fill: #e8f0f6; } .mw-snow.ahead { fill: #6f8aa3; }
.mw-val { font-size: 10px; fill: var(--text); text-anchor: middle; }
.mw-rain { font-size: 10px; fill: #5aa9e6; text-anchor: middle; font-weight: 700; }
.mw-tick { font-size: 9px; fill: var(--muted); }
.mw-tick.end { text-anchor: end; fill: #ff9900; }
.mw-t { fill: #7fb0d9; } .mw-t.warm { fill: #ff9900; } .mw-t.ahead { opacity: .55; }
.mw-w { fill: #7fb0d9; } .mw-w.ahead { opacity: .55; }
.mw-wmax { stroke: var(--text); stroke-width: 2; }
.mw-arrow { fill: var(--text); }
.mw-day { font-size: 10px; fill: var(--muted); text-anchor: middle; }
.mw-day.now { fill: var(--text); font-weight: 700; }
.mw-rule { padding: 10px 0; border-top: 1px solid var(--line); }
.mw-rule-head { display: flex; align-items: center; gap: 8px; }
.mw-rule-head strong { flex: 1; }
.mw-state { font-size: var(--fs-2xs); font-weight: 700; padding: 2px 10px; border-radius: 999px; white-space: nowrap; }
.mw-state.reached { background: #ff9900; color: #111; }
.mw-state.near { background: rgba(255, 204, 51, .2); color: var(--accent); }
.mw-state.no { background: var(--line); color: var(--muted); }
.mw-fact { margin: 4px 0 0; font-size: var(--fs-sm); }
.mw-rule-text { margin: 6px 0 0; font-size: var(--fs-xs); color: var(--muted); }
.mw-event { padding: 10px 0; border-top: 1px solid var(--line); }
.mw-when { font-size: var(--fs-xs); color: var(--muted); white-space: nowrap; }
.mw-buried { color: var(--muted); }
.mw-event.crust .mw-buried, .mw-event.facets .mw-buried { color: var(--accent); }
.mw-link { margin-top: 10px; }
.mw-table { width: 100%; border-collapse: collapse; font-size: var(--fs-sm); }
.mw-table th, .mw-table td { text-align: left; padding: 7px 4px; border-bottom: 1px solid var(--line); vertical-align: top; }
.mw-table th { font-weight: 600; white-space: nowrap; text-transform: capitalize; }
.mw-table small { display: block; color: var(--muted); font-size: var(--fs-2xs); font-weight: 400; }
.mw-table tr.ahead { opacity: .75; }
</style>
