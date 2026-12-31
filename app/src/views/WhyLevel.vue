<!-- Why this level (author, 2026-12-30: "tap on the scores ... the run, the problem, the rules that made
     this decision ... visuals, charts"; design: the "Tap a level: why" board). Everything here is what the
     forecast job decided and stored with the band (why, and the row's rules: trial/gr_forecast.py
     band_why, rules_used); the page applies no rule of its own, so it follows the model as it changes.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ASPECTS4, DANGER_COLORS } from '../lib/danger.js'
import { lang, t } from '../lib/i18n.js'
import { athensDay, daysOf, hoursOf } from '../lib/mountainWeather.js'
import { loadRanges, rangeName } from '../lib/ranges.js'
import { session, supabase } from '../lib/supabase.js'
import Icon from '../components/Icon.vue'
import ProblemIcon from '../components/ProblemIcon.vue'
import ChartZoom from '../components/ChartZoom.vue'

const props = defineProps({ id: String })
const route = useRoute()
const L = (el, en) => (lang.value === 'en' ? en : el)
const loc = () => (lang.value === 'en' ? 'en-GB' : 'el-GR')

const range = ref(null)
loadRanges().then((g) => { range.value = g.features.find((f) => f.properties.id === props.id) || null }).catch(() => {})

const row = ref(null), weather = ref(null), loading = ref(true)
async function load() {
  const { data } = await supabase.from('forecasts').select('issued_at, valid_from, bands, model')
    .eq('range_id', props.id).eq('valid_from', route.query.day).order('issued_at', { ascending: false }).limit(1)
  row.value = data?.[0] || null
  const w = await supabase.from('model_weather').select('issued_at, start, heights').eq('range_id', props.id).maybeSingle()
  weather.value = w.error ? null : w.data
  loading.value = false
}
load().catch(() => { loading.value = false })

const band = computed(() => row.value?.bands?.[route.query.band] || null)
const why = computed(() => band.value?.why || null)
const R = computed(() => row.value?.bands?.rules || null) // the rule numbers the run used
const level = computed(() => band.value?.danger)
// Rules gr-v1.2: on a band where no problem fired, level 1 ("low") or no rating ("no_snow") from the
// snow the runs had (why.quiet); otherwise the level table ("table")
const rating = computed(() => band.value?.rating || why.value?.rating || 'table')
const quiet = computed(() => (rating.value !== 'table' ? why.value?.quiet || null : null))
const quietChecks = computed(() => {
  const q = quiet.value, r = R.value || {}
  if (!q) return []
  if (rating.value === 'no_snow') {
    return [{ ok: true, text: L(`Το βαθύτερο χιόνι σε όλες τις πλαγιές και τα μοντέλα: ${Math.round(q.hs_max)} εκ. (κάτω από ${r.quiet_thin_cm ?? 30})`,
      `The deepest snow on any slope in any run: ${Math.round(q.hs_max)} cm (under ${r.quiet_thin_cm ?? 30} cm)`) }]
  }
  return [
    { ok: q.hn72_max < (r.quiet_hn72_cm ?? 10), text: L(`Νέο χιόνι σε 3 ημέρες: έως ${Math.round(q.hn72_max)} εκ. (κάτω από ${r.quiet_hn72_cm ?? 10})`,
      `New snow in 3 days: up to ${Math.round(q.hn72_max)} cm (under ${r.quiet_hn72_cm ?? 10} cm)`) },
    { ok: !q.weak_layer, text: L('Κανένα θαμμένο επίμονο ασθενές στρώμα σε καμία πλαγιά', 'No buried persistent weak layer on any slope') },
    { ok: q.hs_max < (r.quiet_hs_cm ?? 100), text: L(`Το βαθύτερο χιόνι: ${Math.round(q.hs_max)} εκ. (κάτω από ${r.quiet_hs_cm ?? 100})`,
      `The deepest snow: ${Math.round(q.hs_max)} cm (under ${r.quiet_hs_cm ?? 100} cm)`) },
  ]
})
const dayLabel = computed(() => (row.value ? new Date(row.value.valid_from).toLocaleDateString(loc(), { weekday: 'long', day: 'numeric', month: 'short' }) : ''))

