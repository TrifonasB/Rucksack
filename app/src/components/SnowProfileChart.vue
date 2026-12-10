<!-- The standard snow-profile chart for the printable report (O-38), in the layout snow services use
     (e.g. avalanche.report, Lawis): height above ground on the axis, hand-hardness bars growing from
     the right (F … I) filled with the IACS grain-type colour (Fierz et al. 2009), the temperature
     profile in red, a layer table (wetness θ, grain form F, grain size E, hardness R, density ρ) with
     connectors where thin layers need more room, and stability tests at their fracture height.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { t } from '../lib/i18n.js'
import { shortNotation, testSets } from '../lib/pit.js'
import { flagLevel, flagsByLayer } from '../lib/profile.js'

const props = defineProps({ layers: Array, tests: Array, temps: Array, hs: Number })

// IACS grain classes: colour (Fierz et al. 2009) and symbol (closest Unicode to the IACS glyph)
const GRAIN = {
  PP: { c: '#00ff00', s: '+' }, PPgp: { c: '#808080', s: '⋇' }, DF: { c: '#228b22', s: '⟋' }, RG: { c: '#ffb6c1', s: '●' },
  FC: { c: '#add8e6', s: '□' }, DH: { c: '#0000ff', s: '∧' }, SH: { c: '#ff00ff', s: '∨' }, MF: { c: '#ff0000', s: '○' },
  MFcr: { c: '#ff0000', s: '⊖' }, IF: { c: '#00ffff', s: '▬' }, MM: { c: '#ffd700', s: '⊚' },
}
// Layers without a grain type: the simple marks (O-07) stand in for one
const MARK_GRAIN = { ice: 'IF', crust: 'MFcr', facets: 'FC' }
const HARD = ['F', '4F', '1F', 'P', 'K', 'I']

const W = 830, HX0 = 40, HX1 = 440, AX = 490, TOP = 44, PH = 600, BOTTOM = TOP + PH, H = BOTTOM + 40
const HW = HX1 - HX0
// Table columns: key, x start, width, header. ⚑ = structural instability flags (lib/profile.js)
const COLS = [
  ['w', AX, 26, 'θ'], ['g', 516, 66, 'F'], ['e', 582, 54, 'E [mm]'], ['r', 636, 38, 'R'], ['f', 674, 24, '⚑'],
  ['d', 698, 38, 'ρ'], ['t', 736, 94, t('profileTest')],
]
const COL = Object.fromEntries(COLS.map((c) => [c[0], c[1] + c[2] / 2])) // column centres
const TX1 = 736
const CIRCLED = (n) => (n >= 1 && n <= 20 ? String.fromCharCode(0x2460 + n - 1) : `(${n})`)

const grainOf = (l) => l.grainFormPrimary || (l.rucksackMarks || []).map((m) => MARK_GRAIN[m]).find(Boolean) || null
const base = (g) => (g && !GRAIN[g] ? (GRAIN[g.slice(0, 2)] ? g.slice(0, 2) : null) : g)

const hs = computed(() => props.hs || props.layers.reduce((s, l) => Math.max(s, (l.depthTop ?? 0) + (l.thickness ?? 0)), 0) || 100)
const hMax = computed(() => Math.max(20, Math.ceil((hs.value * 1.08) / 10) * 10))
const y = (h) => BOTTOM - (h / hMax.value) * PH
const yDepth = (d) => y(hs.value - d)

function hardIndex(h) {
  if (!h) return null
  const parts = String(h).replace(/[+-]$/, '').split('-').map((p) => HARD.indexOf(p)).filter((i) => i >= 0)
  return parts.length ? parts.reduce((s, i) => s + i, 0) / parts.length : null
}

