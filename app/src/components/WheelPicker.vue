<!-- A number you can type or pick from a wheel (O-41): a box to type in, beside a strip of values
     that slides sideways and snaps; the value under the centre mark is the one picked, and the box
     follows while the strip slides. Used for fracture depths (the layer changes) and tap counts.
     A typed value not on the wheel stays as typed; the wheel then rests on the nearest one.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  modelValue: Number,
  values: { type: Array, required: true }, // numbers, smallest first
  unit: { type: String, default: '' },
  label: { type: String, default: '' },
  min: Number,
  max: Number,
})
const emit = defineEmits(['update:modelValue'])

const ITEM = 46 // px per value on the wheel; the CSS uses the same width
const wheel = ref(null)
const centre = ref(-1) // index under the centre mark
let sliding = false // the person is sliding the wheel (not a scroll we started)
let settle = null

const nearest = (v) => {
  if (v == null || !props.values.length) return -1
  let best = 0
  props.values.forEach((x, i) => { if (Math.abs(x - v) < Math.abs(props.values[best] - v)) best = i })
  return best
}

function scrollToValue(v, smooth) {
  const i = nearest(v)
  centre.value = i
  if (wheel.value && i >= 0) wheel.value.scrollTo({ left: i * ITEM, behavior: smooth ? 'smooth' : 'auto' })
}

// Sliding: the value under the mark is picked as it passes, and the strip snaps when it stops
function onScroll() {
  const i = Math.max(0, Math.min(props.values.length - 1, Math.round(wheel.value.scrollLeft / ITEM)))
  centre.value = i
  if (sliding && props.values[i] !== props.modelValue) emit('update:modelValue', props.values[i])
  clearTimeout(settle)
  settle = setTimeout(() => { sliding = false }, 160)
}
const startSlide = () => { sliding = true }
// A mouse wheel or trackpad moves the strip sideways too
function onWheel(e) {
  if (Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return
  e.preventDefault()
  sliding = true
  wheel.value.scrollLeft += e.deltaY
}
function pick(i) {
  emit('update:modelValue', props.values[i])
  scrollToValue(props.values[i], true)
}
function typed(e) {
  const raw = e.target.value.trim()
  let v = raw === '' ? null : Number(raw)
  if (v != null && Number.isNaN(v)) v = null
  if (v != null && props.min != null) v = Math.max(props.min, v)
  if (v != null && props.max != null) v = Math.min(props.max, v)
  e.target.value = v ?? ''
  emit('update:modelValue', v)
}

watch(() => props.modelValue, (v) => { if (!sliding) scrollToValue(v, true) })
watch(() => props.values, () => nextTick(() => scrollToValue(props.modelValue, false)), { deep: true })
// A wheel in a closed section has no width yet: place it on its value once it is shown
let seen = null
onMounted(() => {
  scrollToValue(props.modelValue, false)
  seen = new ResizeObserver(() => { if (!sliding) scrollToValue(props.modelValue, false) })
  seen.observe(wheel.value)
})
onBeforeUnmount(() => { clearTimeout(settle); seen?.disconnect() })
</script>

<template>
  <div class="wp">
    <label class="wp-box">
      <input type="number" inputmode="numeric" :min="min" :max="max" :aria-label="label" :value="modelValue ?? ''"
        placeholder="–" @change="typed" />
      <span v-if="unit">{{ unit }}</span>
    </label>
    <div class="wp-track">
      <div ref="wheel" class="wp-wheel" role="listbox" :aria-label="label" @scroll.passive="onScroll"
        @pointerdown="startSlide" @touchstart.passive="startSlide" @wheel="onWheel">
        <button v-for="(v, i) in values" :key="v" type="button" role="option" :aria-selected="v === modelValue"
          :class="['wp-item', { on: v === modelValue, near: Math.abs(i - centre) === 1 }]" @click="pick(i)">{{ v }}</button>
      </div>
      <i class="wp-mark" aria-hidden="true"></i>
    </div>
  </div>
</template>

<style scoped>
.wp { display: flex; align-items: stretch; gap: 8px; margin-top: 4px; }
.wp-box { width: 84px; flex-shrink: 0; height: 46px; box-sizing: border-box; display: flex; align-items: center; justify-content: center;
  gap: 4px; border: 1px solid var(--line); border-radius: 10px; background: var(--panel); }
.wp-box:focus-within { border-color: var(--accent); }
.wp-box input { width: 3.2ch; border: 0; padding: 0; background: transparent; color: var(--text); font: inherit; font-size: var(--fs-lg);
  font-weight: 700; text-align: right; -moz-appearance: textfield; }
.wp-box input:focus { outline: none; }
.wp-box input::-webkit-inner-spin-button, .wp-box input::-webkit-outer-spin-button { -webkit-appearance: none; margin: 0; }
.wp-box span { color: var(--muted); font-size: var(--fs-xs); }
.wp-track { position: relative; flex: 1; min-width: 0; height: 46px; border-radius: 10px; background: var(--bg);
  border: 1px solid var(--line); overflow: hidden; }
/* Fade at both ends, so the strip reads as a wheel */
.wp-track::before, .wp-track::after { content: ''; position: absolute; top: 0; bottom: 0; width: 28%; pointer-events: none; z-index: 1; }
.wp-track::before { left: 0; background: linear-gradient(to right, var(--bg), transparent); }
.wp-track::after { right: 0; background: linear-gradient(to left, var(--bg), transparent); }
.wp-wheel { display: flex; height: 100%; overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: none;
  padding: 0 calc(50% - 23px); box-sizing: border-box; overscroll-behavior-x: contain; }
.wp-wheel::-webkit-scrollbar { display: none; }
.wp-item { flex: 0 0 46px; height: 100%; scroll-snap-align: center; border: 0; background: transparent; color: var(--muted);
  font: inherit; font-size: var(--fs-sm); cursor: pointer; transition: color .1s, transform .1s; }
.wp-item.near { color: var(--text); }
.wp-item.on { color: var(--accent); font-weight: 700; font-size: var(--fs-md); }
.wp-mark { position: absolute; left: 50%; top: 5px; bottom: 5px; width: 40px; transform: translateX(-50%); border-radius: 8px;
  border: 1.5px solid var(--accent); pointer-events: none; z-index: 2; }
</style>