// The level table: how forecasters rated days with these problems
const hist = computed(() => {
  const lv = why.value?.level
  if (!lv?.levels) return null
  const n = lv.n || Object.values(lv.levels).reduce((a, b) => a + b, 0)
  return [1, 2, 3, 4, 5].map((k) => ({ k, pct: (100 * (lv.levels[k] || 0)) / n }))
})
const histMax = computed(() => Math.max(...(hist.value || [{ pct: 1 }]).map((x) => x.pct)))

// The problems: the counted ones first (the band's list), then those found by one run only
const problems = computed(() => {
  const runs = why.value?.runs || {}
  const counted = new Map((band.value?.problems || []).map((p) => [p.type, p]))
  // agreed: found by AGREE (2) runs or more, as cell_key counts it; one run only adds the "+1"
  const info = R.value?.info_only || []
  return Object.keys(runs).filter((type) => !info.includes(type)).map((type) => {
    const most = Math.max(...Object.values(runs[type]))
    return { type, runs: runs[type], counted: counted.get(type) || null, most, agreed: most >= (R.value?.agree ?? 2) }
  }).sort((a, b) => b.agreed - a.agreed || !!b.counted - !!a.counted)
})
// The wind-loaded slopes (gr-v1.1: the wind rule names them; not a problem, not in the level)
const wind = computed(() => {
  const runs = why.value?.runs?.wind_slab
  if (!(R.value?.info_only || []).includes('wind_slab') || !runs || !Object.values(runs).some((n) => n > 0)) return null
  const v = readings('wind_slab', ASPECTS4.filter((a) => runs[a] > 0))
  const lees = [...new Set(v.map((s) => dirName(s.wx?.lee)).filter(Boolean))].join(', ')
  return { runs, loaded: band.value?.loaded || [], lees, hours: span(v, (s) => s.wx?.transport_hours), snow: span(v, (s) => s.wx?.snow_mm) }
})
const agreedN = computed(() => problems.value.filter((p) => p.agreed).length)
const singleN = computed(() => problems.value.filter((p) => !p.agreed).length)
const total = computed(() => band.value?.setups_total || 3)

// The values the runs read on an aspect, for the setups that fired the problem there (all if none did)
const KEYS = { new_snow: ['M5', 'M5r'], wind_slab: ['M4'], persistent_weak_layers: ['PWL', 'M1d'], wet_snow: ['M3c'] }
function readings(type, aspects) {
  const keys = R.value?.problems?.[type] || KEYS[type] || []
  const out = []
  for (const a of aspects) {
    const by = why.value?.slopes?.[a] || {}
    const fired = Object.values(by).filter((s) => s.fired?.some((k) => keys.includes(k)))
    out.push(...(fired.length ? fired : Object.values(by)))
  }
  return out
}
const nums = (list, f) => list.map(f).filter((v) => v != null && Number.isFinite(v))
function span(list, f, unit = '') {
  const v = nums(list, f)
  if (!v.length) return '–'
  const lo = Math.round(Math.min(...v)), hi = Math.round(Math.max(...v))
  return lo === hi ? `${lo}${unit}` : `${lo}–${hi}${unit}`
}
const ptName = (c) => L({ N: 'βόρειες', E: 'ανατολικές', S: 'νότιες', W: 'δυτικές' }[c], { N: 'north', E: 'east', S: 'south', W: 'west' }[c])
const dirName = (deg) => {
  if (deg == null) return null
  const c = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][Math.round(deg / 45) % 8]
  return L({ N: 'Β', NE: 'ΒΑ', E: 'Α', SE: 'ΝΑ', S: 'Ν', SW: 'ΝΔ', W: 'Δ', NW: 'ΒΔ' }[c], c)
}