// Table rows follow the layers but are at least MIN tall; connectors join the two where they differ
const MIN = 18
const rows = computed(() => {
  const out = props.layers.map((l) => {
    const top = yDepth(l.depthTop ?? 0), bot = yDepth((l.depthTop ?? 0) + (l.thickness ?? 0))
    return { l, top, bot, rTop: top, rBot: bot }
  })
  let prev = TOP
  for (const r of out) { r.rTop = Math.max(r.top, prev); r.rBot = Math.max(r.bot, r.rTop + MIN); prev = r.rBot }
  let next = BOTTOM
  for (const r of [...out].reverse()) {
    r.rBot = Math.min(r.rBot, next)
    r.rTop = Math.min(r.rTop, r.rBot - MIN)
    next = r.rTop
  }
  return out.map((r, i) => {
    const g = base(grainOf(r.l))
    const hi = hardIndex(r.l.hardness)
    const fb = flags.value.get(r.l)
    const g2 = base(r.l.grainFormSecondary)
    const gs = r.l.grainSize || {}
    return {
      ...r, key: i, g, g2,
      flag: fb ? { n: fb.count, level: flagLevel(fb.count), tip: `⚑ ${fb.count}/6: ${fb.flags.join(', ')} @${fb.depth} cm` } : null,
      sym: (g ? GRAIN[g].s : '') + (g2 ? GRAIN[g2].s : ''),
      code: r.l.grainFormPrimary ? [r.l.grainFormPrimary, r.l.grainFormSecondary].filter(Boolean).join('/') : (g ? `(${g})` : ''),
      size: gs.avg != null ? (gs.avgMax != null && gs.avgMax !== gs.avg ? `${gs.avg}–${gs.avgMax}` : `${gs.avg}`) : '',
      fill: g ? GRAIN[g].c : '#d9d9d9',
      x: hi == null ? HX1 : HX1 - ((hi + 1) / HARD.length) * HW,
      hTop: Math.round(hs.value - (r.l.depthTop ?? 0)),
      tip: `${Math.round(hs.value - (r.l.depthTop ?? 0) - (r.l.thickness ?? 0))}–${Math.round(hs.value - (r.l.depthTop ?? 0))} cm · `
        + [r.l.hardness, grainOf(r.l), r.l.grainSize?.avg && `${r.l.grainSize.avg} mm`, r.l.wetness, r.l.density && `${r.l.density} kg/m³`].filter(Boolean).join(' · '),
    }
  })
})

const ticks = computed(() => {
  const step = hMax.value > 200 ? 20 : 10
  const out = []
  for (let h = 0; h <= hMax.value; h += step) out.push(h)
  return out
})

// Temperature: 0 °C at the right edge of the hardness area, colder to the left
const temp = computed(() => {
  const obs = (props.temps || []).filter((x) => x.depth != null && x.snowTemp != null).sort((a, b) => a.depth - b.depth)
  if (!obs.length) return null
  const tMin = Math.min(-10, Math.floor(Math.min(...obs.map((x) => x.snowTemp)) / 5) * 5)
  const x = (T) => HX1 - (T / tMin) * HW
  const step = tMin <= -20 ? 5 : 2
  const axis = []
  for (let T = 0; T >= tMin; T -= step) axis.push({ T, x: x(T) })
  return { pts: obs.map((o) => ({ x: x(o.snowTemp), y: yDepth(o.depth), tip: `${o.depth} cm: ${o.snowTemp} °C` })), axis }
})

// Tests at their fracture height, numbered by test column (①, ②, …) as on Lawis sheets. The
// fracture is marked on the height axis; its label sits in the test column, pushed down where
// labels would overlap, with a leader back to the fracture line.
const marks = computed(() => {
  const all = testSets(props.tests).flatMap((g) => g.results.filter((x) => x.depthTop != null)
    .map((x) => ({ y: yDepth(x.depthTop), text: `${CIRCLED(g.n)} ${shortNotation(x).split('@')[0]}` })))
    .sort((a, b) => a.y - b.y)
  let prev = -Infinity
  return all.map((m, i) => {
    const ly = Math.max(m.y + 4, prev + 12)
    prev = ly
    return { ...m, key: i, ly }
  })
})
const unplaced = computed(() => props.tests.filter((x) => x.depthTop == null).map((x) => x.notation))

// Structural instability flags per layer, shown on the failure layer's row
const flags = computed(() => flagsByLayer(props.layers))

const legend = computed(() => [...new Set(rows.value.flatMap((r) => [r.g, r.g2]).filter(Boolean))])
</script>

