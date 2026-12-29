<!-- Snow pit & tests (O-18, O-22). part="quick": depth, layers (thickness, hand hardness, marks), tests.
     part="more": snow temperatures. In expert mode (lib/mode.js), layers also take grain, wetness, size and
     density, and tests CT / RB / PST and the fracture character. CAAML v6 on send.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import PitColumn from './PitColumn.vue'
import { t } from '../lib/i18n.js'
import {
  CT_CODES, ECT_CODES, FRACTURE, HARDNESS, MARKS, NO_FAILURE, NO_TAPS, PST_END, RB_CODES,
  canAddFracture, hardnessHint, newFracture, newLayer, newTest, testLabel, testResults,
} from '../lib/pit.js'
import { hardnessIndex } from '../lib/profile.js'
import FormSection from './FormSection.vue'
import WeatherSection from './WeatherSection.vue'
import Icon from './Icon.vue'

const props = defineProps({ draft: Object, part: { type: String, default: 'quick' } })
const pit = props.draft.pit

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

// 2 m+: the snow depth is not measured; the pit depth is asked instead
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

// Readings not inside a described layer (empty depth included, so a new row stays in view)
const tempsOutside = computed(() => (pit.temps || []).filter((x) => x.depth == null || !layerSum.value || x.depth > layerSum.value))

const sum = computed(() => ({
  hs: pit.deep ? `2 m+${pit.pitDepth ? ` · ${t('pitDepthShort')} ${pit.pitDepth} cm` : ''}` : pit.hs != null ? `${pit.hs} cm` : '',
  layers: pit.layers.length ? `${pit.layers.length} · Σ ${layerSum.value} cm` : '',
  // Only tests with a result: a picked type alone is not repeated in the header
  tests: pit.tests.flatMap(testResults).filter((x) => x.code).map(testLabel).filter((x) => x && !x.startsWith('?')).join(' · '),
  temps: tempsOutside.value.length ? String(tempsOutside.value.length) : '',
}))
</script>

