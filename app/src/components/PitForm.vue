<!-- Snow pit & tests (O-18, O-22). part="quick": depth, layers (the column, PitColumn.vue, in both
     modes: Simple records thickness, hand hardness and marks; Expert grain, wetness, size, density and
     temperatures too), tests. part="more": air and snow temperatures outside the layers. In expert
     mode, tests CT / RB / PST too, and CT the fracture character (not ECT). CAAML v6 on send.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref } from 'vue'
import PitColumn from './PitColumn.vue'
import WheelPicker from './WheelPicker.vue'
import { t } from '../lib/i18n.js'
import {
  CT_CODES, ECT_CODES, FRACTURE, NO_FAILURE, NO_TAPS, PST_END, RB_CODES,
  canAddFracture, newFracture, newLayer, newTest, testLabel, testResults,
} from '../lib/pit.js'
import { confirmField, isForecast } from '../lib/forecast.js'
import FormSection from './FormSection.vue'
import Icon from './Icon.vue'

const props = defineProps({ draft: Object, part: { type: String, default: 'quick' } })
const pit = props.draft.pit

if (!pit.layers.length) pit.layers.push(newLayer())
if (!pit.tests.length) pit.tests.push(newTest('ECT'))

const TEST_TYPES = computed(() => (props.draft.detailed ? ['ECT', 'CT', 'RB', 'PST'] : ['ECT']))
// ECTV has no button: it is ECTP on tap 0 (pit.js testResults writes it as ECTV). Older drafts
// with ECTV are shown that way.
const CODES = { ECT: ECT_CODES.filter((c) => c !== 'ECTV'), CT: CT_CODES, RB: RB_CODES, PST: PST_END }
for (const x of pit.tests) {
  for (const r of [x, ...(x.more || [])]) if (r.code === 'ECTV') { r.code = 'ECTP'; r.taps = 0 }
}

// Taps: on the wheel 0–30 for ECTP (0 = ECTV), 1–30 otherwise. Shown from the start, before a result
// is picked, for the tests that count taps; hidden once a result without taps is picked (e.g. ECTX).
const hasTaps = (x) => x.type !== 'PST' && x.type !== 'RB' && !NO_TAPS.includes(x.code)
const range = (a, b, step = 1) => Array.from({ length: Math.floor((b - a) / step) + 1 }, (_, i) => a + i * step)
const TAPS_0 = range(0, 30), TAPS_1 = range(1, 30)
const tapValues = (x) => (x.code === 'ECTP' || (x.type === 'ECT' && !x.code) ? TAPS_0 : TAPS_1)
const layerSum = computed(() => pit.layers.reduce((s, l) => s + (l.thickness || 0), 0))

function num(obj, key, ev) { obj[key] = ev.target.value === '' ? null : Number(ev.target.value) }
function pick(obj, key, value) { obj[key] = obj[key] === value ? null : value }
// A result without taps (ECTX, CTV, CTN) drops taps counted before it was picked
function pickCode(r, c) {
  pick(r, 'code', c)
  if (NO_TAPS.includes(r.code)) r.taps = null
}

// 2 m+: the snow depth is not measured; the pit depth is asked instead
// The number box is as wide as its number, so number and "cm" sit centred together
const hsTyping = ref(null)
const hsChars = computed(() => Math.max(1, String(hsTyping.value ?? (pit.deep ? '> 200' : pit.hs ?? '–')).length))
function stepHs(by) { pit.hs = Math.max(5, (pit.hs ?? (by > 0 ? 95 : 105)) + by) }
function toggleDeep() {
  pit.deep = !pit.deep
  if (pit.deep) pit.hs = null
}

