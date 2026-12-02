<!-- Two-handle range slider (two native range inputs on one track, so touch and keyboard work as usual).
     v-model:low / v-model:high are numbers; the handles can't cross.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'

const props = defineProps({
  low: { type: Number, required: true }, high: { type: Number, required: true },
  min: { type: Number, default: 0 }, max: { type: Number, default: 100 }, step: { type: Number, default: 1 },
  labelLow: String, labelHigh: String,
})
const emit = defineEmits(['update:low', 'update:high'])
const pct = (v) => ((v - props.min) / (props.max - props.min)) * 100
const fill = computed(() => ({ left: `${pct(props.low)}%`, right: `${100 - pct(props.high)}%` }))

function setLow(e) { emit('update:low', Math.min(Number(e.target.value), props.high - props.step)) }
function setHigh(e) { emit('update:high', Math.max(Number(e.target.value), props.low + props.step)) }
</script>

<template>
  <div class="range2">
    <div class="track"><div class="fill" :style="fill"></div></div>
    <input type="range" :min="min" :max="max" :step="step" :value="low" :aria-label="labelLow" @input="setLow" />
    <input type="range" :min="min" :max="max" :step="step" :value="high" :aria-label="labelHigh" @input="setHigh" />
  </div>
</template>

<style scoped>
.range2 { position: relative; height: 28px; }
.track { position: absolute; left: 0; right: 0; top: 12px; height: 4px; border-radius: 2px; background: var(--line); }
.fill { position: absolute; top: 0; bottom: 0; border-radius: 2px; background: var(--accent); }
input[type=range] { position: absolute; left: 0; width: 100%; top: 0; height: 28px; margin: 0; background: none;
  appearance: none; -webkit-appearance: none; pointer-events: none; min-height: 0; border: 0; padding: 0; }
input[type=range]::-webkit-slider-runnable-track { background: none; border: 0; height: 28px; }
input[type=range]::-moz-range-track { background: none; border: 0; }
input[type=range]::-webkit-slider-thumb { -webkit-appearance: none; pointer-events: auto; width: 22px; height: 22px; margin-top: 3px;
  border-radius: 50%; background: #fff; border: 2px solid var(--accent); box-shadow: 0 1px 4px rgba(0,0,0,.4); cursor: grab; }
input[type=range]::-moz-range-thumb { pointer-events: auto; width: 18px; height: 18px; border-radius: 50%; background: #fff;
  border: 2px solid var(--accent); box-shadow: 0 1px 4px rgba(0,0,0,.4); cursor: grab; }
input[type=range]:focus-visible::-webkit-slider-thumb { outline: 2px solid var(--accent); outline-offset: 2px; }
</style>