<template>
  <template v-if="part === 'quick'">
    <p class="r-note"><Icon name="alert" size="16" />{{ t('safety') }}</p>

    <FormSection icon="pin" :title="t('siteName')" :summary="pit.siteName || ''" :open="!!pit.siteName">
      <input class="r-input" type="text" maxlength="80" :placeholder="t('siteNameHint')" :value="pit.siteName ?? ''"
        @change="pit.siteName = $event.target.value.trim() || null" />
    </FormSection>

    <!-- Snow depth: required for every pit. Over 2 m, how deep the pit was dug instead. -->
    <FormSection icon="ruler" :title="t('hsLong')" :summary="sum.hs || t('requiredTag')">
      <p class="hs-hint"><span class="hs-req">{{ t('requiredTag') }}</span>{{ t('hsHint') }}</p>
      <div class="hs-stepper">
        <button type="button" class="hs-step" :aria-label="t('hsLess')" :disabled="pit.deep" @click="stepHs(-5)">−</button>
        <label :class="['hs-val', { off: pit.deep }]">
          <input type="number" inputmode="numeric" min="1" max="2000" :aria-label="t('hsLong')" :disabled="pit.deep"
            :value="pit.deep ? '' : (pit.hs ?? '')" :placeholder="pit.deep ? '> 200' : '–'" @change="num(pit, 'hs', $event)" />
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

    <!-- Expert mode: the layer-first column (O-41) -->
    <FormSection v-if="draft.detailed" icon="pit" :title="t('layers')" :summary="sum.layers">
      <PitColumn :pit="pit" />
    </FormSection>

    <FormSection v-else icon="pit" :title="t('layers')" :summary="sum.layers">
      <p v-if="pit.hs && layerSum" class="r-label"><span class="r-right">Σ {{ layerSum }} / {{ pit.hs }} cm</span></p>

      <div v-for="(l, i) in pit.layers" :key="i" class="r-sub">
        <div class="r-sub-head">
          <span>#{{ i + 1 }}</span>
          <button v-if="pit.layers.length > 1" type="button" class="icon-btn" :aria-label="t('remove')"
            @click="pit.layers.splice(i, 1)"><Icon name="trash" size="16" /></button>
        </div>
        <label class="r-field"><span>{{ t('thickness') }}</span>
          <input class="r-input" type="number" inputmode="numeric" min="0" :value="l.thickness ?? ''" @change="num(l, 'thickness', $event)" /></label>
        <p class="r-label">{{ t('hardness') }}</p>
        <div class="opts opts-6">
          <button v-for="h in HARDNESS" :key="h" type="button" :class="['opt', { on: l.hardness === h }]"
            @click="pick(l, 'hardness', h)">{{ h }}</button>
        </div>
        <div class="opts r-gap">
          <button v-for="m in MARKS" :key="m" type="button" :class="['opt', { on: l.marks.includes(m) }]"
            @click="toggleMark(l, m)">{{ t(`m_${m}`) }}</button>
        </div>
        <p v-if="hardnessHint(l, hardnessIndex)" class="hh-note">{{ t(hardnessHint(l, hardnessIndex)) }}</p>
      </div>
      <button type="button" class="r-add" @click="pit.layers.push(newLayer())"><Icon name="plus" size="16" />{{ t('addLayerShort') }}</button>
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
        <div class="opts opts-4">
          <button v-for="c in CODES[x.type]" :key="c" type="button" :class="['opt', { on: x.code === c }]"
            @click="pick(x, 'code', c)">{{ c }}</button>
        </div>
        <div class="r-row">
          <label v-if="x.type !== 'PST' && x.type !== 'RB' && !NO_TAPS.includes(x.code)" class="r-field"><span>{{ t('taps') }}</span>
            <input class="r-input" type="number" inputmode="numeric" min="0" max="35" :value="x.taps ?? ''" @change="num(x, 'taps', $event)" /></label>
          <label v-if="x.type === 'PST'" class="r-field"><span>{{ t('cutLength') }}</span>
            <input class="r-input" type="number" inputmode="numeric" :value="x.cut ?? ''" @change="num(x, 'cut', $event)" /></label>
          <label v-if="x.type === 'PST'" class="r-field"><span>{{ t('columnLength') }}</span>
            <input class="r-input" type="number" inputmode="numeric" :value="x.column ?? ''" @change="num(x, 'column', $event)" /></label>
          <label v-if="!boundaries.length" class="r-field"><span>{{ t('depthCm') }}</span>
            <input class="r-input" type="number" inputmode="numeric" min="0" :value="x.depth ?? ''" @change="num(x, 'depth', $event)" /></label>
        </div>
        <!-- With layers: the depth field offers every layer change as a quick pick; typing stays possible -->
        <div v-if="boundaries.length && !NO_FAILURE.includes(x.code)" class="r-depth">
          <span class="r-label">{{ t('depthCm') }} · {{ t('layerChanges') }}</span>
          <div class="r-bounds">
            <input class="r-input" type="number" inputmode="numeric" min="0" :aria-label="t('depthCm')" :value="x.depth ?? ''" @change="num(x, 'depth', $event)" />
            <button v-for="b in boundaries" :key="b" type="button" :class="['opt', { on: x.depth === b }]" @click="x.depth = b">{{ b }}</button>
          </div>
        </div>
        <template v-if="draft.detailed && (x.type === 'CT' || x.type === 'ECT')">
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
                :class="['opt', { on: f.code === c }]" @click="pick(f, 'code', c)">{{ c }}</button>
            </div>
            <div class="r-row">
              <label v-if="x.type !== 'RB' && !NO_TAPS.includes(f.code)" class="r-field"><span>{{ t('taps') }}</span>
                <input class="r-input" type="number" inputmode="numeric" min="0" max="35" :value="f.taps ?? ''" @change="num(f, 'taps', $event)" /></label>
              <label v-if="!boundaries.length" class="r-field"><span>{{ t('depthCm') }}</span>
                <input class="r-input" type="number" inputmode="numeric" min="0" :value="f.depth ?? ''" @change="num(f, 'depth', $event)" /></label>
            </div>
            <div v-if="boundaries.length" class="r-depth">
              <span class="r-label">{{ t('depthCm') }} · {{ t('layerChanges') }}</span>
              <div class="r-bounds">
                <input class="r-input" type="number" inputmode="numeric" min="0" :aria-label="t('depthCm')" :value="f.depth ?? ''" @change="num(f, 'depth', $event)" />
                <button v-for="b in boundaries" :key="b" type="button" :class="['opt', { on: f.depth === b }]" @click="f.depth = b">{{ b }}</button>
              </div>
            </div>
            <div v-if="draft.detailed && (x.type === 'CT' || x.type === 'ECT')" class="opts opts-5">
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
    <WeatherSection :draft="draft" />

    <!-- Temperatures are entered inside the layers (O-41); this list is for readings with no layer
         around them: before any layer is described, or below the described ones -->
    <FormSection v-if="tempsOutside.length || !layerSum || layerSum < ((pit.deep ? pit.pitDepth : pit.hs) || Infinity)" icon="thermo" :title="layerSum ? t('tempsOutside') : t('temps')"
      :summary="sum.temps" :open="false">
      <div v-for="(x, i) in tempsOutside" :key="i" class="r-row">
        <label class="r-field"><span>{{ t('pcTempDepth') }}</span>
          <input class="r-input" type="number" inputmode="numeric" :value="x.depth ?? ''" @change="num(x, 'depth', $event)" /></label>
        <label class="r-field"><span>{{ t('tempC') }}</span>
          <input class="r-input" type="number" inputmode="decimal" step="0.1" :value="x.t ?? ''" @change="num(x, 't', $event)" /></label>
      </div>
      <button type="button" class="r-add" @click="pit.temps.push({ depth: null, t: null })"><Icon name="plus" size="16" />{{ t('addTempShort') }}</button>
    </FormSection>
  </template>
</template>
