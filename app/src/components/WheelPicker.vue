<!-- A number picked on a wheel or typed (O-41). One control: a strip of values that turns under the
     finger (drag sideways, with a little run-on after a flick, then it snaps), the value in the
     centre frame being the one picked. Tap a value at the side to jump to it; tap the centre to type
     any value. A typed value that is not on the wheel is added to it in order.
     The drag is handled here (pointer events), not by the browser's scrolling, so it turns the same
     on every phone; touch-action pan-y keeps the page scrolling up and down over it.
     Used for fracture depths (the layer changes) and tap counts. Unset, the frame is dashed and shows
     a dash; a turn or a tap picks a value.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  modelValue: Number,
  values: { type: Array, required: true }, // numbers
  label: { type: String, default: '' },
  min: Number,
  max: Number,
  unit: { type: String, default: '' },
  item: { type: Number, default: 52 }, // px per value (narrower: more values in view)
  fling: { type: Number, default: 160 }, // how far a flick runs on (ms of its speed): more for long wheels
})
const emit = defineEmits(['update:modelValue'])

const ITEM = props.item // px per value
const track = ref(null)
const input = ref(null)
const width = ref(0)

// The wheel's values: the given ones and the current value, if it was typed in between
const list = computed(() => {
  const s = new Set(props.values)
  if (props.modelValue != null) s.add(props.modelValue)
  return [...s].sort((a, b) => a - b)
})
const indexOf = (v) => {
  if (v == null || !list.value.length) return 0
  const i = list.value.indexOf(v)
  return i >= 0 ? i : 0
}
const maxOffset = computed(() => Math.max(0, (list.value.length - 1) * ITEM))

// offset: how far the strip has turned, in px (index × ITEM when at rest)
const offset = ref(indexOf(props.modelValue) * ITEM)
const animate = ref(false)
const typing = ref(false)
const centre = computed(() => Math.max(0, Math.min(list.value.length - 1, Math.round(offset.value / ITEM))))

function settleOn(i, smooth = true) {
  animate.value = smooth
  offset.value = Math.max(0, Math.min(list.value.length - 1, i)) * ITEM
}
function choose(i) {
  settleOn(i)
  const v = list.value[i]
  if (v !== props.modelValue) emit('update:modelValue', v)
}

// Dragging
let start = null // { x, offset, t, moved }
let samples = []
function down(e) {
  if (typing.value || e.button > 0) return
  start = { x: e.clientX, offset: offset.value, moved: false }
  samples = [{ x: e.clientX, t: e.timeStamp }]
  animate.value = false
  track.value.setPointerCapture?.(e.pointerId)
}
function move(e) {
  if (!start) return
  const dx = e.clientX - start.x
  if (!start.moved && Math.abs(dx) < 6) return
  start.moved = true
  offset.value = Math.max(-ITEM * 0.4, Math.min(maxOffset.value + ITEM * 0.4, start.offset - dx))
  samples.push({ x: e.clientX, t: e.timeStamp })
  if (samples.length > 5) samples.shift()
  const v = list.value[centre.value]
  if (v !== props.modelValue) emit('update:modelValue', v) // the value follows the turning wheel
}
let dragged = false
function up() {
  if (!start) return
  const s = start
  start = null
  dragged = s.moved
  if (s.moved) {
    // a flick runs on a little, in proportion to its speed, then snaps to a value
    const a = samples[0], b = samples.at(-1)
    const v = b && a && b.t > a.t ? (b.x - a.x) / (b.t - a.t) : 0 // px per ms
    choose(Math.round((offset.value - v * props.fling) / ITEM))
  }
}
// A tap (a click, so a phone opens its keyboard): on the centre to type, at the side to pick
function tap(e) {
  if (dragged) { dragged = false; return }
  if (typing.value) return
  const r = track.value.getBoundingClientRect()
  const i = Math.round((e.clientX - (r.left + r.width / 2) + offset.value) / ITEM)
  if (i === centre.value || !list.value.length) startTyping()
  else if (i >= 0 && i < list.value.length) choose(i)
}
function cancel() {
  if (!start) return
  start = null
  choose(centre.value)
}

// A mouse wheel or trackpad turns it one value per notch
let wheelAcc = 0
function wheel(e) {
  const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY
  if (!d || typing.value) return
  e.preventDefault()
  wheelAcc += d
  if (Math.abs(wheelAcc) < 30) return
  choose(centre.value + Math.sign(wheelAcc))
  wheelAcc = 0
}

// Typing in the centre frame. The input is always there (hidden until used) and is focused within
// the tap itself: a phone opens the keyboard only then.
function startTyping() {
  const el = input.value
  if (!el) return
  el.value = props.modelValue ?? ''
  typing.value = true
  el.focus()
  el.select()
}
function commit() {
  if (!typing.value) return
  typing.value = false
  const raw = String(input.value?.value ?? '').trim().replace(',', '.')
  let v = raw === '' ? null : Number(raw)
  if (v != null && Number.isNaN(v)) return
  if (v != null && props.min != null) v = Math.max(props.min, v)
  if (v != null && props.max != null) v = Math.min(props.max, v)
  if (v != null) v = Math.round(v)
  emit('update:modelValue', v)
  nextTick(() => settleOn(indexOf(v), false))
}
function keys(e) {
  if (e.key === 'Enter') { e.preventDefault(); input.value?.blur() }
  if (e.key === 'Escape') { typing.value = false }
}
// Keyboard on the wheel itself: arrows turn it, Enter types
function wheelKeys(e) {
  if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { e.preventDefault(); choose(centre.value - 1) }
  if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { e.preventDefault(); choose(centre.value + 1) }
  if (e.key === 'Enter') { e.preventDefault(); startTyping() }
}

