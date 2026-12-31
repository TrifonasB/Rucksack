<!-- Model vs field (author, 2026-12-31: "go on with the comparisons as discussed above"): the test forecast
     and the modelled snowpack against the testers' reports (lib/scorecard.js). For the author, from the
     menu (reviewers); any signed-in user may open it, as the forecasts. Counts only: nothing here changes
     the model (its rules are the author's, changed through a test).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref, watch } from 'vue'
import { lang, t } from '../lib/i18n.js'
import { session } from '../lib/supabase.js'
import { loadRanges, rangeName } from '../lib/ranges.js'
import { forecastCard, loadChecks, loadPits, pitCard } from '../lib/scorecard.js'
import { aspect4 } from '../lib/modelMatch.js'
import Icon from '../components/Icon.vue'

const L = (el, en) => (lang.value === 'en' ? en : el)
const LIVE_START = '2027-01-02' // live testing; earlier reports were test data and were deleted (31 Dec)

const period = ref('d7')
const lead = ref(0)
const sinceDay = computed(() => {
  if (period.value === 'live') return LIVE_START
  const d = new Date(Date.now() - (period.value === 'd7' ? 7 : 30) * 864e5)
  return d.toLocaleDateString('en-CA', { timeZone: 'Europe/Athens' })
})

const names = ref({})
loadRanges().then((fc) => { names.value = Object.fromEntries(fc.features.map((f) => [f.properties.id, f])) }).catch(() => {})
const rname = (id) => (names.value[id] ? rangeName(names.value[id], lang.value) : id)

const checks = ref(null), pits = ref(null), error = ref(null), busy = ref(false)
async function load() {
  if (!session.value) return
  busy.value = true; error.value = null
  try {
    const [c, p] = await Promise.all([loadChecks(sinceDay.value, lead.value), loadPits(sinceDay.value)])
    checks.value = c; pits.value = p
  } catch (e) { error.value = e.message } finally { busy.value = false }
}
watch([sinceDay, lead, session], load, { immediate: true })

const fc = computed(() => (checks.value ? forecastCard(checks.value) : null))
const pc = computed(() => (pits.value ? pitCard(pits.value) : null))
const versions = computed(() => [...new Set((checks.value || []).map((r) => String(r.model || '').split(' ')[0]).filter(Boolean))])
const pct = (a, n) => (n ? `${Math.round((100 * a) / n)} %` : '–')
const cm = (v) => (v == null ? '–' : `${v > 0 ? '+' : ''}${Math.round(v)} cm`)
const fmtDay = (d) => new Date(`${d}T12:00:00`).toLocaleDateString(lang.value === 'en' ? 'en-GB' : 'el-GR', { weekday: 'short', day: 'numeric', month: 'short' })
const lvl = (r) => r.model_level ?? '–'
const bandName = (b) => ({ low: L('χαμηλά', 'low'), mid: L('μέση', 'middle'), high: L('ψηλά', 'high') })[b] || b
const signsName = (s) => ({ none: L('κανένα', 'none'), few: L('λίγα', 'few'), several: L('αρκετά', 'several'), many: L('πολλά', 'many') })[s] || '–'
const whyName = (w) => ({ outside: L('εκτός οροσειράς μοντέλου', 'outside the model ranges'), spot: L('χωρίς υψόμετρο ή προσανατολισμό', 'no height or aspect'),
  norun: L('χωρίς τρέξιμο του μοντέλου εκείνη τη μέρα', 'no model run that day') })[w] || ''
</script>

<template>
  <div class="acct sc">
    <h1 class="page-title">{{ L('Μοντέλο και πεδίο', 'Model vs field') }}</h1>
    <p class="hint">{{ L('Η δοκιμαστική πρόγνωση και το μοντέλο χιονιού δίπλα στις αναφορές των δοκιμαστών. Μόνο μετρήσεις· τίποτα εδώ δεν αλλάζει το μοντέλο.',
      'The test forecast and the snowpack model beside the testers\' reports. Counts only; nothing here changes the model.') }}</p>

    <p v-if="!session" class="r-note"><Icon name="user" size="16" />{{ t('dangerSignIn') }}</p>
    <template v-else>
      <div class="sc-pick">
        <div class="seg-mini" role="radiogroup">
          <button v-for="p in [['d7', L('7 μέρες', '7 days')], ['d30', L('30 μέρες', '30 days')], ['live', L('Από την έναρξη', 'Since the start')]]" :key="p[0]"
            :class="{ on: period === p[0] }" role="radio" :aria-checked="period === p[0]" @click="period = p[0]">{{ p[1] }}</button>
        </div>
        <div class="seg-mini" role="radiogroup" :aria-label="L('Πρόγνωση εκδομένη', 'Forecast issued')">
          <button v-for="n in [0, 1, 2, 3]" :key="n" :class="{ on: lead === n }" role="radio" :aria-checked="lead === n" @click="lead = n">
            {{ n === 0 ? L('ίδια μέρα', 'same day') : L(`${n} μέρ. πριν`, `${n} d before`) }}</button>
        </div>
      </div>
      <p v-if="versions.length" class="fine">{{ L('Κανόνες', 'Rules') }}: {{ versions.join(', ') }}</p>
      <p v-if="busy" class="hint">{{ L('Φόρτωση…', 'Loading…') }}</p>
      <p v-if="error" class="status err">{{ error }}</p>

      <!-- The forecast -->
      <section v-if="fc" class="acct-card">
        <h2 class="sc-h">{{ L('Η πρόγνωση', 'The forecast') }}</h2>
        <p v-if="!fc.bandDays" class="hint">{{ L('Καμία αναφορά σε οροσειρά του μοντέλου σε αυτή την περίοδο.', 'No reports in a model range in this period.') }}</p>
        <template v-else>
          <p class="fine">{{ L(`${fc.bandDays} ζώνες-μέρες με αναφορές, σε ${fc.days} μέρες.`, `${fc.bandDays} band-days with reports, on ${fc.days} days.`) }}</p>

          <h3 class="sc-h3">{{ L('Επίπεδο, απέναντι στη γνώμη των ειδικών', 'Level, against the experts\' opinions') }}</h3>
          <p v-if="!fc.level.n" class="hint">{{ L('Καμία γνώμη ειδικού ακόμα.', 'No expert opinions yet.') }}</p>
          <div v-else class="sc-nums">
            <div><b>{{ fc.level.n }}</b><span>{{ L('ζώνες-μέρες', 'band-days') }}</span></div>
            <div><b>{{ pct(fc.level.same, fc.level.n) }}</b><span>{{ L('ίδιο', 'same') }}</span></div>
            <div><b>{{ pct(fc.level.near, fc.level.n) }}</b><span>{{ L('±1', 'within one') }}</span></div>
            <div><b>{{ fc.level.lower }}</b><span>{{ L('μοντέλο χαμηλότερα', 'model lower') }}</span></div>
            <div><b>{{ fc.level.higher }}</b><span>{{ L('μοντέλο ψηλότερα', 'model higher') }}</span></div>
          </div>
          <ul v-if="fc.level.lowByTwo.length" class="sc-list warn">
            <li v-for="r in fc.level.lowByTwo" :key="r.range_id + r.day + r.band">{{ rname(r.range_id) }} · {{ fmtDay(r.day) }} · {{ bandName(r.band) }}:
              {{ L('μοντέλο', 'model') }} {{ lvl(r) }}, {{ L('ειδικοί', 'experts') }} {{ r.opinion_levels.join(', ') }}</li>
          </ul>

          <h3 class="sc-h3">{{ L('Ήσυχες μέρες με σημάδια αστάθειας', 'Quiet days with signs of instability') }}</h3>
          <p class="fine">{{ L('Επίπεδο 1 ή χωρίς βαθμίδα, ενώ αναφορές είδαν whumpf, ρωγμές ή χιονοστιβάδες. Ο βασικός έλεγχος ασφάλειας του κανόνα του 1.',
            'Level 1 or no rating, while reports saw whumpfs, cracks or avalanches. The main safety check of the level-1 rule.') }}</p>
          <div class="sc-nums">
            <div><b>{{ fc.safety.quietWithSigns.length }} / {{ fc.safety.quiet }}</b><span>{{ L('ήσυχες με σημάδια', 'quiet with signs') }}</span></div>
            <div><b>{{ fc.safety.ratedWithSigns }} / {{ fc.safety.rated }}</b><span>{{ L('2+ με σημάδια', '2+ with signs') }}</span></div>
          </div>
          <ul v-if="fc.safety.quietWithSigns.length" class="sc-list warn">
            <li v-for="r in fc.safety.quietWithSigns" :key="r.range_id + r.day + r.band">{{ rname(r.range_id) }} · {{ fmtDay(r.day) }} · {{ bandName(r.band) }}:
              {{ L('μοντέλο', 'model') }} {{ lvl(r) }} · {{ r.seen_signs }} {{ L('με σημάδια', 'with signs') }}, {{ r.avalanche_reports }} {{ L('με χιονοστιβάδες', 'with avalanches') }}</li>
          </ul>

          <template v-if="fc.problems.length">
            <h3 class="sc-h3">{{ L('Προβλήματα', 'Problems') }}</h3>
            <p class="fine">{{ L('Όπου ειδικός έδωσε γνώμη.', 'Where an expert gave an opinion.') }}</p>
            <table class="sc-table">
              <thead><tr><th></th><th>{{ L('και οι δύο', 'both') }}</th><th>{{ L('μόνο μοντέλο', 'model only') }}</th><th>{{ L('μόνο πεδίο', 'field only') }}</th></tr></thead>
              <tbody><tr v-for="p in fc.problems" :key="p.type"><th>{{ t(`prob_${p.type}`) }}</th><td>{{ p.both }}</td><td>{{ p.model }}</td><td>{{ p.field }}</td></tr></tbody>
            </table>
          </template>

          <h3 class="sc-h3">{{ L('Ανά οροσειρά', 'By range') }}</h3>
          <table class="sc-table">
            <thead><tr><th></th><th>{{ L('μέρες', 'days') }}</th><th>{{ L('αναφορές', 'reports') }}</th><th>{{ L('σημάδια', 'signs') }}</th><th>{{ L('χιονοτομές', 'pits') }}</th></tr></thead>
            <tbody><tr v-for="r in fc.ranges" :key="r.range_id"><th>{{ rname(r.range_id) }}</th><td>{{ r.days }}</td><td>{{ r.reports }}</td><td>{{ r.signs }}</td><td>{{ r.pits }}</td></tr></tbody>
          </table>
          <p class="fine">{{ L('Μια αναφορά χωρίς υψόμετρο μετρά σε κάθε ζώνη της οροσειράς της.', 'A report without a height counts in every band of its range.') }}</p>
        </template>
      </section>

      <!-- The snowpack -->
      <section v-if="pc" class="acct-card">
        <h2 class="sc-h">{{ L('Χιονοτομές και μοντέλο χιονιού', 'Pits and the snowpack model') }}</h2>
        <p v-if="!pc.pits" class="hint">{{ L('Καμία δημοσιευμένη χιονοτομή σε αυτή την περίοδο.', 'No published pits in this period.') }}</p>
        <template v-else>
          <p class="fine">{{ L(`${pc.matched} από ${pc.pits} χιονοτομές δίπλα σε σημείο του μοντέλου (ίδια ζώνη, πλησιέστερος προσανατολισμός, ίδια μέρα).`,
            `${pc.matched} of ${pc.pits} pits beside a model point (same band, nearest aspect, same day).`) }}
            <template v-if="pc.pits > pc.matched">{{ L('Χωρίς ζεύγος', 'Unpaired') }}:
              {{ [pc.unmatched.outside && `${pc.unmatched.outside} ${whyName('outside')}`, pc.unmatched.spot && `${pc.unmatched.spot} ${whyName('spot')}`,
                  pc.unmatched.norun && `${pc.unmatched.norun} ${whyName('norun')}`].filter(Boolean).join(' · ') }}</template></p>
          <template v-if="pc.matched">
            <h3 class="sc-h3">{{ L('Ύψος χιονιού (μοντέλο μείον χιονοτομή)', 'Snow depth (model minus pit)') }}</h3>
            <div class="sc-nums">
              <div><b>{{ pc.hs.n }}</b><span>{{ L('χιονοτομές με ύψος', 'pits with a depth') }}</span></div>
              <div><b>{{ cm(pc.hs.median) }}</b><span>{{ L('διάμεσος', 'median') }}</span></div>
              <div><b>{{ cm(pc.hs.mean) }}</b><span>{{ L('μέσος όρος', 'mean') }}</span></div>
            </div>

            <h3 class="sc-h3">{{ L('Κρίσιμα στρώματα', 'Key layers') }}</h3>
            <p class="fine">{{ L('Επίμονοι κόκκοι και κρούστες, όπως στη σύγκριση κάθε αναφοράς.', 'Persistent grains and crusts, as in each report\'s comparison.') }}</p>
            <div class="sc-nums">
              <div><b>{{ pc.layers.agree }}</b><span>{{ L('συμφωνούν', 'agree') }}</span></div>
              <div><b>{{ pc.layers.partly }}</b><span>{{ L('εν μέρει', 'partly') }}</span></div>
              <div><b>{{ pc.layers.not }}</b><span>{{ L('όχι στο μοντέλο', 'not in the model') }}</span></div>
              <div><b>{{ pc.layers.onlyModel }}</b><span>{{ L('μόνο στο μοντέλο', 'only in the model') }}</span></div>
            </div>

            <h3 class="sc-h3">{{ L('Επίμονο ασθενές στρώμα σε 18–94 εκ.', 'Persistent weak layer at 18–94 cm') }}</h3>
            <p class="fine">{{ L('Χιονοτομή: FC, DH ή SH με την κορυφή του σε 18–94 εκ. Μοντέλο: στρώμα που σημειώνει ως ασθενές στο ίδιο βάθος.',
              'Pit: FC, DH or SH with its top 18–94 cm down. Model: a layer it marks as weak at that depth.') }}</p>
            <table class="sc-table sc-grid">
              <thead><tr><th></th><th>{{ L('μοντέλο: ναι', 'model: yes') }}</th><th>{{ L('μοντέλο: όχι', 'model: no') }}</th></tr></thead>
              <tbody>
                <tr><th>{{ L('χιονοτομή: ναι', 'pit: yes') }}</th><td>{{ pc.weak.both }}</td><td class="bad">{{ pc.weak.pitOnly }}</td></tr>
                <tr><th>{{ L('χιονοτομή: όχι', 'pit: no') }}</th><td>{{ pc.weak.modelOnly }}</td><td>{{ pc.weak.neither }}</td></tr>
              </tbody>
            </table>

            <h3 class="sc-h3">{{ L('Τεστ σταθερότητας και ασθενές στρώμα του μοντέλου', 'Stability tests and the model\'s weak layer') }}</h3>
            <p class="fine">{{ L('Χιονοτομή: αρκετά ή πολλά σημάδια αστάθειας από τα τεστ (όπως στην αναφορά). Μόνο χιονοτομές με αποτέλεσμα τεστ ή στρώματα που βαθμολογούνται.',
              'Pit: several or many signs of instability from its tests (as on the report). Only pits with a test result or scorable layers.') }}</p>
            <p v-if="!pc.tests.n" class="hint">{{ L('Καμία ακόμα.', 'None yet.') }}</p>
            <table v-else class="sc-table sc-grid">
              <thead><tr><th></th><th>{{ L('μοντέλο: ασθενές', 'model: weak') }}</th><th>{{ L('μοντέλο: όχι', 'model: no') }}</th></tr></thead>
              <tbody>
                <tr><th>{{ L('τεστ: σημάδια', 'tests: signs') }}</th><td>{{ pc.tests.both }}</td><td class="bad">{{ pc.tests.pitOnly }}</td></tr>
                <tr><th>{{ L('τεστ: λίγα ή κανένα', 'tests: few or none') }}</th><td>{{ pc.tests.modelOnly }}</td><td>{{ pc.tests.neither }}</td></tr>
              </tbody>
            </table>
          </template>

          <h3 class="sc-h3">{{ L('Οι χιονοτομές', 'The pits') }}</h3>
          <ul class="sc-pits">
            <li v-for="r in pits" :key="r.o.id">
              <router-link :to="`/obs/${r.o.id}`">{{ fmtDay(r.o.observed_at.slice(0, 10)) }} · {{ r.range ? rangeName(r.range, lang) : '–' }}
                · {{ r.o.elevation_m != null ? `${Math.round(r.o.elevation_m)} m` : '–' }} {{ aspect4(r.o.aspect_deg) || '' }}</router-link>
              <span v-if="r.slope" class="fine">HS {{ r.o.total_depth_cm ?? '–' }} / {{ L('μοντέλο', 'model') }} {{ Math.round(r.slope.hs) }} cm
                <template v-if="r.cmp"> · {{ r.cmp.agree }}✓ {{ r.cmp.partly }}~ {{ r.cmp.not }}✕</template>
                · {{ L('σημάδια', 'signs') }} {{ signsName(r.signs) }} · {{ L('ασθενές μοντ.', 'model weak') }} {{ r.modelWeak ? '✓' : '–' }}</span>
              <span v-else class="fine">{{ whyName(r.why) }}</span>
            </li>
          </ul>
        </template>
      </section>
    </template>
  </div>
</template>

<style scoped>
.sc .acct-card { margin-top: 12px; }
.sc-pick { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 4px; }
.sc-h { margin: 0 0 4px; font-size: var(--fs-lg); }
.sc-h3 { margin: 14px 0 4px; font-size: var(--fs-sm); }
.sc-nums { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 6px; }
.sc-nums div { flex: 1 1 70px; background: var(--bg); border-radius: 10px; padding: 8px; text-align: center; }
.sc-nums b { display: block; font-size: var(--fs-lg); }
.sc-nums span { font-size: var(--fs-2xs); color: var(--muted); }
.sc-list { margin: 6px 0 0; padding-left: 18px; font-size: var(--fs-xs); }
.sc-list.warn li::marker { color: #ff8a80; }
.sc-table { width: 100%; border-collapse: collapse; margin-top: 6px; font-size: var(--fs-xs); }
.sc-table th, .sc-table td { padding: 5px 6px; border-bottom: 1px solid var(--line); text-align: right; }
.sc-table th:first-child { text-align: left; font-weight: 500; }
.sc-table thead th { color: var(--muted); font-weight: 500; }
.sc-grid td { text-align: center; font-weight: 600; }
.sc-grid td.bad { color: #ff8a80; }
.sc-pits { list-style: none; margin: 6px 0 0; padding: 0; display: grid; gap: 8px; font-size: var(--fs-sm); }
.sc-pits li { display: grid; gap: 2px; }
</style>