// Each problem as the rule's conditions, met or not, with the runs' own values
function checks(p) {
  const r = R.value || {}
  const on = ASPECTS4.filter((a) => (p.counted ? p.counted.aspects.includes(a) : p.runs[a] > 0))
  const v = readings(p.type, on)
  const agreeLine = { ok: p.agreed, text: p.agreed
    ? L(`${r.agree ?? 2} ή περισσότερα μοντέλα συμφωνούν: ${on.map(ptName).join(', ')}`, `${r.agree ?? 2} or more runs agree: ${on.map(ptName).join(', ')}`)
    : p.counted
      ? L(`Ένα μοντέλο μόνο (${on.map(ptName).join(', ')}): εμφανίζεται με χαμηλή βεβαιότητα και προσθέτει το «+1»`, `One run only (${on.map(ptName).join(', ')}): shown with low confidence, and it adds the "+1"`)
      : L('Ένα μοντέλο μόνο: δεν μετράει ως πρόβλημα, προσθέτει το «+1»', 'One run only: not counted as a problem; it adds the "+1"') }
  const single = p.agreed ? ASPECTS4.filter((a) => p.runs[a] === 1 && !on.includes(a)) : []
  const out = []
  switch (p.type) {
    case 'persistent_weak_layers': {
      const grains = [...new Set(v.map((s) => s.pwl_grain).filter(Boolean))].join(', ')
      out.push({ ok: true, text: L(`Ασθενές στρώμα (${grains || '?'}) σε βάθος ${span(v, (s) => s.pwl_depth, ' εκ.')}: φτάνει ο σκιέρ (${r.pwl_top_cm ?? 20}–${r.pwl_bottom_cm ?? 94} εκ.)`,
        `Weak layer (${grains || '?'}) ${span(v, (s) => s.pwl_depth, ' cm')} down: a skier can reach it (${r.pwl_top_cm ?? 20}–${r.pwl_bottom_cm ?? 94} cm)`) })
      const load = nums(v, (s) => s.load7), need = r.load_cm ?? 20
      out.push({ ok: load.some((x) => x >= need), text: L(`Φορτίο: ${span(v, (s) => s.load7, ' εκ.')} νέο χιόνι σε ${r.load_days ?? 7} ημέρες (χρειάζονται ${need}, ή άνεμος ή βροχή)`,
        `Loaded: ${span(v, (s) => s.load7, ' cm')} new snow in ${r.load_days ?? 7} days (${need} cm needed, or wind or rain)`) })
      break
    }
    case 'new_snow':
      out.push({ ok: nums(v, (s) => s.hn72).some((x) => x >= (r.hn_cm ?? 30)), text: L(`${span(v, (s) => s.hn72, ' εκ.')} νέο χιόνι τις τελευταίες 3 ημέρες (όριο ${r.hn_cm ?? 30})`,
        `${span(v, (s) => s.hn72, ' cm')} of new snow in the last 3 days (${r.hn_cm ?? 30} cm needed)`) })
      out.push({ ok: nums(v, (s) => s.hn12max).some((x) => x >= (r.hn12_cm ?? 50)), text: L(`Έως ${span(v, (s) => s.hn12max, ' εκ.')} μέσα σε 12 ώρες (όριο ${r.hn12_cm ?? 50})`,
        `Up to ${span(v, (s) => s.hn12max, ' cm')} within 12 hours (${r.hn12_cm ?? 50} cm needed)`) })
      break
    case 'wind_slab': {
      const kmh = Math.round((r.wind_ms ?? 7.7) * 3.6)
      const lees = [...new Set(v.map((s) => dirName(s.wx?.lee)).filter(Boolean))].join(', ')
      out.push({ ok: nums(v, (s) => s.wx?.snow_mm).some((x) => x >= (r.snow_mm ?? 5)), text: L(`${span(v, (s) => s.wx?.snow_mm, ' χλστ.')} χιόνι (νερό) σε 3 ημέρες (όριο ${r.snow_mm ?? 5})`,
        `${span(v, (s) => s.wx?.snow_mm, ' mm')} of snow (water) in 3 days (${r.snow_mm ?? 5} mm needed)`) })
      out.push({ ok: nums(v, (s) => s.wx?.transport_hours).some((x) => x >= (r.wind_hours ?? 3)), text: L(`${span(v, (s) => s.wx?.transport_hours, ' ώρες')} ανέμου πάνω από ${kmh} χλμ/ώ (όριο ${r.wind_hours ?? 3})· φορτώνει προς ${lees || '–'}`,
        `${span(v, (s) => s.wx?.transport_hours, ' h')} of wind over ${kmh} km/h (${r.wind_hours ?? 3} needed); loading towards ${lees || '–'}`) })
      break
    }
    case 'wet_snow':
      out.push({ ok: nums(v, (s) => s.lwc).some((x) => x >= (r.lwc_pct ?? 1)), text: L(`Νερό στα πάνω ${r.lwc_depth_cm ?? 50} εκ.: ${span(v, (s) => s.lwc, '%')} (όριο ${r.lwc_pct ?? 1}%)`,
        `Water in the top ${r.lwc_depth_cm ?? 50} cm: ${span(v, (s) => s.lwc, '%')} (${r.lwc_pct ?? 1}% needed)`) })
      out.push({ ok: v.some((s) => s.tmax != null && s.tmax_prev != null && s.tmax >= s.tmax_prev + (r.warm_k ?? 0)), text: L(`Μέγιστη ${span(v, (s) => s.tmax, '°')} έναντι ${span(v, (s) => s.tmax_prev, '°')} των 3 προηγούμενων ημερών (άνοδος ${r.warm_k ?? '?'}° ή περισσότερο)`,
        `High of ${span(v, (s) => s.tmax, '°')} against ${span(v, (s) => s.tmax_prev, '°')} over the 3 days before (a rise of ${r.warm_k ?? '?'}° or more)`) })
      break
  }
  out.push(agreeLine)
  for (const a of single) out.push({ ok: false, text: L(`${ptName(a)}: ένα μοντέλο μόνο, δεν μετράει`, `${ptName(a)[0].toUpperCase() + ptName(a).slice(1)}: 1 run only, not counted`) })
  return out
}

