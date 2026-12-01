<!-- Snow pit & tests: quick (thickness, hand hardness, simple marks, ECT) and detailed
     (grain type and size, wetness, density, temperatures, CT / RB / PST). CAAML v6 on send (O-18, O-22).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref } from 'vue'
import { t } from '../lib/i18n.js'
import {
  CT_CODES, ECT_CODES, FRACTURE, GRAINS, HARDNESS, MARKS, PST_END, RB_CODES, WETNESS,
  newLayer, newTest, testLabel,
} from '../lib/pit.js'

const props = defineProps({ draft: Object })
const pit = props.draft.pit
const help = ref(null) // which ⓘ is open (texts come later, O-23)

if (!pit.layers.length) pit.layers.push(newLayer())
if (!pit.tests.length) pit.tests.push(newTest('ECT'))

const TEST_TYPES = computed(() => (props.draft.detailed ? ['ECT', 'CT', 'RB', 'PST'] : ['ECT']))
const CODES = { ECT: ECT_CODES, CT: CT_CODES, RB: RB_CODES, PST: PST_END }
const layerSum = computed(() => pit.layers.reduce((s, l) => s + (l.thickness || 0), 0))

function num(obj, key, ev) { obj[key] = ev.target.value === '' ? null : Number(ev.target.value) }
function pick(obj, key, value) { obj[key] = obj[key] === value ? null : value }
function toggleMark(l, m) {
  const i = l.marks.indexOf(m)
  if (i >= 0) l.marks.splice(i, 1); else l.marks.push(m)
}
function showHelp(key) { help.value = help.value === key ? null : key }
</script>

