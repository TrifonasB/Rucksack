<!-- A snow pit drawn as the usual hand-hardness profile (O-38): depth from the surface down, one bar
     per layer, wider = harder (F … I), stability tests marked at their fracture depth.
     Kept short: the report page (ReportPrint) has the full sheet.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { t } from '../lib/i18n.js'

const props = defineProps({ layers: Array, tests: Array, hs: Number })

const HARD = ['F', '4F', '1F', 'P', 'K', 'I']
const W = 400, LEFT = 44, RIGHT = 150, TOP = 22, BOTTOM = 10
const plotW = W - LEFT - RIGHT

const depth = computed(() => Math.max(props.hs || 0,
  ...props.layers.map((l) => (l.depthTop ?? 0) + (l.thickness ?? 0)), 10))
const plotH = computed(() => Math.min(200, Math.max(110, depth.value * 1.2)))
const H = computed(() => TOP + plotH.value + BOTTOM)
const y = (cm) => TOP + (cm / depth.value) * plotH.value

// Half steps such as "4F-1F" sit between their two classes
function hardIndex(h) {
  if (!h) return null
  const parts = String(h).replace(/[+-]$/, '').split('-').map((p) => HARD.indexOf(p)).filter((i) => i >= 0)
  return parts.length ? parts.reduce((s, i) => s + i, 0) / parts.length : null
}
const bars = computed(() => props.layers.map((l, i) => {
  const hi = hardIndex(l.hardness)
  const top = y(l.depthTop ?? 0)
  const h = Math.max(2, y((l.depthTop ?? 0) + (l.thickness ?? 0)) - top - 2) // 2 px gap between layers
  const w = hi == null ? 0 : ((hi + 1) / HARD.length) * plotW
  return {
    key: i, x: LEFT + plotW - w, top, h, w, unknown: hi == null,
    // The only view of the layers in the app (no table beside it): hardness, grains and size, or
    // the simple marks where no grain type was given
    label: [l.hardness, [l.grainFormPrimary, l.grainFormSecondary].filter(Boolean).join('/'),
      l.grainSize?.avg != null && `${l.grainSize.avg}${l.grainSize.avgMax != null && l.grainSize.avgMax !== l.grainSize.avg ? `–${l.grainSize.avgMax}` : ''} mm`,
      !l.grainFormPrimary && (l.rucksackMarks || []).map((m) => t(`m_${m}`)).join(', ')].filter(Boolean).join(' · '),
    tip: `${l.depthTop}–${(l.depthTop ?? 0) + (l.thickness ?? 0)} cm · ${l.hardness ?? '?'}`
      + (l.grainFormPrimary ? ` · ${l.grainFormPrimary}` : '') + (l.grainSize?.avg ? ` ${l.grainSize.avg} mm` : ''),
  }
}))
const marks = computed(() => props.tests.filter((x) => x.depthTop != null)
  .map((x, i) => ({ key: i, y: y(x.depthTop), text: x.notation })))
const ticks = computed(() => {
  const step = depth.value > 150 ? 50 : depth.value > 60 ? 20 : 10
  const out = []
  for (let d = 0; d <= depth.value; d += step) out.push(d)
  return out
})
</script>

<template>
  <figure class="pit-profile">
    <svg :viewBox="`0 0 ${W} ${H}`" role="img" :aria-label="t('profileCaption')"><title>{{ t('profileCaption') }}</title>
      <!-- recessive grid: depth ticks -->
      <g class="pp-axis">
        <g v-for="d in ticks" :key="d">
          <line :x1="LEFT" :x2="LEFT + plotW" :y1="y(d)" :y2="y(d)" />
          <text :x="LEFT - 6" :y="y(d) + 4" text-anchor="end">{{ d }}</text>
        </g>
        <text :x="LEFT - 6" :y="TOP - 8" text-anchor="end">cm</text>
        <text v-for="(h, i) in HARD" :key="h" :x="LEFT + plotW - ((i + 1) / HARD.length) * plotW + 2" :y="TOP - 8">{{ h }}</text>
      </g>
      <!-- layers -->
      <g v-for="b in bars" :key="b.key" class="pp-layer">
        <title>{{ b.tip }}</title>
        <rect :x="LEFT" :y="b.top" :width="plotW" :height="Math.max(b.h, 1)" class="pp-hit" />
        <rect v-if="!b.unknown" :x="b.x" :y="b.top" :width="b.w" :height="b.h" rx="2" class="pp-bar" />
        <text v-if="b.label && b.h >= 9" :x="LEFT + plotW + 6" :y="b.top + b.h / 2 + 4" class="pp-lab">{{ b.label }}</text>
      </g>
      <!-- tests at their fracture depth -->
      <g v-for="m in marks" :key="'t' + m.key" class="pp-test">
        <line :x1="LEFT" :x2="LEFT + plotW" :y1="m.y" :y2="m.y" />
        <text :x="LEFT + 4" :y="m.y - 4">{{ m.text }}</text>
      </g>
    </svg>
  </figure>
</template>

<style scoped>
.pit-profile { margin: 8px 0 12px; }
.pit-profile svg { width: 100%; max-width: 420px; height: auto; display: block; font-size: 11px; }
.pp-axis line { stroke: var(--line); stroke-width: 1; }
.pp-axis text { fill: var(--muted); }
.pp-hit { fill: transparent; }
.pp-bar { fill: var(--accent); }
.pp-layer:hover .pp-bar { opacity: .8; }
.pp-lab { fill: var(--text); }
.pp-test line { stroke: var(--danger); stroke-width: 2; stroke-dasharray: 4 3; }
.pp-test text { fill: var(--text); font-weight: 600; paint-order: stroke; stroke: var(--bg, #111); stroke-width: 3px; }
</style>