// Every depth where one layer changes to the next, for picking a fracture depth instead of typing it
// (the bottom of the last layer too: a fracture can run on the ground)
const boundaries = computed(() => {
  let d = 0
  const out = []
  for (const l of pit.layers) { d += l.thickness || 0; if (l.thickness) out.push(d) }
  return [...new Set(out)]
})
// A fracture lies inside the pit: no deeper than the snow depth, or than the pit dug in snow over 2 m
const depthLimit = computed(() => (pit.deep ? pit.pitDepth : pit.hs) || null)
// The depth wheel: the layer changes, or every 5 cm down to that depth before any layer; never past it
const depthValues = computed(() => {
  const lim = depthLimit.value
  const vs = boundaries.value.length ? boundaries.value : range(0, Math.max(10, lim || 200), 5)
  const inside = lim ? vs.filter((v) => v <= lim) : vs
  return inside.length ? inside : [lim ?? 0]
})

// Readings not inside a described layer (empty depth included, so a new row stays in view)
const tempsOutside = computed(() => (pit.temps || []).filter((x) => x.depth == null || !layerSum.value || x.depth > layerSum.value))
// Snow readings outside the layers: while no layer is described, or below the described ones
const showSnowTemps = computed(() => tempsOutside.value.length > 0 || !layerSum.value
  || layerSum.value < ((pit.deep ? pit.pitDepth : pit.hs) || Infinity))

const sum = computed(() => ({
  hs: pit.deep ? `2 m+${pit.pitDepth ? ` · ${t('pitDepthShort')} ${pit.pitDepth} cm` : ''}` : pit.hs != null ? `${pit.hs} cm` : '',
  layers: pit.layers.length ? `${pit.layers.length} · Σ ${layerSum.value} cm` : '',
  // Only tests with a result: a picked type alone is not repeated in the header
  tests: pit.tests.flatMap(testResults).filter((x) => x.code).map(testLabel).filter((x) => x && !x.startsWith('?')).join(' · '),
  temps: tempsOutside.value.length ? String(tempsOutside.value.length) : '',
  // Air temperature, and how many snow readings in all (inside the layers too)
  tempsAll: [props.draft.weather.airTemp != null && `${t('airShort')} ${props.draft.weather.airTemp} °C`,
    (pit.temps || []).filter((x) => x.t != null).length && `${t('snowShort')} × ${(pit.temps || []).filter((x) => x.t != null).length}`]
    .filter(Boolean).join(' · '),
}))
</script>