// The rose: runs per aspect, the counted aspects in the level's colour
const rose = (p, a) => (p.counted?.aspects.includes(a) ? 'r-on' : p.runs[a] > 0 ? 'r-some' : 'r-none')
const ROSE_FILL = { 'r-some': '#4a6a88', 'r-none': '#1f3a55' }

// What led here: the model weather at this height, the week before and the days ahead
const wdays = computed(() => {
  if (!weather.value || !band.value) return []
  const hs = Object.keys(weather.value.heights || {}).map(Number)
  if (!hs.length) return []
  const z = hs.reduce((a, b) => (Math.abs(b - band.value.height_m) < Math.abs(a - band.value.height_m) ? b : a))
  const all = daysOf(hoursOf(weather.value, z))
  const i = all.findIndex((d) => d.day === athensDay(new Date(row.value.valid_from)))
  return i < 0 ? all.slice(-10) : all.slice(Math.max(0, i - 6), i + 4).map((d) => ({ ...d, isDay: d === all[i] }))
})
const W = 326
const slot = computed(() => W / Math.max(1, wdays.value.length))
const snowMax = computed(() => Math.max(10, ...wdays.value.map((d) => d.snow)))
const tLo = computed(() => Math.min(-5, ...wdays.value.map((d) => d.tMax)))
const tHi = computed(() => Math.max(3, ...wdays.value.map((d) => d.tMax)))
const tY = (v) => 6 + ((tHi.value - v) / (tHi.value - tLo.value)) * 54
const SETUP = { 'ecmwf_ifs_iswr_p1.2': 'ECMWF IFS · radiation', 'icon_eu_iswr_p1.2': 'ICON-EU · radiation', 'ecmwf_ifs_tirol_p1.2': 'ECMWF IFS · Tirol snow' }
</script>