// Each value's look by its distance from the centre: smaller and fainter, as on a drum
function itemStyle(i) {
  const d = Math.abs(i * ITEM - offset.value) / ITEM
  return { left: `${i * ITEM}px`, opacity: Math.max(0.2, 1 - d * 0.28), transform: `translateX(-50%) scale(${1 - Math.min(d, 3) * 0.1})` }
}
const stripX = computed(() => width.value / 2 - offset.value)

watch(() => props.modelValue, (v) => { if (!start && !typing.value) settleOn(indexOf(v)) })
watch(list, () => { if (!start) settleOn(indexOf(props.modelValue), false) })

let seen = null
onMounted(() => {
  seen = new ResizeObserver(() => { width.value = track.value?.clientWidth || 0 })
  seen.observe(track.value)
})
onBeforeUnmount(() => seen?.disconnect())
</script>

<template>
  <div ref="track" :class="['wp', { typing, 'wp-unset': modelValue == null }]" role="spinbutton" tabindex="0" :aria-label="label"
    :aria-valuenow="modelValue ?? undefined" :aria-valuetext="modelValue == null ? '–' : `${modelValue}${unit ? ' ' + unit : ''}`"
    @pointerdown="down" @pointermove="move" @pointerup="up" @pointercancel="cancel" @click="tap" @wheel="wheel" @keydown.self="wheelKeys">
    <div :class="['wp-strip', { animate }]" :style="{ transform: `translateX(${stripX}px)` }" aria-hidden="true">
      <span v-for="(v, i) in list" :key="v" :class="['wp-item', { on: i === centre && modelValue != null, c: i === centre }]"
        :style="{ ...itemStyle(i), width: `${ITEM}px` }">{{ v }}</span>
    </div>
    <div class="wp-frame">
      <input ref="input" class="wp-input" type="text" inputmode="numeric" enterkeyhint="done" :aria-label="label"
        :tabindex="typing ? 0 : -1" @blur="commit" @keydown="keys" />
      <span v-if="modelValue == null && !typing" class="wp-empty">–</span>
      <small v-if="unit && !typing" class="wp-unit">{{ unit }}</small>
    </div>
  </div>
</template>

<style scoped>
.wp { position: relative; height: 52px; margin-top: 4px; border-radius: 12px; background: var(--bg); border: 1px solid var(--line);
  overflow: hidden; touch-action: pan-y; user-select: none; -webkit-user-select: none; cursor: grab; outline: none; }
.wp:focus-visible { border-color: var(--accent); }
.wp:active { cursor: grabbing; }
.wp-strip { position: absolute; top: 0; bottom: 0; left: 0; will-change: transform; }
.wp-strip.animate { transition: transform .22s cubic-bezier(.2, .8, .3, 1); }
.wp-strip.animate .wp-item { transition: opacity .22s, transform .22s; }
.wp-item { position: absolute; top: 0; bottom: 0; width: 52px; display: flex; align-items: center; justify-content: center;
  color: var(--text); font-size: var(--fs-md); font-variant-numeric: tabular-nums; }
.wp-item.on { color: var(--accent); font-weight: 700; font-size: var(--fs-lg); }
.wp.typing .wp-item.on { opacity: 0 !important; }
/* Nothing picked yet: the frame shows a dash, not the value under it (an untouched wheel is not 0) */
/* Not "empty": the app's global .empty (an empty-list block, 48 px padding) would make the wheel tall */
.wp.wp-unset:not(.typing) .wp-item.c { opacity: 0 !important; }
.wp.wp-unset .wp-frame { border-style: dashed; border-color: var(--muted); }
/* Fade at both ends */
.wp::before, .wp::after { content: ''; position: absolute; top: 0; bottom: 0; width: 22%; pointer-events: none; z-index: 1; }
.wp::before { left: 0; background: linear-gradient(to right, var(--bg), transparent); }
.wp::after { right: 0; background: linear-gradient(to left, var(--bg), transparent); }
.wp-frame { position: absolute; left: 50%; top: 5px; bottom: 5px; width: 60px; transform: translateX(-50%); border-radius: 9px;
  border: 1.5px solid var(--accent); z-index: 2; pointer-events: none; display: flex; align-items: center; justify-content: center; }
.wp.typing .wp-frame { pointer-events: auto; background: var(--panel); width: 76px; }
.wp-input { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; outline: none; background: transparent; color: var(--text);
  font: inherit; font-size: var(--fs-lg); font-weight: 700; text-align: center; padding: 0; opacity: 0; pointer-events: none; }
.wp.typing .wp-input { opacity: 1; pointer-events: auto; }
.wp-empty { color: var(--muted); font-size: var(--fs-lg); }
.wp-unit { position: absolute; right: 4px; bottom: 2px; font-size: 9px; color: var(--muted); }
</style>