<template>
  <p class="status">⚠ {{ t('safety') }}</p>

  <label class="field"><span>{{ t('hs') }}</span>
    <input type="number" inputmode="numeric" min="0" :value="pit.hs ?? ''" @change="num(pit, 'hs', $event)" /></label>

  <h2>{{ t('layers') }}
    <button type="button" class="info" @click="showHelp('layers')" :aria-label="t('howTo')">ⓘ</button></h2>
  <p v-if="help === 'layers'" class="hint">{{ t('howToSoon') }}</p>
  <p class="hint" v-if="pit.hs && layerSum">Σ {{ layerSum }} / {{ pit.hs }} cm</p>

  <div v-for="(l, i) in pit.layers" :key="i" class="card">
    <div class="row">
      <label class="field"><span>#{{ i + 1 }} · {{ t('thickness') }}</span>
        <input type="number" inputmode="numeric" min="0" :value="l.thickness ?? ''" @change="num(l, 'thickness', $event)" /></label>
    </div>
    <p class="hint">{{ t('hardness') }}
      <button type="button" class="info" @click="showHelp('hardness')" :aria-label="t('howTo')">ⓘ</button></p>
    <p v-if="help === 'hardness'" class="hint">{{ t('howToSoon') }}</p>
    <div class="grid6">
      <button v-for="h in HARDNESS" :key="h" type="button" :class="['toggle', { on: l.hardness === h }]"
        @click="pick(l, 'hardness', h)">{{ h }}</button>
    </div>
    <div class="grid" style="margin-top:10px">
      <button v-for="m in MARKS" :key="m" type="button" :class="['toggle', { on: l.marks.includes(m) }]"
        @click="toggleMark(l, m)">{{ t(`m_${m}`) }}</button>
    </div>
    <template v-if="draft.detailed">
      <p class="hint">{{ t('grain') }}</p>
      <div class="grid5">
        <button v-for="g in GRAINS" :key="g" type="button" :class="['toggle', { on: l.grain === g }]"
          @click="pick(l, 'grain', g)">{{ g }}</button>
      </div>
      <p class="hint">{{ t('wetness') }}</p>
      <div class="grid5">
        <button v-for="w in WETNESS" :key="w" type="button" :class="['toggle', { on: l.wetness === w }]"
          @click="pick(l, 'wetness', w)">{{ w }}</button>
      </div>
      <div class="row">
        <label class="field"><span>{{ t('grainSize') }}</span>
          <input type="number" inputmode="decimal" step="0.25" :value="l.grainSize ?? ''" @change="num(l, 'grainSize', $event)" /></label>
        <label class="field"><span>{{ t('density') }}</span>
          <input type="number" inputmode="numeric" :value="l.density ?? ''" @change="num(l, 'density', $event)" /></label>
      </div>
    </template>
    <button v-if="pit.layers.length > 1" type="button" class="btn danger wide" @click="pit.layers.splice(i, 1)">{{ t('remove') }}</button>
  </div>
  <button type="button" class="btn wide" @click="pit.layers.push(newLayer())">{{ t('addLayer') }}</button>

  <h2>{{ t('tests') }}</h2>
  <div v-for="(x, i) in pit.tests" :key="i" class="card">
    <div class="grid4">
      <button v-for="ty in TEST_TYPES" :key="ty" type="button" :class="['toggle', { on: x.type === ty }]"
        @click="x.type = ty; x.code = null">{{ ty }}</button>
    </div>
    <p class="hint">{{ t('result') }}
      <button type="button" class="info" @click="showHelp('test-' + x.type)" :aria-label="t('howTo')">ⓘ</button></p>
    <p v-if="help === 'test-' + x.type" class="hint">{{ t('howToSoon') }}</p>
    <div class="grid4">
      <button v-for="c in CODES[x.type]" :key="c" type="button" :class="['toggle', { on: x.code === c }]"
        @click="pick(x, 'code', c)">{{ c }}</button>
    </div>
    <div class="row">
      <label v-if="x.type !== 'PST' && x.type !== 'RB'" class="field"><span>{{ t('taps') }}</span>
        <input type="number" inputmode="numeric" min="0" max="35" :value="x.taps ?? ''" @change="num(x, 'taps', $event)" /></label>
      <label v-if="x.type === 'PST'" class="field"><span>{{ t('cutLength') }}</span>
        <input type="number" inputmode="numeric" :value="x.cut ?? ''" @change="num(x, 'cut', $event)" /></label>
      <label v-if="x.type === 'PST'" class="field"><span>{{ t('columnLength') }}</span>
        <input type="number" inputmode="numeric" :value="x.column ?? ''" @change="num(x, 'column', $event)" /></label>
      <label class="field"><span>{{ t('depthCm') }}</span>
        <input type="number" inputmode="numeric" min="0" :value="x.depth ?? ''" @change="num(x, 'depth', $event)" /></label>
    </div>
    <template v-if="draft.detailed && (x.type === 'CT' || x.type === 'ECT')">
      <p class="hint">{{ t('fracture') }}</p>
      <div class="grid5">
        <button v-for="f in FRACTURE" :key="f" type="button" :class="['toggle', { on: x.fracture === f }]"
          @click="pick(x, 'fracture', f)">{{ f }}</button>
      </div>
    </template>
    <p class="test-label">{{ testLabel(x) }}</p>
    <button v-if="pit.tests.length > 1" type="button" class="btn danger wide" @click="pit.tests.splice(i, 1)">{{ t('remove') }}</button>
  </div>
  <button type="button" class="btn wide" @click="pit.tests.push(newTest(draft.detailed ? 'CT' : 'ECT'))">+ {{ t('tests') }}</button>

  <template v-if="draft.detailed">
    <h2>{{ t('temps') }}</h2>
    <div v-for="(x, i) in pit.temps" :key="i" class="row">
      <label class="field"><span>{{ t('depthCm') }}</span>
        <input type="number" inputmode="numeric" :value="x.depth ?? ''" @change="num(x, 'depth', $event)" /></label>
      <label class="field"><span>{{ t('tempC') }}</span>
        <input type="number" inputmode="decimal" step="0.1" :value="x.t ?? ''" @change="num(x, 't', $event)" /></label>
    </div>
    <button type="button" class="btn wide" @click="pit.temps.push({ depth: null, t: null })">{{ t('addTemp') }}</button>
  </template>
</template>
