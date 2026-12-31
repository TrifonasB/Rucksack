<!-- The expected snowpack under test (forecast mock-ups 3.1 and 3.2): a range's modelled profiles from
     the forecast job (migration 0012), signed-in testers only. A grid of the model points (2 or 3
     heights × N, E, S, W) with the snow depth and a mark where the model has a weak layer; the chosen point's
     profile below, simple (hand-hardness bars) or expert (the standard chart with grain colours).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref, watch } from 'vue'
import { slopeBands } from '../lib/danger.js'
import { lang, t } from '../lib/i18n.js'
import { loadRanges, rangeName } from '../lib/ranges.js'
import { structuralSigns } from '../lib/signs.js'
import { session, supabase } from '../lib/supabase.js'
import Icon from '../components/Icon.vue'
import PitProfile from '../components/PitProfile.vue'
import RangePlan from '../components/RangePlan.vue'
import SeasonChart from '../components/SeasonChart.vue'
import SnowProfileChart from '../components/SnowProfileChart.vue'
import ChartZoom from '../components/ChartZoom.vue'
import WarnMark from '../components/WarnMark.vue'

const props = defineProps({ id: String })
const ASPECTS = ['N', 'E', 'S', 'W']

const range = ref(null)
loadRanges().then((g) => { range.value = g.features.find((f) => f.properties.id === props.id) || null }).catch(() => {})

// One row per reading day (latest issued kept), today first
const days = ref([])
const loading = ref(true)
const error = ref('')
async function load() {
  loading.value = true
  error.value = ''
  days.value = []
  if (!session.value) { loading.value = false; return }
  const since = new Date()
  since.setUTCHours(0, 0, 0, 0)
  const { data, error: e } = await supabase.from('model_profiles')
    .select('valid_at, issued_at, model, split_m, slopes')
    .eq('range_id', props.id).gte('valid_at', since.toISOString())
    .order('issued_at', { ascending: false }).limit(40)
  loading.value = false
  if (e) { error.value = e.message; return }
  const seen = new Set()
  days.value = (data || []).filter((r) => !seen.has(r.valid_at) && seen.add(r.valid_at))
    .sort((a, b) => new Date(a.valid_at) - new Date(b.valid_at))
}
watch(session, load, { immediate: true })

// The season so far for each slope (mock-up 3.3, migration 0017): one row a range, loaded with the page
const season = ref(null)
async function loadSeason() {
  season.value = null
  if (!session.value) return
  const { data } = await supabase.from('model_seasons').select('issued_at, slopes, precip').eq('range_id', props.id).maybeSingle()
  season.value = data || null
}
watch(session, () => loadSeason().catch(() => {}), { immediate: true })
const seasonOf = computed(() => {
  const s = season.value, p = pick.value
  const sl = s?.slopes?.find((x) => x.band === p.band && x.aspect === p.aspect)
  return sl ? { days: sl.days, precip: s.precip?.[String(sl.height_m)] || {} } : null
})

const dayIdx = ref(0)
const day = computed(() => days.value[Math.min(dayIdx.value, days.value.length - 1)] || null)
const fmtDay = (iso) => new Date(iso).toLocaleDateString(lang.value === 'en' ? 'en-GB' : 'el-GR', { weekday: 'short', day: 'numeric', timeZone: 'Europe/Athens' })
const fmtWhen = (iso) => new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
  { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })

// The grid: high band on top, as on the mountain
const pick = ref({ band: 'high', aspect: 'N' })
const slopeOf = (band, aspect) => day.value?.slopes.find((s) => s.band === band && s.aspect === aspect) || null
// One row per model point (2 or 3), named by its height (author, 2026-12-30: no "above / below 1800")
const bands = computed(() => (day.value ? slopeBands(day.value.slopes).map((x) => ({ band: x.k, label: `${x.height} m` })) : []))
// A point's mark: a weak layer the model counts (red), else a dormant one or a layering sign (yellow)
function markOf(s) {
  if (!s?.layers?.length) return 0
  if (s.layers.some((l) => l.weak)) return 2
  if (s.layers.some((l) => l.dormant)) return 1 // gr-v1: a weak layer there, not loaded or out of reach
  return Math.max(0, ...[...structuralSigns(s.layers).values()].map((v) => v.sign))
}
const marks = computed(() => Object.fromEntries((day.value?.slopes || []).map((s) => [`${s.band}-${s.aspect}`, markOf(s)])))
const slope = computed(() => slopeOf(pick.value.band, pick.value.aspect))
const weakLayers = computed(() => (slope.value?.layers || []).filter((l) => l.weak || l.dormant))

const expert = ref(localStorage.getItem('snowpackExpert') === '1')
watch(expert, (v) => { try { localStorage.setItem('snowpackExpert', v ? '1' : '0') } catch { /* private mode */ } })
</script>

