<!-- The range plan on the expected snowpack (lib/rangeplan.js): the range's outline, north up, with a pin
     per model point; the chosen point's ground shaded. Choosing a pin chooses the point, as the grid does.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onMounted, ref, watch } from 'vue'
import { t } from '../lib/i18n.js'
import { buildPlan } from '../lib/rangeplan.js'
import WarnMark from './WarnMark.vue'

const props = defineProps({
  feature: Object, // the range
  points: Array, // [{ band, aspect, height_m }]
  split: Number,
  pick: Object, // { band, aspect }
  marks: Object, // 'band-aspect' -> 0 | 1 | 2 (WarnMark level)
})
const emit = defineEmits(['pick'])
const canvas = ref(null)
const plan = ref(null)
const failed = ref(false)
const SHADE = [242, 163, 64] // the chosen point's ground (the app's accent, warm on the dark relief)

async function build() {
  if (!props.feature || !props.points?.length) return
  failed.value = false
  try { plan.value = await buildPlan(props.feature, props.points, props.split ?? 1800) } catch (e) {
    console.warn('range plan', e.message); failed.value = true; return
  }
  draw()
}
function draw() {
  const p = plan.value, c = canvas.value
  if (!p || !c) return
  c.width = p.width
  c.height = p.height
  const g = c.getContext('2d')
  const img = new ImageData(new Uint8ClampedArray(p.relief.data), p.width, p.height)
  const k = props.points.findIndex((q) => q.band === props.pick?.band && q.aspect === props.pick?.aspect) + 1
  if (k) {
    for (let i = 0; i < p.cls.length; i++) {
      if (p.cls[i] !== k) continue
      for (let j = 0; j < 3; j++) img.data[i * 4 + j] = Math.round(img.data[i * 4 + j] * 0.35 + SHADE[j] * 0.65)
    }
  }
  g.putImageData(img, 0, 0)
  g.strokeStyle = 'rgba(255,255,255,0.85)'
  g.lineWidth = 2
  g.lineJoin = 'round'
  for (const ring of p.outline) {
    g.beginPath()
    ring.forEach(([x, y], j) => (j ? g.lineTo(x, y) : g.moveTo(x, y)))
    g.closePath()
    g.stroke()
  }
}
onMounted(build)
watch(() => [props.feature?.properties?.id, props.split, props.points?.map((q) => q.height_m).join()].join('|'), build)
watch(() => props.pick, draw, { deep: true })
const heightOf = (pin) => props.points.find((q) => q.band === pin.band && q.aspect === pin.aspect)?.height_m
</script>

<template>
  <figure class="rp">
    <div class="rp-map" :style="plan ? { aspectRatio: `${plan.width} / ${plan.height}` } : null">
      <canvas ref="canvas" :aria-label="t('planAlt')"></canvas>
      <span class="rp-north" aria-hidden="true">N ↑</span>
      <template v-if="plan">
        <button v-for="pin in plan.pins" :key="pin.band + pin.aspect" type="button"
          :class="['rp-pin', { on: pick?.band === pin.band && pick?.aspect === pin.aspect }]"
          :style="{ left: `${(pin.x / plan.width) * 100}%`, top: `${(pin.y / plan.height) * 100}%` }"
          :aria-pressed="pick?.band === pin.band && pick?.aspect === pin.aspect"
          @click="emit('pick', { band: pin.band, aspect: pin.aspect })">
          {{ pin.aspect }} {{ heightOf(pin) }}
          <WarnMark v-if="marks?.[pin.band + '-' + pin.aspect]" :level="marks[pin.band + '-' + pin.aspect]" size="11" />
        </button>
      </template>
      <p v-if="!plan && !failed" class="rp-wait hint">{{ t('loading') }}</p>
    </div>
    <figcaption class="hint">{{ failed ? t('planFailed') : t('planAbout') }}</figcaption>
  </figure>
</template>

<style scoped>
.rp { margin: 8px 0; }
.rp-map { position: relative; width: 100%; min-height: 120px; border-radius: 10px; overflow: hidden; background: #0b131b; }
.rp-map canvas { display: block; width: 100%; height: 100%; }
.rp-north { position: absolute; top: 6px; left: 8px; font-size: 11px; font-weight: 700; color: #d7dee4; }
.rp-wait { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; margin: 0; }
.rp-pin { position: absolute; transform: translate(-50%, -100%); display: inline-flex; align-items: center; gap: 3px;
  padding: 2px 6px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.6); background: rgba(16,24,32,0.85);
  color: #fff; font: inherit; font-size: 11px; font-weight: 600; white-space: nowrap; min-height: 24px; }
.rp-pin::after { content: ''; position: absolute; left: 50%; bottom: -5px; transform: translateX(-50%);
  border: 4px solid transparent; border-top-color: rgba(255,255,255,0.6); border-bottom: 0; }
.rp-pin.on { background: rgb(242, 163, 64); color: #15202b; border-color: #fff; }
</style>
