<!-- The simple snow-profile view for the report (O-38): one small chart per measured quantity,
     side by side on a shared depth axis (from the surface, as observers enter it). A panel appears
     only when at least one layer has that value: hardness (bar length, IACS grain colour), wetness,
     grain size (bar to the average, whisker to the largest), density, snow temperature and tests.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { t } from '../lib/i18n.js'
import { shortNotation, testSets } from '../lib/pit.js'
import { signsByDepth } from '../lib/signs.js'
import { GRAIN, grainBase, grainOf, hardnessIndex } from '../lib/profile.js'

const props = defineProps({ layers: Array, tests: Array, temps: Array, hs: Number })

const AXW = 34, TOP = 34, PH = 140, BOTTOM = TOP + PH, GAP = 22
const BAR = '#4f7aa6'
const HARD = ['F', '4F', '1F', 'P', 'K', 'I']

const ls = computed(() => [...props.layers].sort((a, b) => (a.depthTop ?? 0) - (b.depthTop ?? 0)))
const hs = computed(() => props.hs || ls.value.reduce((s, l) => Math.max(s, (l.depthTop ?? 0) + (l.thickness ?? 0)), 0) || 100)
const y = (d) => TOP + (Math.min(d, hs.value) / hs.value) * PH
// Axis end: a round number with room past the largest value for its label
const nice = (v, step) => Math.max(step, Math.ceil((v * 1.35) / step) * step)

const temps = computed(() => (props.temps || []).filter((x) => x.depth != null && x.snowTemp != null).sort((a, b) => a.depth - b.depth))
const placed = computed(() => testSets(props.tests || []).flatMap((g) => g.results.filter((x) => x.depthTop != null)
  .map((x) => ({ d: x.depthTop, n: g.n, text: shortNotation(x).split('@')[0] }))))
// One line per fracture depth, marked by its strongest sign of instability (lib/signs.js)
const fracLines = computed(() => [...signsByDepth(props.tests || [])].map(([d, sign]) => ({ d, sign })))

// Each layer's band, with a 1 px gap on each side so neighbouring bars stay apart
const band = (l) => {
  const top = y(l.depthTop ?? 0), bot = y((l.depthTop ?? 0) + (l.thickness ?? 0))
  return { top: top + 1, h: Math.max(1, bot - top - 2), mid: (top + bot) / 2, tall: bot - top >= 11 }
}
const range = (l) => `${l.depthTop ?? 0}–${(l.depthTop ?? 0) + (l.thickness ?? 0)} cm`

const panels = computed(() => {
  const out = []
  const L = ls.value
  if (L.some((l) => hardnessIndex(l.hardness) != null)) {
    out.push({ key: 'hard', w: 190, head: t('sp_hard'), ticks: HARD.map((h, i) => ({ v: (i + 1) / 6, label: h })),
      bars: L.filter((l) => hardnessIndex(l.hardness) != null).map((l) => {
        const g = grainBase(grainOf(l))
        return { ...band(l), v: hardnessIndex(l.hardness) / 6, fill: g ? GRAIN[g].c : '#b8c2cc', grain: true,
          label: [l.hardness, l.grainFormPrimary || (g ? `(${g})` : '')].filter(Boolean).join(' '),
          tip: `${range(l)} · ${[l.hardness, grainOf(l)].filter(Boolean).join(' · ')}` }
      }) })
  }
  if (L.some((l) => l.wetness)) {
    out.push({ key: 'wet', w: 30, head: 'θ', tip: t('wetness'), cells: L.filter((l) => l.wetness).map((l) => ({ ...band(l), label: l.wetness, tip: `${range(l)} · ${l.wetness}` })) })
  }
  if (L.some((l) => l.grainSize?.avg != null || l.grainSize?.avgMax != null)) {
    const max = nice(Math.max(...L.map((l) => l.grainSize?.avgMax ?? l.grainSize?.avg ?? 0)), 1)
    out.push({ key: 'size', w: 110, head: t('sp_size'), ticks: [0, max / 2, max].map((v) => ({ v: v / max, label: v })),
      bars: L.filter((l) => l.grainSize?.avg != null || l.grainSize?.avgMax != null).map((l) => {
        const a = l.grainSize.avg ?? l.grainSize.avgMax, m = l.grainSize.avgMax
        return { ...band(l), v: a / max, whisker: m != null && m > a ? m / max : null, fill: BAR,
          label: m != null && m !== a ? `${a}–${m}` : `${a}`, tip: `${range(l)} · ${a}${m != null && m !== a ? `–${m}` : ''} mm` }
      }) })
  }
  if (L.some((l) => l.density != null)) {
    const max = nice(Math.max(...L.map((l) => l.density ?? 0)), 100)
    out.push({ key: 'dens', w: 110, head: t('sp_density'), ticks: [0, max / 2, max].map((v) => ({ v: v / max, label: v })),
      bars: L.filter((l) => l.density != null).map((l) => ({ ...band(l), v: l.density / max, fill: BAR, label: `${l.density}`, tip: `${range(l)} · ${l.density} kg/m³` })) })
  }
  if (temps.value.length) {
    const tMin = Math.min(-5, Math.floor(Math.min(...temps.value.map((x) => x.snowTemp)) / 5) * 5)
    out.push({ key: 'temp', w: 110, head: t('sp_temp'), ticks: [tMin, tMin / 2, 0].map((v) => ({ v: 1 - v / tMin, label: v })),
      line: temps.value.map((x) => ({ v: 1 - x.snowTemp / tMin, y: y(x.depth), tip: `${x.depth} cm · ${x.snowTemp} °C` })) })
  }
  if (placed.value.length) {
    let prev = -Infinity
    const labels = [...placed.value].sort((a, b) => a.d - b.d).map((m) => {
      const ly = Math.max(y(m.d) + 4, prev + 12)
      prev = ly
      return { ...m, y: y(m.d), ly }
    })
    out.push({ key: 'tests', w: 96, head: t('sp_tests'), labels })
  }
  let x = AXW
  for (const p of out) { p.x = x; x += p.w + GAP }
  return out
})
const width = computed(() => (panels.value.length ? panels.value.at(-1).x + panels.value.at(-1).w + 4 : AXW))
const ticks = computed(() => {
  const step = hs.value > 200 ? 50 : hs.value > 80 ? 20 : 10
  const out = []
  for (let d = 0; d <= hs.value - step * 0.6; d += step) out.push(d)
  return [...out, hs.value]
})
const CIRCLED = (n) => (n >= 1 && n <= 20 ? String.fromCharCode(0x2460 + n - 1) : `(${n})`)
</script>