<template>
  <figure class="sp">
    <div v-if="legend.length" class="sp-legend">
      <span v-for="g in legend" :key="g" class="sp-chip"><i :style="{ background: GRAIN[g].c }"></i><b>{{ GRAIN[g].s }}</b>{{ g }} · {{ t(`grain_${g}`) }}</span>
    </div>
    <svg :viewBox="`0 0 ${W} ${H}`" role="img" :aria-label="t('profileCaptionFull')">
      <!-- hardness scale and grid -->
      <g class="sp-grid">
        <text :x="(HX0 + HX1) / 2" y="12" text-anchor="middle" class="sp-head">{{ t('hardness') }}</text>
        <g v-for="(h, i) in HARD" :key="h">
          <line :x1="HX1 - ((i + 1) / HARD.length) * HW" :x2="HX1 - ((i + 1) / HARD.length) * HW" :y1="TOP" :y2="BOTTOM" />
          <text :x="HX1 - ((i + 1) / HARD.length) * HW" :y="TOP - 8" text-anchor="middle">{{ h }}</text>
        </g>
      </g>
      <!-- layers -->
      <g v-for="r in rows" :key="r.key" class="sp-layer">
        <title>{{ r.tip }}</title>
        <rect v-if="r.x < HX1" :x="r.x" :y="r.top" :width="HX1 - r.x" :height="Math.max(1, r.bot - r.top)" :fill="r.fill" />
        <line :x1="HX1" :x2="AX" :y1="r.top" :y2="r.top" class="sp-tick" />
      </g>
      <!-- temperature -->
      <g v-if="temp" class="sp-temp">
        <polyline :points="temp.pts.map((p) => `${p.x},${p.y}`).join(' ')" />
        <circle v-for="(p, i) in temp.pts" :key="i" :cx="p.x" :cy="p.y" r="3.5"><title>{{ p.tip }}</title></circle>
        <g class="sp-taxis">
          <line :x1="HX0" :x2="HX1" :y1="BOTTOM" :y2="BOTTOM" />
          <g v-for="a in temp.axis" :key="a.T"><line :x1="a.x" :x2="a.x" :y1="BOTTOM" :y2="BOTTOM + 4" />
            <text :x="a.x" :y="BOTTOM + 16" text-anchor="middle">{{ a.T }}</text></g>
          <text :x="HX0" :y="BOTTOM + 30">T [°C]</text>
        </g>
      </g>
      <!-- height axis -->
      <g class="sp-axis">
        <line :x1="HX1" :x2="HX1" :y1="TOP" :y2="BOTTOM" />
        <text :x="(HX1 + AX) / 2" :y="TOP - 8" text-anchor="middle" class="sp-head">h [cm]</text>
        <g v-for="h in ticks" :key="h">
          <line :x1="HX1" :x2="HX1 + 5" :y1="y(h)" :y2="y(h)" />
          <text :x="(HX1 + AX) / 2 + 4" :y="y(h) + 4" text-anchor="middle">{{ h }}</text>
        </g>
        <line :x1="HX0" :x2="HX1" :y1="y(hs)" :y2="y(hs)" class="sp-surface" />
      </g>
      <!-- table -->
      <g class="sp-table">
        <line :x1="AX" :x2="AX" :y1="TOP - 22" :y2="BOTTOM" />
        <g v-for="c in COLS" :key="c[0]">
          <line :x1="c[1] + c[2]" :x2="c[1] + c[2]" :y1="TOP - 22" :y2="BOTTOM" />
          <text :x="c[1] + c[2] / 2" :y="TOP - 8" text-anchor="middle" class="sp-head">{{ c[3] }}</text>
        </g>
        <line :x1="AX" :x2="W" :y1="TOP" :y2="TOP" />
        <g v-for="r in rows" :key="'r' + r.key">
          <polyline v-if="Math.abs(r.rTop - r.top) > 0.5" :points="`${HX1 + 22},${r.top} ${AX},${r.rTop}`" class="sp-conn" />
          <line :x1="AX" :x2="TX1" :y1="r.rTop" :y2="r.rTop" class="sp-row" />
          <line :x1="AX" :x2="TX1" :y1="r.rBot" :y2="r.rBot" class="sp-row" />
          <g :transform="`translate(0, ${(r.rTop + r.rBot) / 2 + 4})`">
            <text :x="COL.w" text-anchor="middle">{{ r.l.wetness ?? '' }}</text>
            <text :x="COL.g" text-anchor="middle" :textLength="r.code.length > 5 ? 60 : null" lengthAdjust="spacingAndGlyphs"><tspan class="sp-sym">{{ r.sym }}</tspan> {{ r.code }}</text>
            <text :x="COL.e" text-anchor="middle">{{ r.size }}</text>
            <text :x="COL.r" text-anchor="middle" class="sp-bold">{{ r.l.hardness ?? '' }}</text>
            <text v-if="r.flag" :x="COL.f" text-anchor="middle" :class="['sp-flag', r.flag.level]"><title>{{ r.flag.tip }}</title>{{ r.flag.n }}</text>
            <text :x="COL.d" text-anchor="middle">{{ r.l.density ?? '' }}</text>
          </g>
        </g>
      </g>
      <!-- tests -->
      <g v-for="m in marks" :key="'t' + m.key" class="sp-test">
        <line :x1="HX1" :x2="AX" :y1="m.y" :y2="m.y" class="sp-frac" />
        <line :x1="TX1" :x2="TX1 + 8" :y1="m.y" :y2="m.y" />
        <polyline :points="`${TX1 + 8},${m.y} ${TX1 + 12},${m.ly - 4}`" class="sp-lead" />
        <text :x="TX1 + 13" :y="m.ly" class="sp-tlab">{{ m.text }}</text>
      </g>
    </svg>
    <figcaption class="sp-cap">
      {{ t('profileCaptionFull') }}
      <template v-if="unplaced.length"> {{ t('tests') }}: {{ unplaced.join(' · ') }}.</template>
    </figcaption>
  </figure>
