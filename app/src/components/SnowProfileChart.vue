<!-- The standard snow-profile chart for the printable report (O-38), in the layout snow services use
     (e.g. avalanche.report, Lawis): height above ground on the axis, hand-hardness bars growing from
     the right (F … I) filled with the IACS grain-type colour (Fierz et al. 2009), the temperature
     profile in red, a layer table (wetness θ, grain form F, grain size E, hardness R, density ρ) with
     connectors where thin layers need more room, and stability tests at their fracture height.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { t } from '../lib/i18n.js'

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

const W = 800, HX0 = 40, HX1 = 440, AX = 490, TOP = 44, PH = 600, BOTTOM = TOP + PH, H = BOTTOM + 40
const HW = HX1 - HX0
const COLS = [ // table columns: key, x start, width, header
  ['w', AX, 30, 'θ'], ['g', 520, 62, 'F'], ['e', 582, 58, 'E [mm]'], ['r', 640, 40, 'R'], ['d', 680, 50, 'ρ'], ['t', 730, 70, t('profileTest')],
]
const TX1 = 730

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
    const g2 = base(r.l.grainFormSecondary)
    const gs = r.l.grainSize || {}
    return {
      ...r, key: i, g, g2,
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

// Tests at their fracture height; several at one height are stacked
const marks = computed(() => {
  const seen = {}
  return props.tests.filter((x) => x.depthTop != null).map((x, i) => {
    const yy = yDepth(x.depthTop)
    const k = Math.round(yy)
    seen[k] = (seen[k] || 0) + 1
    return { key: i, y: yy, n: seen[k] - 1, text: (x.notation || '').split(' @')[0] }
  })
})
const unplaced = computed(() => props.tests.filter((x) => x.depthTop == null).map((x) => x.notation))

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
            <text :x="505" text-anchor="middle">{{ r.l.wetness ?? '' }}</text>
            <text :x="551" text-anchor="middle" :textLength="r.code.length > 5 ? 58 : null" lengthAdjust="spacingAndGlyphs"><tspan class="sp-sym">{{ r.sym }}</tspan> {{ r.code }}</text>
            <text :x="611" text-anchor="middle">{{ r.size }}</text>
            <text :x="660" text-anchor="middle" class="sp-bold">{{ r.l.hardness ?? '' }}</text>
            <text :x="705" text-anchor="middle">{{ r.l.density ?? '' }}</text>
          </g>
        </g>
      </g>
      <!-- tests -->
      <g v-for="m in marks" :key="'t' + m.key" class="sp-test">
        <line :x1="HX0" :x2="TX1" :y1="m.y" :y2="m.y" />
        <text :x="W - 3" :y="m.y + 4 + m.n * 13" text-anchor="end">{{ m.text }}</text>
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
.sp-test line { stroke: #d89b00; stroke-width: 2.5; stroke-dasharray: 6 3; }
.sp-test text { fill: #15202b; font-weight: 600; }
.sp-cap { font-size: 12px; color: #5b6b7a; margin-top: 4px; }
</style>
