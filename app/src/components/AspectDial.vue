<!-- Aspect dial: 8 segments in their aspect colours, N at the top. Tap a segment to toggle it; the centre
     selects all or none. v-model: array of aspect names. Keyboard: Tab to a segment, Space/Enter toggles.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { ASPECTS } from '../lib/overlays.js'
import { t } from '../lib/i18n.js'

const props = defineProps({ modelValue: { type: Array, default: () => [] }, disabled: Boolean })
const emit = defineEmits(['update:modelValue'])

const SIZE = 184, C = SIZE / 2, R_OUT = 88, R_IN = 34, R_TXT = 62
const rgb = (c) => `rgb(${c[0]},${c[1]},${c[2]})`
const pt = (r, deg) => {
  const a = (deg * Math.PI) / 180
  return [C + r * Math.sin(a), C - r * Math.cos(a)]
}
function wedge(i) {
  const a0 = i * 45 - 22.5, a1 = i * 45 + 22.5
  const [x0, y0] = pt(R_OUT, a0), [x1, y1] = pt(R_OUT, a1), [x2, y2] = pt(R_IN, a1), [x3, y3] = pt(R_IN, a0)
  return `M${x0} ${y0} A${R_OUT} ${R_OUT} 0 0 1 ${x1} ${y1} L${x2} ${y2} A${R_IN} ${R_IN} 0 0 0 ${x3} ${y3} Z`
}
const segs = ASPECTS.map((a, i) => ({ ...a, d: wedge(i), fill: rgb(a.color), label: pt(R_TXT, i * 45) }))
const on = (name) => props.modelValue.includes(name)
const allOn = computed(() => props.modelValue.length === 8)

function toggle(name) {
  if (props.disabled) return
  const next = on(name) ? props.modelValue.filter((n) => n !== name) : [...props.modelValue, name]
  emit('update:modelValue', ASPECTS.map((a) => a.name).filter((n) => next.includes(n)))
}
function toggleAll() {
  if (props.disabled) return
  emit('update:modelValue', allOn.value ? [] : ASPECTS.map((a) => a.name))
}
function key(e, fn) {
  if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); fn() }
}
</script>

<template>
  <svg :class="['dial', { disabled }]" :viewBox="`0 0 ${SIZE} ${SIZE}`" :width="SIZE" :height="SIZE" role="group" :aria-label="t('aspectPick')">
    <g v-for="s in segs" :key="s.name" class="seg" role="checkbox" :aria-checked="on(s.name)" :aria-label="s.name"
      :tabindex="disabled ? -1 : 0" @click="toggle(s.name)" @keydown="key($event, () => toggle(s.name))">
      <path :d="s.d" :fill="s.fill" :fill-opacity="on(s.name) ? 0.95 : 0.16" :stroke="on(s.name) ? '#fff' : 'transparent'"
        stroke-width="1.5" />
      <text :x="s.label[0]" :y="s.label[1]" text-anchor="middle" dominant-baseline="central"
        :class="{ off: !on(s.name) }">{{ s.name }}</text>
    </g>
    <g class="centre" role="button" :aria-label="t(allOn ? 'aspectNone' : 'aspectAll')" :tabindex="disabled ? -1 : 0"
      @click="toggleAll" @keydown="key($event, toggleAll)">
      <circle :cx="C" :cy="C" :r="R_IN - 5" />
      <text :x="C" :y="C" text-anchor="middle" dominant-baseline="central">{{ t(allOn ? 'aspectNone' : 'aspectAll') }}</text>
    </g>
  </svg>
</template>

<style scoped>
.dial { display: block; margin: 0 auto; touch-action: manipulation; user-select: none; }
.dial.disabled { opacity: .35; }
.seg, .centre { cursor: pointer; outline: none; }
.dial.disabled .seg, .dial.disabled .centre { cursor: default; }
.seg path { stroke-linejoin: round; transition: fill-opacity .12s; }
.seg:focus-visible path { stroke: var(--accent); stroke-width: 3; }
.seg text { font-size: var(--fs-xs); font-weight: 700; fill: #fff; pointer-events: none; }
.seg text.off { fill: var(--muted); font-weight: 600; }
.centre circle { fill: var(--panel); stroke: var(--line); }
.centre:focus-visible circle { stroke: var(--accent); stroke-width: 2; }
.centre text { font-size: var(--fs-2xs); font-weight: 700; fill: var(--text); pointer-events: none; text-transform: uppercase; letter-spacing: .04em; }
</style>