</template>

<style scoped>
.sp { margin: 8px 0; }
.sp svg { width: 100%; height: auto; display: block; font-size: 12px; font-family: inherit; }
.sp-legend { display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 12px; margin-bottom: 6px; }
.sp-chip { display: inline-flex; align-items: center; gap: 5px; }
.sp-chip i { width: 14px; height: 10px; border: 1px solid #555; display: inline-block; }
.sp-chip b { font-weight: 400; }
.sp-head { font-weight: 600; fill: #15202b; }
.sp-grid line { stroke: #e3e7eb; }
.sp-grid text, .sp-axis text, .sp-taxis text { fill: #33414e; }
.sp-layer rect { stroke: #333; stroke-width: 1; fill-opacity: .45; }
.sp-layer:hover rect { fill-opacity: .8; }
.sp-tick { stroke: #333; stroke-width: 1; }
.sp-axis line { stroke: #15202b; }
.sp-surface { stroke: #15202b; stroke-width: 2; }
.sp-table line { stroke: #9aa7b3; }
.sp-row { stroke: #c9d2da !important; }
.sp-conn { fill: none; stroke: #9aa7b3; stroke-dasharray: 3 3; }
.sp-table text { fill: #15202b; }
.sp-sym { font-size: 14px; }
.sp-bold { font-weight: 600; }
.sp-temp polyline { fill: none; stroke: #c62828; stroke-width: 2; }
.sp-temp circle { fill: #c62828; }
.sp-taxis line { stroke: #c62828; }
.sp-taxis text { fill: #c62828 !important; }
.sp-test line { stroke: #15202b; stroke-width: 1.5; }
.sp-test .sp-frac { stroke: #e0a800; stroke-width: 4; stroke-dasharray: 6 3; }
.sp-lead { fill: none; stroke: #15202b; stroke-width: 1; }
.sp-tlab { fill: #15202b; font-size: 11px; }
.sp-flag { font-weight: 700; }
.sp-flag.transitional { fill: #c46a00; }
.sp-flag.critical { fill: #c62828; }
.sp-cap { font-size: 12px; color: #5b6b7a; margin-top: 4px; }
</style>
