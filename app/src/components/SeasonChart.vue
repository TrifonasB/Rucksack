<!-- "How it was built" (forecast mock-up 3.3): one model slope's snowpack day by day since 1 October,
     each day's column coloured by grain (IACS colours), the weak layers outlined and named with the day
     they were buried, and under it each day's snow and rain at that height. Data: model_seasons
     (migration 0017). A model, not a measurement: the page says so above it.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref, watch } from 'vue'
import { lang, t } from '../lib/i18n.js'
import { GRAIN, grainBase } from '../lib/profile.js'

const props = defineProps({
  days: Object, // { 'YYYY-MM-DD': [hs, [[top, grain, weak], ...]] }
  precip: Object, // { 'YYYY-MM-DD': [snow mm, rain mm] }
})
const PERIODS = [['week', 7], ['month', 31], ['season', 999]]
const period = ref(localStorage.getItem('seasonPeriod') || 'month')
watch(period, (v) => { try { localStorage.setItem('seasonPeriod', v) } catch { /* private mode */ } })

const W = 360, X0 = 34, X1 = 354, Y0 = 16, Y1 = 236, P0 = 250, P1 = 284
const all = computed(() => Object.keys(props.days || {}).sort())
const shown = computed(() => all.value.slice(-(PERIODS.find(([k]) => k === period.value)?.[1] ?? 31)))
const top = computed(() => {
  const m = Math.max(20, ...shown.value.map((d) => props.days[d][0]))
  return Math.ceil(m / 20) * 20
})
const colW = computed(() => (X1 - X0) / Math.max(1, shown.value.length))
const yOf = (cm) => Y1 - (cm / top.value) * (Y1 - Y0)
const xOf = (i) => X0 + i * colW.value
const colour = (g) => GRAIN[grainBase(g)]?.c || '#b8c2cc'

// One rect per day and segment, bottom to top; weak segments also outlined
const rects = computed(() => shown.value.flatMap((d, i) => {
  let below = 0
  return props.days[d][1].map(([tp, g, weak]) => {
    const r = { x: xOf(i), w: colW.value + 0.3, y: yOf(tp), h: Math.max(0.6, yOf(below) - yOf(tp)), fill: colour(g), weak, key: `${d}-${tp}` }
    below = tp
    return r
  })
}))

// The weak layers of the last day, each followed back to when it lay at the surface: that is the day it
// was buried. A segment's height only sinks over time, so going back it is the weak (or same-grain)
// segment nearest above its height on each earlier day.
const weakLayers = computed(() => {
  const ds = all.value
  if (!ds.length) return []
  const last = props.days[ds.at(-1)]
  const out = []
  let below = 0
  for (const [tp, g, weak] of last[1]) {
    if (weak && !out.some((w) => Math.abs(w.top - tp) < 3)) {
      let h = tp, buried = null
      for (let i = ds.length - 2; i >= 0; i--) {
        const [hs, col] = props.days[ds[i]]
        const seg = col.filter(([t2, g2, w2]) => (w2 || grainBase(g2) === grainBase(g)) && t2 >= h - 3)
          .sort((a, b) => a[0] - b[0])[0]
        if (!seg) { buried = ds[i + 1]; break }
        if (hs - seg[0] < 3) { buried = ds[i + 1]; break } // at the surface: buried the day after
        h = seg[0]
      }
      out.push({ top: tp, bottom: below, grain: g, buried })
    }
    below = tp
  }
  return out.reverse().map((w, k) => ({ ...w, name: `${t('seasonWl')}${k + 1}` })) // the newest first
})
const fmt = (iso) => new Date(`${iso}T12:00:00Z`).toLocaleDateString(lang.value === 'en' ? 'en-GB' : 'el-GR', { day: 'numeric', month: 'numeric' })

// Snow and rain bars (water equivalent), scaled to the period's wettest day
const bars = computed(() => {
  const vals = shown.value.map((d) => props.precip?.[d] || [0, 0])
  const m = Math.max(10, ...vals.map(([s, r]) => s + r))
  return vals.map(([s, r], i) => ({ x: xOf(i) + colW.value * 0.15, w: Math.max(0.8, colW.value * 0.7),
    hs: (s / m) * (P1 - P0), hr: (r / m) * (P1 - P0), key: shown.value[i] }))
})
const ticks = computed(() => {
  const n = shown.value.length, step = n <= 8 ? 1 : n <= 31 ? 7 : 30
  return shown.value.map((d, i) => ({ d, i })).filter(({ i }) => (n - 1 - i) % step === 0).map(({ d, i }) => ({ x: xOf(i) + colW.value / 2, label: fmt(d) }))
})
const yTicks = computed(() => [0, 0.25, 0.5, 0.75, 1].map((f) => Math.round(top.value * f)))