<template>
  <svg v-if="panels.length" class="simple" :viewBox="`0 0 ${width} ${BOTTOM + 22}`" :style="{ maxWidth: `${width * 1.15}px` }"
    role="img" :aria-label="t('snowProfile')">
    <!-- depth axis -->
    <g class="ax">
      <text :x="AXW - 6" :y="TOP - 18" text-anchor="end">cm</text>
      <g v-for="d in ticks" :key="d"><text :x="AXW - 6" :y="y(d) + 4" text-anchor="end">{{ d }}</text></g>
    </g>
    <g v-for="p in panels" :key="p.key" :transform="`translate(${p.x}, 0)`">
      <text :x="0" :y="TOP - 18" class="head"><title v-if="p.tip">{{ p.tip }}</title>{{ p.head }}</text>
      <rect :x="0" :y="TOP" :width="p.w" :height="PH" class="bg" />
      <g v-for="(tk, i) in p.ticks || []" :key="i">
        <line :x1="tk.v * p.w" :x2="tk.v * p.w" :y1="TOP" :y2="BOTTOM" class="grid" />
        <text :x="tk.v * p.w" :y="BOTTOM + 14" text-anchor="middle" class="tick">{{ tk.label }}</text>
      </g>
      <g v-for="(b, i) in p.bars || []" :key="'b' + i" class="bar">
        <title>{{ b.tip }}</title>
        <rect :x="0" :y="b.top" :width="Math.max(2, b.v * p.w)" :height="b.h" rx="2" :fill="b.fill" :class="{ grain: b.grain }" />
        <line v-if="b.whisker" :x1="b.v * p.w" :x2="b.whisker * p.w" :y1="b.mid" :y2="b.mid" class="whisker" />
        <text v-if="b.tall" :x="Math.min(p.w - 2, Math.max(b.v, b.whisker || 0) * p.w + 4)" :y="b.mid + 4"
          :text-anchor="Math.max(b.v, b.whisker || 0) * p.w + 4 + b.label.length * 6.5 > p.w ? 'end' : 'start'"
          :class="['val', { inside: Math.max(b.v, b.whisker || 0) * p.w + 4 + b.label.length * 6.5 > p.w }]">{{ b.label }}</text>
      </g>
      <g v-for="(c, i) in p.cells || []" :key="'c' + i"><title>{{ c.tip }}</title>
        <text v-if="c.tall" :x="p.w / 2" :y="c.mid + 4" text-anchor="middle" class="val">{{ c.label }}</text></g>
      <template v-if="p.line">
        <polyline :points="p.line.map((q) => `${q.v * p.w},${q.y}`).join(' ')" class="tline" />
        <circle v-for="(q, i) in p.line" :key="'t' + i" :cx="q.v * p.w" :cy="q.y" r="4" class="tdot"><title>{{ q.tip }}</title></circle>
      </template>
      <g v-for="(m, i) in p.labels || []" :key="'l' + i">
        <polyline :points="`0,${m.y} 6,${m.ly - 4}`" class="lead" />
        <text :x="8" :y="m.ly" class="val">{{ CIRCLED(m.n) }} {{ m.text }}</text>
      </g>
    </g>
    <!-- fracture depths across every panel, on top -->
    <line v-for="(m, i) in fracLines" :key="'f' + i" :x1="AXW" :x2="panels.at(-1).x" :y1="y(m.d)" :y2="y(m.d)" :class="['frac', `sign${m.sign}`]" />
  </svg>
</template>

<style scoped>
.simple { width: 100%; height: auto; display: block; font-size: 11px; font-family: inherit; margin: 6px 0; }
.ax text, .tick { fill: #5b6b7a; }
.head { fill: #15202b; font-weight: 600; font-size: 12px; }
.bg { fill: #f7f9fa; }
.grid { stroke: #e3e7eb; }
.bar rect.grain { stroke: #333; stroke-width: .75; fill-opacity: .6; }
.bar:hover rect { fill-opacity: .9; }
.whisker { stroke: #4f7aa6; stroke-width: 2; }
.val { fill: #15202b; }
.val.inside { fill: #15202b; paint-order: stroke; stroke: #fff; stroke-width: 3px; }
.tline { fill: none; stroke: #c62828; stroke-width: 2; }
.tdot { fill: #c62828; stroke: #fff; stroke-width: 2; }
/* By sign of instability: a sign solid red, a weaker sign yellow dashed, no sign grey dashed */
.frac { stroke: #e0a800; stroke-width: 1.5; stroke-dasharray: 5 3; pointer-events: none; }
.frac.sign0 { stroke: #9aa7b3; }
.frac.sign2 { stroke: #c62828; stroke-width: 3; stroke-dasharray: none; }
.lead { fill: none; stroke: #9aa7b3; }
</style>
