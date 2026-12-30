<!-- A pit beside the model's profile (forecast mock-up 3.4): back to back on one depth scale from the
     surface, the pit's hand-hardness bars to the left, the model's to the right, both in the IACS grain
     colours. Key layers that pair (lib/modelMatch.js) are joined across the axis: green "agree",
     yellow dashed "partly"; the pit's unpaired key layers get a grey cross. Paper colours, as PitProfile.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { t } from '../lib/i18n.js'
import { GRAIN, grainBase, grainOf, hardnessIndex } from '../lib/profile.js'

const props = defineProps({ pit: Array, model: Array, pitHs: Number, modelHs: Number, cmp: Object })

const W = 400, CX = 200, GAPX = 30, BARW = 150, TOP = 28, BOTTOM_PAD = 8
const depth = computed(() => Math.max(10, ...[...props.pit, ...props.model].map((l) => (l.depthTop ?? 0) + (l.thickness ?? 0))))
const PH = computed(() => Math.min(260, Math.max(140, depth.value * 1.4)))
const H = computed(() => TOP + PH.value + BOTTOM_PAD)
const y = (cm) => TOP + (cm / depth.value) * PH.value
const mid = (l) => y((l.depthTop ?? 0) + (l.thickness ?? 0) / 2)

const barsOf = (layers, side) => layers.map((l, i) => {
  const hi = hardnessIndex(l.hardness)
  const g = grainBase(grainOf(l))
  const top = y(l.depthTop ?? 0)
  const h = Math.max(1, y((l.depthTop ?? 0) + (l.thickness ?? 0)) - top - 1)
  const w = hi == null ? 6 : (hi / 6) * BARW
  const x = side < 0 ? CX - GAPX / 2 - w : CX + GAPX / 2
  return { key: `${side}${i}`, x, top, w, h, fill: g ? GRAIN[g].c : '#d9d9d9',
    tip: `${l.depthTop}–${(l.depthTop ?? 0) + (l.thickness ?? 0)} cm · ${[l.hardness, grainOf(l)].filter(Boolean).join(' · ')}` }
})
const left = computed(() => barsOf(props.pit, -1))
const right = computed(() => barsOf(props.model, 1))
const links = computed(() => (props.cmp?.links || []).map((k, i) => ({ key: i, kind: k.kind, y1: mid(k.pit), y2: mid(k.model) })))
const crosses = computed(() => (props.cmp?.missed || []).map((l, i) => ({ key: i, y: mid(l) })))
const ticks = computed(() => {
  const step = depth.value > 150 ? 50 : depth.value > 60 ? 20 : 10
  const out = []
  for (let d = 0; d <= depth.value; d += step) out.push(d)
  return out
})
</script>

<template>
  <figure class="pcmp">
    <svg :viewBox="`0 0 ${W} ${H}`" role="img" :aria-label="t('cmpCaption')"><title>{{ t('cmpCaption') }}</title>
      <text :x="CX - GAPX / 2" :y="14" text-anchor="end" class="pc-headl">{{ t('cmpPit') }}<tspan v-if="pitHs" class="pc-hs"> · HS {{ Math.round(pitHs) }}</tspan></text>
      <text :x="CX + GAPX / 2" :y="14" class="pc-headl">{{ t('cmpModel') }}<tspan v-if="modelHs" class="pc-hs"> · HS {{ Math.round(modelHs) }}</tspan></text>
      <g class="pc-grid">
        <g v-for="d in ticks" :key="d">
          <line :x1="CX - GAPX / 2 - BARW" :x2="CX - GAPX / 2" :y1="y(d)" :y2="y(d)" />
          <line :x1="CX + GAPX / 2" :x2="CX + GAPX / 2 + BARW" :y1="y(d)" :y2="y(d)" />
          <text :x="CX" :y="y(d) + 4" text-anchor="middle">{{ d }}</text>
        </g>
      </g>
      <rect v-for="b in [...left, ...right]" :key="b.key" :x="b.x" :y="b.top" :width="b.w" :height="b.h" :fill="b.fill" class="pc-bar"><title>{{ b.tip }}</title></rect>
      <!-- Pair lines from bar edge to bar edge, under the depth numbers' gap only where they cross -->
      <line v-for="k in links" :key="'k' + k.key" :x1="CX - GAPX / 2 - 24" :x2="CX + GAPX / 2 + 24" :y1="k.y1" :y2="k.y2" :class="['pc-link', k.kind]" />
      <g v-for="c in crosses" :key="'x' + c.key" class="pc-miss" :transform="`translate(${CX - GAPX / 2 - 10}, ${c.y})`">
        <line x1="-4" y1="-4" x2="4" y2="4" /><line x1="-4" y1="4" x2="4" y2="-4" />
      </g>
    </svg>
  </figure>
</template>

<style scoped>
.pcmp { margin: 8px 0; background: #fff; color: #15202b; border-radius: 8px; padding: 6px 4px; max-width: 428px; }
.pcmp svg { width: 100%; height: auto; display: block; font-size: 11px; }
.pc-headl { font-weight: 600; fill: #15202b; font-size: 12px; }
.pc-hs { font-weight: 400; fill: #5b6b7a; }
.pc-grid line { stroke: #e3e7eb; }
.pc-grid text { fill: #5b6b7a; paint-order: stroke; stroke: #fff; stroke-width: 3px; }
.pc-bar { stroke: #333; stroke-width: .75; fill-opacity: .6; }
.pc-link { stroke-width: 3; }
.pc-link.agree { stroke: #2e7d32; }
.pc-link.partly { stroke: #e0a800; stroke-dasharray: 5 3; }
.pc-miss line { stroke: #9aa7b3; stroke-width: 2; }
</style>