// Events, newest first: weak layers buried, snowfalls of 10 mm water or more, rain of 3 mm or more
const events = computed(() => {
  const list = weakLayers.value.filter((w) => w.buried && shown.value.includes(w.buried))
    .map((w) => ({ d: w.buried, weak: true, text: `${w.name} · ${w.grain} ${t('seasonBuried')}` }))
  for (const d of shown.value) {
    const [s, r] = props.precip?.[d] || [0, 0]
    if (s >= 10) list.push({ d, text: `${t('seasonSnow')} ${Math.round(s)} mm` })
    if (r >= 3) list.push({ d, text: `${t('seasonRain')} ${Math.round(r)} mm` })
  }
  return list.sort((a, b) => (a.d < b.d ? 1 : -1)).slice(0, 8)
})
const hsNow = computed(() => (all.value.length ? Math.round(props.days[all.value.at(-1)][0]) : null))
</script>

<template>
  <div class="sc">
    <div class="sc-head">
      <div class="fc-days sc-period" role="radiogroup" :aria-label="t('seasonPeriod')">
        <button v-for="[k] in PERIODS" :key="k" role="radio" :aria-checked="period === k" :class="{ on: period === k }"
          @click="period = k">{{ t(`season_${k}`) }}</button>
      </div>
      <span v-if="hsNow != null" class="hint">HS {{ hsNow }} cm</span>
    </div>
    <div class="sc-paper">
      <svg :viewBox="`0 0 ${W} 300`" role="img" :aria-label="t('seasonAlt')">
        <g stroke="#e3e7eb"><path v-for="v in yTicks" :key="v" :d="`M${X0} ${yOf(v)}H${X1}`" /></g>
        <g font-size="10" fill="#5b6b7a" text-anchor="end">
          <text v-for="v in yTicks" :key="v" :x="X0 - 4" :y="yOf(v) + 3">{{ v }}</text>
          <text :x="X0 - 4" :y="Y0 - 6">cm</text>
        </g>
        <rect v-for="r in rects" :key="r.key" :x="r.x" :y="r.y" :width="r.w" :height="r.h" :fill="r.fill" />
        <!-- Today's weak layers named at the right edge, with the day each was buried; every day's weak
             segments are shaded red in the columns -->
        <template v-for="w in weakLayers" :key="w.name">
          <text :x="X1 - 4" :y="yOf(w.top) - 3" font-size="10" font-weight="700" fill="#c62828" text-anchor="end">
            {{ w.name }}<tspan v-if="w.buried"> · {{ fmt(w.buried) }}</tspan></text>
        </template>
        <g v-for="r in rects.filter((x) => x.weak)" :key="'w' + r.key">
          <rect :x="r.x" :y="r.y" :width="r.w" :height="Math.max(1.2, r.h)" fill="#c62828" opacity="0.55" />
        </g>
        <path :d="`M${X0} ${Y1}H${X1}`" stroke="#5b6b7a" />
        <g font-size="10" fill="#5b6b7a" text-anchor="middle">
          <text v-for="tk in ticks" :key="tk.d" :x="tk.x" :y="Y1 + 11">{{ tk.label }}</text>
        </g>
        <!-- Snow (blue) and rain (orange) of each day, at the slope's height -->
        <g v-for="b in bars" :key="b.key">
          <rect :x="b.x" :y="P1 - b.hs" :width="b.w" :height="b.hs" fill="#4f7aa6" />
          <rect :x="b.x" :y="P1 - b.hs - b.hr" :width="b.w" :height="b.hr" fill="#e08a2e" />
        </g>
        <path :d="`M${X0} ${P1}H${X1}`" stroke="#5b6b7a" />
        <text :x="X0" :y="296" font-size="10" fill="#5b6b7a">{{ t('seasonPrecip') }}</text>
      </svg>
    </div>
    <ul v-if="events.length" class="sc-events">
      <li v-for="(e, i) in events" :key="i"><b>{{ fmt(e.d) }}</b><span :class="{ weak: e.weak }">{{ e.text }}</span></li>
    </ul>
  </div>
</template>

<style scoped>
.sc-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.sc-period { margin: 0; }
.sc-paper { background: #f7f9fa; border-radius: 8px; padding: 4px; margin: 8px 0; }
.sc-paper svg { display: block; width: 100%; height: auto; font-family: inherit; }
.sc-events { list-style: none; margin: 0; padding: 0; }
.sc-events li { display: grid; grid-template-columns: 52px 1fr; gap: 8px; font-size: var(--fs-sm); padding: 5px 0; border-top: 1px solid var(--line); }
.sc-events .weak { color: #ff6b6b; font-weight: 600; }
</style>