<template>
  <div class="acct msp">
    <h1 class="page-title">{{ t('expectedSnowpack') }}<template v-if="range"> · {{ rangeName(range, lang) }}</template></h1>
    <p class="fc-test"><Icon name="alert" size="14" />{{ t('fcUnderTest') }}</p>

    <p v-if="!session" class="r-note"><Icon name="user" size="16" />{{ t('dangerSignIn') }}</p>
    <p v-else-if="loading" class="hint">{{ t('loading') }}</p>
    <p v-else-if="error" class="r-banner err"><Icon name="alert" size="16" />{{ error }}</p>
    <p v-else-if="!days.length" class="r-note"><Icon name="clock" size="16" />{{ t('noProfilesYet') }}</p>

    <template v-else>
      <div v-if="days.length > 1" class="fc-days" role="tablist">
        <button v-for="(d, i) in days" :key="d.valid_at" role="tab" :aria-selected="dayIdx === i" :class="{ on: dayIdx === i }"
          @click="dayIdx = i">{{ fmtDay(d.valid_at) }}</button>
      </div>
      <p class="hint">{{ t('profileAt') }} {{ fmtWhen(day.valid_at) }}</p>

      <!-- 3.1: the 8 model points -->
      <table class="msp-grid">
        <thead><tr><th></th><th v-for="a in ASPECTS" :key="a">{{ a }}</th></tr></thead>
        <tbody>
          <tr v-for="b in bands" :key="b.band">
            <th scope="row">{{ b.label }}</th>
            <td v-for="a in ASPECTS" :key="a">
              <button :class="['msp-cell', { on: pick.band === b.band && pick.aspect === a }]" :aria-pressed="pick.band === b.band && pick.aspect === a"
                @click="pick = { band: b.band, aspect: a }">
                <b>{{ slopeOf(b.band, a) ? Math.round(slopeOf(b.band, a).hs) : '–' }}</b><small>cm</small>
                <WarnMark v-if="markOf(slopeOf(b.band, a))" :level="markOf(slopeOf(b.band, a))" size="14" class="msp-mark" />
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <p class="hint msp-key"><WarnMark :level="2" size="12" /> {{ t('mspWeak') }} · <WarnMark :level="1" size="12" /> {{ t('mspLayering') }}</p>

      <!-- The range, north up, with a pin per model point and the chosen point's ground shaded -->
      <RangePlan v-if="range" :feature="range" :points="day.slopes" :pick="pick" :marks="marks"
        @pick="pick = $event" />

      <!-- 3.2: the chosen point's profile -->
      <section v-if="slope" class="acct-card">
        <div class="msp-head">
          <strong>{{ slope.height_m }} m · {{ slope.aspect }} · 30° · {{ Math.round(slope.hs) }} cm</strong>
          <div class="fc-days msp-mode" role="group">
            <button :class="{ on: !expert }" :aria-pressed="!expert" @click="expert = false">{{ t('modeSimple') }}</button>
            <button :class="{ on: expert }" :aria-pressed="expert" @click="expert = true">{{ t('modeExpert') }}</button>
          </div>
        </div>
        <p v-if="!slope.layers.length" class="hint">{{ t('mspNoSnow') }}</p>
        <template v-else>
          <ChartZoom :title="`${slope.height_m} m · ${slope.aspect} · 30°`">
            <div v-if="expert" class="msp-paper"><SnowProfileChart :layers="slope.layers" :tests="[]" :temps="slope.temps" :hs="slope.hs" /></div>
            <PitProfile v-else :layers="slope.layers" :tests="[]" :temps="slope.temps" :hs="slope.hs" />
          </ChartZoom>
          <ul v-if="weakLayers.length" class="msp-weak">
            <li v-for="(l, i) in weakLayers" :key="i"><WarnMark :level="l.weak ? 2 : 1" size="14" />
              {{ t(l.weak ? 'mspWeakAt' : 'mspDormantAt') }} {{ Math.round(l.depthTop) }} cm · {{ [l.grainFormPrimary, l.grainFormSecondary].filter(Boolean).join('/') }}<template
                v-if="l.grainSize?.avg"> {{ l.grainSize.avg }} mm</template> · {{ l.hardness }}</li>
          </ul>
        </template>
        <p class="hint">{{ t('mspAbout') }}</p>
      </section>

      <!-- 3.3: how the chosen point's snowpack was built since 1 October -->
      <section v-if="slope" class="acct-card">
        <strong>{{ t('seasonTitle') }} · {{ slope.height_m }} m · {{ slope.aspect }}</strong>
        <SeasonChart v-if="seasonOf" :days="seasonOf.days" :precip="seasonOf.precip" />
        <p v-else class="hint">{{ t('seasonNone') }}</p>
      </section>
    </template>
  </div>
</template>

<style scoped>
.msp-grid { width: 100%; border-collapse: separate; border-spacing: 4px; margin: 4px 0; }
.msp-grid th { font-size: var(--fs-sm); font-weight: 600; text-align: center; }
.msp-grid th[scope='row'] { text-align: left; width: 18%; line-height: 1.2; white-space: nowrap; }
.msp-grid th small { display: block; font-weight: 400; }
.msp-cell { position: relative; width: 100%; min-height: 52px; border-radius: 10px; border: 1px solid var(--line);
  background: transparent; color: var(--text); font: inherit; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.msp-cell b { font-size: var(--fs-md); }
.msp-cell small { font-size: 11px; color: var(--muted); }
.msp-cell.on { border-color: var(--accent); box-shadow: inset 0 0 0 2px var(--accent); }
.msp-mark { position: absolute; top: 4px; right: 4px; }
.msp-key { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.msp-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
.msp-mode { margin: 0; }
/* The standard chart keeps the printed sheet's colours, so it sits on paper */
.msp-paper { background: #fff; color: #15202b; border-radius: 8px; padding: 6px; margin: 8px 0; overflow-x: auto; }
.msp-paper :deep(svg) { min-width: 560px; }
.msp-weak { list-style: none; padding: 0; margin: 6px 0; }
.msp-weak li { display: flex; align-items: center; gap: 6px; font-size: var(--fs-sm); padding: 3px 0; }
</style>