<template>
  <template v-if="part === 'quick'">
    <p class="r-note"><Icon name="alert" size="16" />{{ t('safety') }}</p>

    <!-- The place name is in the Time and place box (ReportMeta, O-43) -->

    <!-- Snow depth: required for every pit. Over 2 m, how deep the pit was dug instead. -->
    <FormSection icon="ruler" :title="t('hsLong')" :summary="sum.hs || t('requiredTag')">
      <p class="hs-hint"><span class="hs-req">{{ t('requiredTag') }}</span>{{ t('hsHint') }}</p>
      <div class="hs-stepper">
        <button type="button" class="hs-step" :aria-label="t('hsLess')" :disabled="pit.deep" @click="stepHs(-5)">−</button>
        <label :class="['hs-val', { off: pit.deep }]">
          <input type="number" inputmode="numeric" min="1" max="2000" :aria-label="t('hsLong')" :disabled="pit.deep"
            :value="pit.deep ? '' : (pit.hs ?? '')" :placeholder="pit.deep ? '> 200' : '–'" :style="{ width: `${hsChars + 0.2}ch` }"
            @input="hsTyping = $event.target.value" @change="num(pit, 'hs', $event); hsTyping = null" />
          <span>cm</span>
        </label>
        <button type="button" class="hs-step" :aria-label="t('hsMore')" :disabled="pit.deep" @click="stepHs(5)">+</button>
      </div>
      <div class="opts opts-4 hs-picks">
        <button v-for="v in [50, 100, 150]" :key="v" type="button" :class="['opt', { on: !pit.deep && pit.hs === v }]"
          @click="pit.deep = false; pit.hs = v">{{ v }}</button>
        <button type="button" :class="['opt', { on: pit.deep }]" @click="toggleDeep">2 m+</button>
      </div>
      <div v-if="pit.deep" class="hs-deep">
        <span class="hs-deep-h">{{ t('with2m') }}</span>
        <label for="pit-depth">{{ t('pitDepthQ').replace(/\s*\([^)]*\)$/, '') }}</label>
        <div class="hs-deep-row">
          <input id="pit-depth" class="r-input" type="number" inputmode="numeric" min="1" :value="pit.pitDepth ?? ''" @change="num(pit, 'pitDepth', $event)" />
          <span class="fine">{{ t('pitDepthNote') }}</span>
        </div>
      </div>
    </FormSection>

    <!-- The layer-first column (O-41), in both modes (O-43): Simple hides grain type, wetness,
         sizes, density and temperatures, and offers the quick marks -->
    <FormSection icon="pit" :title="t('layers')" :summary="sum.layers">
      <PitColumn :pit="pit" :expert="draft.detailed" />
    </FormSection>

    <FormSection icon="test" :title="t('tests')" :summary="sum.tests"><div>
      <div v-for="(x, i) in pit.tests" :key="i" class="r-sub">
        <div v-if="TEST_TYPES.length > 1 || pit.tests.length > 1" class="r-sub-head">
          <div v-if="TEST_TYPES.length > 1" class="opts opts-4 r-grow">
            <button v-for="ty in TEST_TYPES" :key="ty" type="button" :class="['opt', { on: x.type === ty }]"
              @click="x.type = ty; x.code = null; x.more = []">{{ ty }}</button>
          </div>
          <span v-else class="r-grow">{{ x.type }}</span>
          <button v-if="pit.tests.length > 1" type="button" class="icon-btn" :aria-label="t('remove')"
            @click="pit.tests.splice(i, 1)"><Icon name="trash" size="16" /></button>
        </div>
        <p class="r-label">{{ TEST_TYPES.length === 1 && pit.tests.length === 1 ? `ECT · ${t('result')}` : t('result') }}</p>
        <div :class="['opts', `opts-${CODES[x.type].length > 4 ? 4 : CODES[x.type].length}`]">
          <button v-for="c in CODES[x.type]" :key="c" type="button" :class="['opt', { on: x.code === c }]"
            @click="pickCode(x, c)">{{ c }}</button>
        </div>
        <div v-if="x.type === 'PST'" class="r-row">
          <label class="r-field"><span>{{ t('cutLength') }}</span>
            <input class="r-input" type="number" inputmode="numeric" :value="x.cut ?? ''" @change="num(x, 'cut', $event)" /></label>
          <label class="r-field"><span>{{ t('columnLength') }}</span>
            <input class="r-input" type="number" inputmode="numeric" :value="x.column ?? ''" @change="num(x, 'column', $event)" /></label>
        </div>
        <!-- Taps and depth: typed, or picked on a wheel (taps 0–30; depths = the layer changes) -->
        <div v-if="hasTaps(x)" class="r-wheel">
          <span class="r-label">{{ t('taps') }}</span>
          <WheelPicker v-model="x.taps" :values="tapValues(x)" :min="0" :max="30" :label="t('taps')" />
          <p v-if="x.code === 'ECTP' && x.taps === 0" class="fine">{{ t('ectv0') }}</p>
        </div>
        <div v-if="!NO_FAILURE.includes(x.code)" class="r-wheel">
          <span class="r-label">{{ t('depthCm') }}</span>
          <WheelPicker v-model="x.depth" :values="depthValues" :min="0" :max="depthLimit ?? undefined" unit="cm" :label="t('depthCm')" />
        </div>
        <template v-if="draft.detailed && x.type === 'CT'">
          <p class="r-label">{{ t('fracture') }}</p>
          <div class="opts opts-5">
            <button v-for="f in FRACTURE" :key="f" type="button" :class="['opt', { on: x.fracture === f }]"
              @click="pick(x, 'fracture', f)">{{ f }}</button>
          </div>
        </template>

        <!-- Further fractures in the same column (ECTN2@31, ECTN9@24, …) -->
        <template v-if="canAddFracture(x)">
          <div v-for="(f, j) in x.more || []" :key="'f' + j" class="r-frac">
            <div class="r-sub-head">
              <span>{{ t('fractureN') }} {{ j + 2 }}</span>
              <button type="button" class="icon-btn" :aria-label="t('remove')" @click="x.more.splice(j, 1)"><Icon name="trash" size="16" /></button>
            </div>
            <div class="opts opts-4">
              <button v-for="c in CODES[x.type].filter((c) => !NO_FAILURE.includes(c))" :key="c" type="button"
                :class="['opt', { on: f.code === c }]" @click="pickCode(f, c)">{{ c }}</button>
            </div>
            <div v-if="hasTaps({ ...f, type: x.type })" class="r-wheel">
              <span class="r-label">{{ t('taps') }}</span>
              <WheelPicker v-model="f.taps" :values="tapValues({ ...f, type: x.type })" :min="0" :max="30" :label="t('taps')" />
              <p v-if="f.code === 'ECTP' && f.taps === 0" class="fine">{{ t('ectv0') }}</p>
            </div>
            <div class="r-wheel">
              <span class="r-label">{{ t('depthCm') }}</span>
              <WheelPicker v-model="f.depth" :values="depthValues" :min="0" :max="depthLimit ?? undefined" unit="cm" :label="t('depthCm')" />
            </div>
            <div v-if="draft.detailed && x.type === 'CT'" class="opts opts-5">
              <button v-for="fc in FRACTURE" :key="fc" type="button" :class="['opt', { on: f.fracture === fc }]"
                @click="pick(f, 'fracture', fc)">{{ fc }}</button>
            </div>
          </div>
          <button type="button" class="r-add r-add-sm" @click="(x.more ||= []).push(newFracture(x))">
            <Icon name="plus" size="16" />{{ t('addFracture') }}</button>
        </template>
      </div>
      <button type="button" class="r-add" @click="pit.tests.push(newTest(draft.detailed ? 'CT' : 'ECT'))"><Icon name="plus" size="16" />{{ t('addTest') }}</button>
    </div></FormSection>
  </template>

  <template v-else>
    <!-- One temperature section (O-43): the air temperature (the top of the profile; the rest of the
         weather is the Observations report's, O-42), then snow readings with no layer around them:
         before any layer is described, or below the described ones. Readings inside a layer are
         entered in that layer (O-41). -->
    <FormSection icon="thermo" :title="t('pitTemps')" :summary="sum.tempsAll" :open="false">
      <label class="r-field"><span>{{ t('airTemp') }}</span>
        <input :class="['r-input', { fc: isForecast(draft.weather, 'airTemp') }]" type="number" inputmode="decimal" step="0.5"
          :value="draft.weather.airTemp ?? ''" @change="num(draft.weather, 'airTemp', $event); confirmField(draft.weather, 'airTemp')" /></label>
      <p v-if="isForecast(draft.weather, 'airTemp')" class="fine fc-note">{{ t('fcNote') }}</p>

      <template v-if="showSnowTemps">
        <p class="r-label">{{ layerSum ? t('tempsOutside') : t('temps') }}</p>
        <p v-if="layerSum" class="fine">{{ t('tempsInLayers') }}</p>
      </template>
      <p v-else-if="layerSum" class="fine">{{ t('tempsInLayers') }}</p>
      <div v-for="(x, i) in tempsOutside" :key="i" class="r-row">
        <label class="r-field"><span>{{ t('pcTempDepth') }}</span>
          <input class="r-input" type="number" inputmode="numeric" :value="x.depth ?? ''" @change="num(x, 'depth', $event)" /></label>
        <label class="r-field"><span>{{ t('tempC') }}</span>
          <input class="r-input" type="number" inputmode="decimal" step="0.1" :value="x.t ?? ''" @change="num(x, 't', $event)" /></label>
      </div>
      <button v-if="showSnowTemps" type="button" class="r-add" @click="pit.temps.push({ depth: null, t: null })"><Icon name="plus" size="16" />{{ t('addTempShort') }}</button>
    </FormSection>
  </template>
</template>