<template>
  <div class="acct why">
    <div class="why-crumb">{{ range ? rangeName(range, lang) : id }}<template v-if="band"> · {{ band.height_m }} m</template> · {{ dayLabel }}</div>
    <p v-if="loading" class="hint">{{ t('loading') }}</p>
    <p v-else-if="!session" class="r-note"><Icon name="user" size="16" />{{ t('dangerSignIn') }}</p>
    <p v-else-if="!band" class="r-note"><Icon name="clock" size="16" />{{ L('Δεν βρέθηκε αυτή η πρόγνωση.', 'This forecast was not found.') }}</p>
    <template v-else>
      <div class="why-head">
        <span class="why-level" :style="{ background: DANGER_COLORS[level] || 'var(--line)' }">{{ level ?? '–' }}</span>
        <div>
          <h1 class="page-title">{{ L('Γιατί', 'Why') }} {{ t(level ? `dl_${level}` : 'dl_none') }}</h1>
          <p class="hint">{{ agreedN
            ? L(`${agreedN} ${agreedN === 1 ? 'πρόβλημα' : 'προβλήματα'} από 2 ή περισσότερα από τα ${total} μοντέλα`, `${agreedN} ${agreedN === 1 ? 'problem' : 'problems'} found by 2 or more of the ${total} model runs`)
            : L('Κανένα πρόβλημα με συμφωνία μοντέλων', 'No problem the model runs agree on') }}<template v-if="singleN">{{ L(`, και ${singleN} από ένα μόνο`, `, and ${singleN} by one run only`) }}</template></p>
        </div>
      </div>

      <p v-if="!why" class="r-note"><Icon name="clock" size="16" />{{ L('Η εξήγηση έρχεται με τον επόμενο νυχτερινό υπολογισμό.', 'The explanation comes with the next night run.') }}</p>
      <template v-else>
        <!-- gr-v1.2: level 1 or no rating, from the snow the runs had; low is not safe -->
        <section v-if="quiet" class="acct-card">
          <h2 class="why-h2">{{ rating === 'no_snow' ? L('Λίγο χιόνι για βαθμίδα', 'Too little snow for a rating') : L('Ήσυχη χιονοκάλυψη', 'A quiet snowpack') }}</h2>
          <p class="hint">{{ rating === 'no_snow'
            ? L('Κανένα πρόβλημα, και τόσο λίγο χιόνι που δεν δίνουμε βαθμίδα (όπως η EAWS «χωρίς βαθμίδα»).', 'No problem, and so little snow that we give no level (as EAWS "no rating").')
            : L('Κανένα πρόβλημα, και τα τρία παρακάτω ισχύουν σε όλες τις πλαγιές και τα μοντέλα: επίπεδο 1.', 'No problem, and all three below hold on every slope in every run: level 1.') }}</p>
          <ul class="why-checks">
            <li v-for="(c, k) in quietChecks" :key="k" :class="{ off: !c.ok }"><Icon :name="c.ok ? 'check' : 'info'" size="16" /><span>{{ c.text }}</span></li>
          </ul>
          <p class="why-p">{{ rating === 'no_snow'
            ? L('Σε τέτοιες μέρες στην Ευρώπη τα δελτία έδωσαν 1 σχεδόν πάντα, ποτέ 3.', 'On days like this in Europe the bulletins said 1 nearly always, never 3.')
            : L('Σε τέτοιες μέρες στην Ευρώπη τα δελτία έδωσαν 1 στις 7 από τις 10, 3 ή περισσότερο σε 2 στις 100.', 'On days like this in Europe the bulletins said 1 on 7 in 10, 3 or more on 2 in 100.') }}</p>
          <p class="rs-field"><Icon name="info" size="16" /><span>{{ t('fcFieldNote') }} <router-link to="/guide">{{ t('guide') }}</router-link></span></p>
        </section>
        <!-- The level table: days like this in the Alps -->
        <section v-if="hist && !quiet" class="acct-card">
          <h2 class="why-h2">{{ L('Μέρες σαν αυτή, στις Άλπεις', 'Days like this, in the Alps') }}</h2>
          <p class="hint">{{ L(`Όταν το μοντέλο βρήκε τα ίδια προβλήματα, έτσι βαθμολόγησαν τη μέρα οι προγνώστες (Euregio, ${R?.built_on?.[0] ?? 2021}–${(R?.built_on?.slice(-1)[0] ?? 2024) % 100}).`,
            `When the model found these same problems, this is how forecasters rated the day (Euregio, ${R?.built_on?.[0] ?? 2021}–${(R?.built_on?.slice(-1)[0] ?? 2024) % 100}).`) }}</p>
          <ChartZoom :title="L('Μέρες σαν αυτή, στις Άλπεις', 'Days like this, in the Alps')">
          <svg :viewBox="`0 0 ${W} 170`" role="img" :aria-label="hist.map((h) => `${h.k}: ${Math.round(h.pct)}%`).join(', ')">
            <line x1="0" :x2="W" y1="140" y2="140" class="why-axis" />
            <g v-for="h in hist" :key="h.k">
              <rect :x="(h.k - 1) * 64 + 14" :y="140 - Math.max(2, (h.pct / histMax) * 116)" width="38" :height="Math.max(2, (h.pct / histMax) * 116)" rx="4"
                :fill="h.k === level ? DANGER_COLORS[level] : '#4a6a88'" />
              <text :x="(h.k - 1) * 64 + 33" :y="132 - (h.pct / histMax) * 116" :class="['why-pct', { on: h.k === level }]">{{ Math.round(h.pct) }}%</text>
              <text :x="(h.k - 1) * 64 + 33" y="160" :class="['why-pct', { on: h.k === level }]">{{ h.k }}</text>
            </g>
          </svg>
          </ChartZoom>
          <p class="why-p">{{ L(`Δίνουμε το επίπεδο που ${Math.round((R?.quantile ?? 0.75) * 4)} στις 4 τέτοιες μέρες έφτασαν ή δεν ξεπέρασαν:`, `We give the level that ${Math.round((R?.quantile ?? 0.75) * 4)} in 4 of those days reached or stayed under:`) }}
            <b>{{ level }}</b>. {{ why.level.n?.toLocaleString(loc()) }} {{ L('ημέρες', 'days') }}.
            <template v-if="why.level.part !== 'cells'">{{ L('Λίγες μέρες με αυτόν ακριβώς τον συνδυασμό: χρησιμοποιήθηκαν όσες είχαν τον ίδιο αριθμό προβλημάτων.', 'Few days with exactly this mix: those with the same number of problems were used.') }}</template></p>
        </section>

        <!-- Each problem: where the runs found it, and the rule's conditions -->
        <section v-for="p in problems" :key="p.type" :class="['why-problem', { faint: !p.agreed }]">
          <div class="why-ph"><ProblemIcon :type="p.type" /><h2 class="why-h2">{{ t(`prob_${p.type}`) }}</h2>
            <span class="why-dots" role="img" :aria-label="`${Math.max(...Object.values(p.runs))} / ${total}`">
              <i v-for="k in total" :key="k" :class="{ on: k <= Math.max(...Object.values(p.runs)) }"></i></span>
          </div>
          <div class="why-row">
            <svg width="120" height="134" viewBox="0 0 120 134" role="img" :aria-label="ASPECTS4.map((a) => `${a} ${p.runs[a]}`).join(', ')">
              <g transform="translate(60 64)">
                <g v-for="(a, i) in ASPECTS4" :key="a" :transform="`rotate(${i * 90})`">
                  <path d="M0 0L-36 -36A51 51 0 0 1 36 -36Z" :fill="rose(p, a) === 'r-on' ? DANGER_COLORS[level] : ROSE_FILL[rose(p, a)]" stroke="#0f2840" stroke-width="2" />
                  <text x="0" y="-26" :transform="`rotate(${-i * 90} 0 -30)`" :class="['why-n', rose(p, a)]">{{ p.runs[a] }}</text>
                </g>
                <text x="0" y="-56" class="why-tick">N</text>
              </g>
              <text x="60" y="130" class="why-tick">{{ L('μοντέλα που το βρήκαν', 'runs that found it') }}</text>
            </svg>
            <ul class="why-checks">
              <li v-for="(c, k) in checks(p)" :key="k" :class="{ off: !c.ok }">
                <Icon :name="c.ok ? 'check' : 'info'" size="16" /><span>{{ c.text }}</span></li>
            </ul>
          </div>
        </section>
        <section v-if="wind" class="why-problem">
          <div class="why-ph"><Icon name="wind" size="24" /><h2 class="why-h2">{{ L('Πλαγιές φορτωμένες από τον άνεμο', 'Wind-loaded slopes') }}</h2></div>
          <div class="why-row">
            <svg width="120" height="134" viewBox="0 0 120 134" role="img" :aria-label="ASPECTS4.map((a) => `${a} ${wind.runs[a]}`).join(', ')">
              <g transform="translate(60 64)">
                <g v-for="(a, i) in ASPECTS4" :key="a" :transform="`rotate(${i * 90})`">
                  <path d="M0 0L-36 -36A51 51 0 0 1 36 -36Z" :fill="wind.loaded.includes(a) ? '#7fb0d9' : wind.runs[a] ? '#4a6a88' : '#1f3a55'" stroke="#0f2840" stroke-width="2" />
                  <text x="0" y="-26" :transform="`rotate(${-i * 90} 0 -30)`" :class="['why-n', wind.loaded.includes(a) ? '' : wind.runs[a] ? 'r-some' : 'r-none']">{{ wind.runs[a] }}</text>
                </g>
                <text x="0" y="-56" class="why-tick">N</text>
              </g>
              <text x="60" y="130" class="why-tick">{{ L('μοντέλα που το βρήκαν', 'runs that found it') }}</text>
            </svg>
            <ul class="why-checks">
              <li><Icon name="check" size="16" /><span>{{ L(`${wind.snow} χλστ. χιόνι (νερό) σε 3 ημέρες και ${wind.hours} ώρες ανέμου πάνω από ${Math.round((R?.wind_ms ?? 7.7) * 3.6)} χλμ/ώ στον ελεύθερο αέρα`, `${wind.snow} mm of snow (water) in 3 days and ${wind.hours} h of wind over ${Math.round((R?.wind_ms ?? 7.7) * 3.6)} km/h in the free air`) }}</span></li>
              <li><Icon name="check" size="16" /><span>{{ wind.loaded.length ? L(`Φορτωμένες: ${wind.loaded.map(ptName).join(', ')} (προς ${wind.lees})`, `Loaded: ${wind.loaded.map(ptName).join(', ')} (towards ${wind.lees})`) : L('Λιγότερα από 2 μοντέλα συμφωνούν σε μια πλαγιά', 'Fewer than 2 runs agree on any slope') }}</span></li>
              <li class="off"><Icon name="info" size="16" /><span>{{ L(`Δείχνει πού φόρτωσε ο άνεμος· δεν μετράει στο επίπεδο (κανόνες ${R?.rules}): ο άνεμος μόνος δεν ξεχωρίζει τις μέρες με συσσωρεύσεις.`, `Shows where the wind loaded the snow; not counted in the level (rules ${R?.rules}): wind alone does not tell wind-slab days apart.`) }}</span></li>
            </ul>
          </div>
        </section>
        <p v-if="band.dormant?.length" class="hint">{{ L(`Ασθενή στρώματα που δεν μετρούν (βαθιά, χωρίς φορτίο ή σε ένα μοντέλο): ${band.dormant.map(ptName).join(', ')}.`,
          `Weak layers not counted (too deep, not loaded, or in one run): ${band.dormant.map(ptName).join(', ')}.`) }}</p>
        <router-link :to="`/snowpack/${id}`" class="btn-sm why-link"><Icon name="pit" size="16" />{{ t('expectedSnowpack') }}</router-link>
      </template>

      <!-- What led here -->
      <section v-if="wdays.length" class="acct-card">
        <h2 class="why-h2">{{ L(`Τι οδήγησε εδώ, στα ${band.height_m} μ.`, `What led here, at ${band.height_m} m`) }}</h2>
        <ChartZoom :title="`${L('Τι οδήγησε εδώ', 'What led here')} · ${band.height_m} m`">
        <div class="why-label">{{ L('Νέο χιόνι ανά ημέρα (εκ.)', 'New snow per day (cm)') }}</div>
        <svg :viewBox="`0 0 ${W} 84`" role="img" :aria-label="wdays.map((d) => `${d.day}: ${Math.round(d.snow)} cm`).join(', ')">
          <line x1="0" :x2="W" y1="70" y2="70" class="why-axis" />
          <g v-for="(d, i) in wdays" :key="d.day">
            <rect v-if="d.snow >= 0.5" :x="i * slot + slot * 0.2" :y="70 - (d.snow / snowMax) * 58" :width="slot * 0.6" :height="(d.snow / snowMax) * 58" rx="3"
              :class="['why-snow', { ahead: !d.past }]" />
            <text v-if="d.snow >= 0.5" :x="(i + 0.5) * slot" :y="66 - (d.snow / snowMax) * 58" class="why-pct">{{ Math.round(d.snow) }}</text>
            <line v-if="d.isDay" :x1="i * slot" :x2="i * slot" y1="0" y2="84" class="why-now" />
          </g>
        </svg>
        <div class="why-label">{{ L('Η υψηλότερη της ημέρας (°C)', 'Warmest of the day (°C)') }}</div>
        <svg :viewBox="`0 0 ${W} 80`" role="img" :aria-label="wdays.map((d) => `${d.day}: ${Math.round(d.tMax)}°`).join(', ')">
          <line x1="0" :x2="W" :y1="tY(0)" :y2="tY(0)" class="why-zero" />
          <text x="0" :y="tY(0) - 3" class="why-tick start">0°</text>
          <polyline :points="wdays.map((d, i) => `${(i + 0.5) * slot},${tY(d.tMax)}`).join(' ')" fill="none" stroke="#ff9900" stroke-width="2" />
          <g v-for="(d, i) in wdays" :key="d.day">
            <circle v-if="d.isDay" :cx="(i + 0.5) * slot" :cy="tY(d.tMax)" r="4" fill="#ff9900" />
            <text :x="(i + 0.5) * slot" y="76" :class="['why-tick', { on: d.isDay }]">{{ d.isDay ? L('Αυτή', 'This day') : new Date(`${d.day}T12:00:00`).getDate() }}</text>
          </g>
        </svg>
        </ChartZoom>
        <router-link :to="`/weather/${id}`" class="btn-sm why-link"><Icon name="snow" size="16" />{{ t('mountainWeather') }}</router-link>
      </section>

      <!-- The run -->
      <section class="why-run">
        <h2 class="why-h2">{{ L('Ο υπολογισμός', 'The run') }}</h2>
        <div v-for="(st, s) in row.bands.setups || {}" :key="s" class="why-setup">
          <span>{{ SETUP[s] || s }}</span><span :class="st?.startsWith('ok') ? 'ok' : 'bad'">{{ st?.startsWith('ok') ? L('έτρεξε', 'ran') : L('δεν έτρεξε', 'did not run') }}</span>
        </div>
        <p class="hint">SNOWPACK 3.7 · {{ L('κανόνες', 'rules') }} {{ R?.rules || row.model?.split(' ')[0] }} · {{ L('επίπεδα', 'levels') }} {{ R?.level_table || band.estimate }} ·
          {{ new Date(row.issued_at).toLocaleString(loc(), { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) }}. {{ t('fcUnderTest') }}</p>
        <router-link to="/rules" class="why-a">{{ L('Πώς δουλεύουν οι κανόνες', 'How the rules work') }}</router-link>
      </section>
    </template>
  </div>
</template>

<style scoped>
.why { display: flex; flex-direction: column; gap: 16px; }
.why-crumb { color: var(--muted); font-size: var(--fs-sm); }
.why-head { display: flex; align-items: center; gap: 14px; }
.why-head .page-title { margin: 0; }
.why-head .hint { margin: 2px 0 0; }
.why-level { width: 56px; height: 56px; flex: none; border-radius: 10px; color: #111; font-weight: 800; font-size: 28px; display: flex; align-items: center; justify-content: center; }
.why-h2 { font-size: var(--fs-md); margin: 0; }
.acct-card > svg { display: block; width: 100%; height: auto; }
.why-axis { stroke: var(--line); }
.why-zero { stroke: var(--muted); stroke-dasharray: 2 3; }
.why-now { stroke: #ffcc33; stroke-dasharray: 3 3; }
.why-pct { font-size: 12px; fill: var(--muted); text-anchor: middle; }
.why-pct.on { fill: var(--text); font-weight: 700; }
.why-p { margin: 6px 0 0; font-size: var(--fs-sm); }
.why-problem { display: flex; flex-direction: column; gap: 10px; border-top: 1px solid var(--line); padding-top: 14px; }
.why-problem.faint { opacity: .7; }
.why-ph { display: flex; align-items: center; gap: 10px; }
.why-ph .why-h2 { flex: 1; font-size: var(--fs-lg); }
.why-dots { display: flex; gap: 4px; }
.why-dots i { width: 10px; height: 10px; border-radius: 5px; background: var(--line); }
.why-dots i.on { background: #ff9900; }
.why-row { display: flex; gap: 12px; align-items: flex-start; }
.why-row svg { flex: none; }
.why-n { font-size: 14px; font-weight: 800; text-anchor: middle; fill: #111; }
.why-n.r-some { fill: var(--text); } .why-n.r-none { fill: var(--muted); font-weight: 400; }
.why-tick { font-size: 11px; fill: var(--muted); text-anchor: middle; }
.why-tick.start { text-anchor: start; }
.why-tick.on { fill: var(--text); font-weight: 700; }
.why-checks { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; font-size: var(--fs-sm); flex: 1; }
.why-checks li { display: flex; gap: 8px; align-items: flex-start; }
.why-checks li :deep(svg) { flex: none; margin-top: 2px; color: #7fd18b; }
.why-checks li.off { color: var(--muted); }
.why-checks li.off :deep(svg) { color: var(--muted); }
.why-label { font-size: var(--fs-xs); color: var(--muted); margin: 8px 0 2px; }
.why-snow { fill: #e8f0f6; } .why-snow.ahead { fill: #6f8aa3; }
.why-link { margin-top: 8px; display: inline-flex; align-items: center; gap: 6px; text-decoration: none; align-self: flex-start; }
.why-run { display: flex; flex-direction: column; gap: 6px; }
.why-setup { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid var(--line); font-size: var(--fs-sm); }
.why-setup .ok { color: #7fd18b; } .why-setup .bad { color: #ff7a7a; }
.why-a { font-weight: 600; text-decoration: none; }
</style>
