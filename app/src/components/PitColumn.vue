<!-- Pit form, layer first (O-41; both modes since O-43): the pit as one column built from the surface
     down. A strip drawn to scale beside a list of layers; tap a layer to edit it in place.
     Expert: thickness, hardness, grain, size, density, wetness, snow temperatures at depths inside it.
     Simple: thickness, hardness and the quick marks (crust, ice, facets, wet), which stand in for
     grain type and wetness. Values from the other mode are kept and still shown. Test fractures sit between the
     layers they fractured at, so the weak layer is never asked: it is where a test fractured.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref } from 'vue'
import { t } from '../lib/i18n.js'
import { GRAINS, HARDNESS_STEPS, MARKS, WETNESS, fitTypes, grainFits, hardnessHint, markFits, newLayer, testResults } from '../lib/pit.js'
import { GRAIN, grainBase, hardnessIndex } from '../lib/profile.js'
import { signsLevel, structuralSigns, testSign } from '../lib/signs.js'
import Icon from './Icon.vue'
import WarnMark from './WarnMark.vue'
import WheelPicker from './WheelPicker.vue'

// seen: the signs observed on the way (draft.signs), which with a test sign make "many"
const props = defineProps({ pit: Object, expert: Boolean, seen: Array })
const pit = props.pit
const editing = ref(pit.layers.length === 1 && !pit.layers[0].thickness ? 0 : null)

const MARK_GRAIN = { ice: 'IF', crust: 'MFcr', facets: 'FC' }
const grainOf = (l) => l.grain || (l.marks || []).map((m) => MARK_GRAIN[m]).find(Boolean) || null
for (const l of pit.layers) l.marks ||= [] // drafts from before marks
pit.temps ||= []

// Snow temperatures live in pit.temps ({ depth, t }), each at the depth it was measured. A layer
// shows and adds the readings inside it, so a reordered layer leaves them at their depth, like the
// test fractures. Drafts from the first column kept one reading per layer (tempTop): moved here.
{
  let top = 0
  for (const l of pit.layers) {
    if (l.tempTop != null) {
      if (!pit.temps.some((x) => x.depth === top)) pit.temps.push({ depth: top, t: l.tempTop })
      l.tempTop = null
    }
    top += l.thickness || 0
  }
}

// The layers never reach below the snow depth (O-43). Over 2 m the snow depth is not measured, so
// there is no limit: the pit's depth is simply the layers' sum.
const limit = computed(() => (pit.deep ? null : pit.hs) || null)

const rows = computed(() => {
  let top = 0
  return pit.layers.map((l, i) => {
    const r = { l, i, top, bottom: top + (l.thickness || 0) }
    top = r.bottom
    return r
  })
})
const described = computed(() => rows.value.at(-1)?.bottom ?? 0)
const total = computed(() => Math.max(limit.value || 0, described.value, 1))

// Every fracture of every test, with the test's number
const fractures = computed(() => pit.tests.flatMap((x, i) => testResults(x)
  .filter((r) => r.depth != null && r.code && !['ECTX', 'CTN', 'RB7'].includes(r.code))
  .map((r) => ({ n: i + 1, depth: r.depth, text: `${r.code}${r.taps != null ? r.taps : ''}`, sign: testSign(r) }))))
// The strongest sign of instability among fractures (lib/signs.js): 2 a sign, 1 weaker, 0 none
const signOf = (fs) => Math.max(0, ...fs.map((f) => f.sign))
const fracsAt = (d) => fractures.value.filter((f) => f.depth === d)
const fracsIn = (r) => fractures.value.filter((f) => f.depth >= r.top && f.depth < r.bottom)
const CIRCLED = (n) => (n >= 1 && n <= 20 ? String.fromCharCode(0x2460 + n - 1) : `(${n})`)
const fracText = (fs) => fs.map((f) => `${CIRCLED(f.n)} ${f.text}`).join(' · ')

// Signs from the layers themselves (lib/signs.js structuralSigns), on the layers as the report stores
// them (pit.js toCaaml); keyed here by the layer's index
const caamlLayers = computed(() => rows.value.filter((r) => r.l.thickness > 0).map((r) => ({
  i: r.i, depthTop: r.top, thickness: r.l.thickness, hardness: r.l.hardness,
  grainFormPrimary: grainOf(r.l) || undefined,
  grainFormSecondary: (r.l.grain && r.l.grain2 && r.l.grain2 !== r.l.grain && r.l.grain2) || undefined,
  grainSize: r.l.grainSize != null || r.l.grainSizeMax != null ? { avg: r.l.grainSize ?? r.l.grainSizeMax } : undefined,
})))
const structural = computed(() => new Map([...structuralSigns(caamlLayers.value)].map(([l, s]) => [l.i, s])))
// A layer's caution mark: the strongest of its fractures' signs and its structure's
const rowSign = (r) => Math.max(signOf(fracsIn(r)), structural.value.get(r.i)?.sign ?? 0)
const flagText = (s) => s.flags.map((f) => t(`fl_${f}`)).join(', ')
// The pit's level of signs, and its explanation under "More"
const level = computed(() => signsLevel({ tests: pit.tests.flatMap(testResults), layers: caamlLayers.value, seen: props.seen }))
const more = ref(false)

// The readings inside a layer, top included; the last layer takes its bottom too
const tempsIn = (r) => pit.temps
  .filter((x) => x.depth != null && x.depth >= r.top && (x.depth < r.bottom || (r.i === pit.layers.length - 1 && x.depth === r.bottom)))
  .sort((a, b) => a.depth - b.depth)
// Shown on the closed row: the one reading, or the range of several
function tempText(r) {
  const v = tempsIn(r).map((x) => x.t).filter((x) => x != null)
  if (!v.length) return ''
  const lo = Math.min(...v), hi = Math.max(...v)
  return lo === hi ? `${lo} °C` : `${hi} … ${lo} °C`
}
// A new reading at the top of the layer, then every 10 cm down (inside the layer)
function addTemp(r) {
  const ds = tempsIn(r).map((x) => x.depth)
  // the bottom of a layer is the next one's top, so only the last layer reaches it
  const deepest = r.i === pit.layers.length - 1 ? r.bottom : Math.max(r.top, r.bottom - 1)
  const d = !ds.length ? r.top : Math.min(Math.max(...ds) + 10, deepest)
  pit.temps.push({ depth: d, t: null })
}
const removeTemp = (x) => pit.temps.splice(pit.temps.indexOf(x), 1)

// The closed row: what this mode records (in Simple, the marks; a grain from expert mode still shows)
function summary(l) {
  if (!props.expert) {
    return [l.grain && [l.grain, l.grain2].filter(Boolean).join('/'), l.marks.map((m) => t(`m_${m}`)).join(', ')]
      .filter(Boolean).join(' · ')
  }
  return [l.grain && [l.grain, l.grain2].filter(Boolean).join('/'),
    (l.grainSize != null || l.grainSizeMax != null) && `${[l.grainSize, l.grainSizeMax].filter((v) => v != null).join('–')} mm`,
    l.wetness, l.density != null && `${l.density} kg/m³`,
    !l.grain && l.marks.map((m) => t(`m_${m}`)).join(', ')].filter(Boolean).join(' · ')
}

// The to-scale strip: each layer as a hardness bar in its grain colour
const strip = computed(() => rows.value.map((r) => {
  const g = grainBase(grainOf(r.l))
  const hi = hardnessIndex(r.l.hardness)
  return { key: r.i, top: (r.top / total.value) * 100, h: ((r.bottom - r.top) / total.value) * 100,
    w: hi == null ? 0 : (hi / 6) * 100, fill: g ? GRAIN[g].c : '#8aa1b5', on: editing.value === r.i }
}))
const stripFracs = computed(() => [...new Set(fractures.value.map((f) => f.depth))]
  .map((d) => ({ y: (Math.min(d, total.value) / total.value) * 100, sign: signOf(fracsAt(d)) })))
// The caution marks on the strip, at the middle of each layer with a sign
const stripWarn = computed(() => rows.value.filter((r) => r.bottom > r.top && rowSign(r))
  .map((r) => ({ key: r.i, y: (((r.top + r.bottom) / 2) / total.value) * 100, sign: rowSign(r) })))

function num(obj, key, ev) { obj[key] = ev.target.value === '' ? null : Number(ev.target.value) }
function pick(obj, key, value) { obj[key] = obj[key] === value ? null : value }
// The marks are a type (crust, ice or facets: one at a time, a layer is one of them) and wet, which
// goes with any type or alone. Tapping a type replaces the other; tapping it again clears it.
const TYPE_MARKS = ['crust', 'ice', 'facets']
function toggleMark(l, m) {
  const i = l.marks.indexOf(m)
  if (i >= 0) { l.marks.splice(i, 1); return }
  if (TYPE_MARKS.includes(m)) l.marks = l.marks.filter((x) => !TYPE_MARKS.includes(x))
  l.marks.push(m)
}
// The hardness leads (GRAIN_HARDNESS): the types and marks it rules out are disabled, and when the
// slider is let go on a hardness that rules out the chosen ones, they are taken off. Dragging over
// a step on the way takes nothing off.
function setHard(l, ev) {
  l.hardness = HARDNESS_STEPS[ev.target.value]
  fitTypes(l)
}
// The depth where the layer ends, as read on the ruler, picked on a wheel of 1 cm steps. A layer's
// bottom is the border it shares with the next layer, so moving it changes both thicknesses and
// leaves the next layer's bottom where it is. When the next layer is down to 1 cm, the border pushes
// it on, and its bottom pushes the one below, and so on. Moving up, the next layer grows.
// The deepest a border can go: the snow depth, less 1 cm for each described layer below it
// (2 m+: 150 cm past the deepest of top and bottom, so the wheel grows as it is turned).
const below = (r) => pit.layers.slice(r.i + 1).filter((l) => l.thickness).length
const maxBottom = (r) => (limit.value ? Math.max(r.top + 1, limit.value - below(r)) : Math.max(r.top, r.bottom) + 150)
function bottomValues(r) {
  return Array.from({ length: Math.max(1, maxBottom(r) - r.top) }, (_, k) => r.top + 1 + k)
}
function setBottom(r, v) {
  if (v == null || Number.isNaN(v)) { r.l.thickness = null; return }
  const b = Math.min(maxBottom(r), Math.max(r.top + 1, Math.round(v)))
  let old = r.top + (r.l.thickness || 0) // each layer's bottom before the move, going down
  let prev = b // the border above the layer being fitted, after the move
  r.l.thickness = b - r.top
  for (const l of pit.layers.slice(r.i + 1)) {
    if (!l.thickness) continue // a layer with no thickness yet stays without one
    old += l.thickness
    const bottom = Math.max(old, prev + 1) // stays put, unless pushed: never thinner than 1 cm
    l.thickness = bottom - prev
    prev = bottom
  }
}
// The last layer can reach the snow depth (or the pit's depth) in one tap
const toLimit = (r) => limit.value && r.i === pit.layers.length - 1 && limit.value > r.top && r.bottom !== limit.value

function addLayer() {
  const l = newLayer()
  const left = limit.value ? limit.value - described.value : null
  if (left != null && left > 0 && left <= 10) l.thickness = left
  pit.layers.push(l)
  editing.value = pit.layers.length - 1
}
// Reordering: drag a layer by its handle (or press ↑ / ↓ on it). A layer missed on the way down is
// added at the bottom and dragged into place. Depths follow the new order; fractures stay at their
// depth.
const list = ref(null)
const dragging = ref(null)
function move(from, to) {
  if (to < 0 || to >= pit.layers.length || from === to) return
  const [l] = pit.layers.splice(from, 1)
  pit.layers.splice(to, 0, l)
  if (editing.value === from) editing.value = to
  else if (editing.value === to) editing.value = from
  if (dragging.value === from) dragging.value = to
}
function dragStart(i, e) {
  dragging.value = i
  try { e.currentTarget.setPointerCapture(e.pointerId) } catch { /* no capture: moves still follow the pointer over the list */ }
}
function dragMove(e) {
  const i = dragging.value
  if (i == null) return
  const els = list.value?.querySelectorAll(':scope > .pc-row')
  if (!els) return
  const mid = (el) => { const b = el.getBoundingClientRect(); return b.top + b.height / 2 }
  if (els[i - 1] && e.clientY < mid(els[i - 1])) move(i, i - 1)
  else if (els[i + 1] && e.clientY > mid(els[i + 1])) move(i, i + 1)
}
function dragEnd() { dragging.value = null }
function remove(i) {
  pit.layers.splice(i, 1)
  editing.value = null
}
</script>

<template>
  <p class="pc-status fine">
    {{ described }}{{ limit ? ` / ${limit}` : '' }} cm {{ t('pcDescribed') }}
    <span v-if="limit && described > limit" class="pc-over">· {{ t('pcOver') }}</span>
  </p>
  <div class="pc">
    <div class="pc-strip" aria-hidden="true">
      <div v-for="s in strip" :key="s.key" :class="['pc-s', { on: s.on }]" :style="{ top: `${s.top}%`, height: `${s.h}%` }">
        <i :style="{ width: `${s.w}%`, background: s.fill }"></i>
      </div>
      <div v-if="described < total" class="pc-s pc-rest" :style="{ top: `${(described / total) * 100}%`, height: `${100 - (described / total) * 100}%` }"></div>
      <b v-for="(f, k) in stripFracs" :key="'f' + k" :class="['pc-sf', `sign${f.sign}`]" :style="{ top: `${f.y}%` }"></b>
      <WarnMark v-for="w in stripWarn" :key="'w' + w.key" class="pc-sw" :level="w.sign" size="14" :style="{ top: `${w.y}%` }" />
    </div>

    <ol ref="list" class="pc-list">
      <template v-for="r in rows" :key="r.i">
        <li v-if="r.top > 0 && fracsAt(r.top).length" :class="['pc-frac', `sign${signOf(fracsAt(r.top))}`]"><span>{{ fracText(fracsAt(r.top)) }} · {{ r.top }} cm</span></li>
        <li :class="['pc-row', { open: editing === r.i, drag: dragging === r.i }]">
          <div class="pc-top">
            <!-- The layer on one line: tap to open or close. A layer with a sign of instability
                 carries the caution mark, with no outline around it -->
            <button type="button" class="pc-head" :aria-expanded="editing === r.i" @click="editing = editing === r.i ? null : r.i">
              <WarnMark v-if="rowSign(r)" :level="rowSign(r)" size="18" />
              <span v-if="rowSign(r)" class="pc-sr">{{ t(rowSign(r) === 2 ? 'pcSignHere' : 'pcWeakHere') }}:</span>
              <span class="pc-line"><b>{{ r.top }}–{{ r.bottom }} cm</b> · <b>{{ r.l.hardness || '–' }}</b><template
                v-if="summary(r.l)"> · {{ summary(r.l) }}</template><template v-if="expert && tempText(r)"> · {{ tempText(r) }}</template></span>
              <span v-if="fracsIn(r).length" class="pc-tag">{{ t('pcFractured') }}</span>
            </button>
            <button v-if="rows.length > 1" type="button" class="pc-grip" :aria-label="t('pcMove')" :title="t('pcMove')"
              @pointerdown.prevent="dragStart(r.i, $event)" @pointermove="dragMove" @pointerup="dragEnd" @pointercancel="dragEnd"
              @keydown.up.prevent="move(r.i, r.i - 1)" @keydown.down.prevent="move(r.i, r.i + 1)"><Icon name="grip" size="20" /></button>
          </div>

          <div v-if="editing === r.i" class="pc-edit">
            <!-- Depths: the bottom, as read on the probe or ruler, on a wheel (a flick turns many cm, a
                 tap on the centre types); the top is on the layer's line above. The thickness follows,
                 apart on the right -->
            <div class="pc-depths">
             <div class="pc-span">
              <div class="pc-dcol pc-wcol">
                <span class="pc-cap pc-cap-edit">{{ t('pcBottomCap') }}</span>
                <WheelPicker class="pc-wheel" :model-value="r.l.thickness ? r.bottom : null" :values="bottomValues(r)"
                  :min="r.top + 1" :max="limit ?? undefined" unit="cm" :item="44" :fling="420" :label="t('pcEndsAtLabel')"
                  @update:model-value="(v) => setBottom(r, v)" />
              </div>
             </div>
              <div class="pc-dcol pc-thk">
                <span class="pc-cap">{{ t('pcThick') }}</span>
                <span class="pc-thk-val" :aria-label="`${t('thickness')} ${r.l.thickness || '–'} cm`"><b>{{ r.l.thickness || '–' }}</b><small>cm</small></span>
              </div>
            </div>
            <button v-if="toLimit(r)" type="button" class="pc-tolimit" @click="r.l.thickness = limit - r.top">
              {{ t('pcToLimit') }} {{ limit }} cm</button>
            <!-- Hand hardness: the slider alone, over the eleven steps F (soft) to I (hard), its scale
                 right under it; the value is on the layer's line when closed -->
            <div class="pc-hard">
              <div class="pc-hard-row">
                <div class="pc-hard-track">
                  <input type="range" min="0" max="10" step="1" :class="['pc-range', { unset: !HARDNESS_STEPS.includes(r.l.hardness) }]"
                    :aria-label="t('hardness')" :value="Math.max(0, HARDNESS_STEPS.indexOf(r.l.hardness))" :aria-valuetext="r.l.hardness || '–'"
                    @input="r.l.hardness = HARDNESS_STEPS[$event.target.value]" @change="setHard(r.l, $event)" @click="setHard(r.l, $event)" />
                  <div class="pc-ticks" aria-hidden="true">
                    <span v-for="(h, k) in ['F', '4F', '1F', 'P', 'K', 'I']" :key="h"
                      :class="{ on: r.l.hardness && r.l.hardness.split('-').includes(h) }" :style="{ left: `calc(11px + (100% - 22px) * ${k / 5})` }">{{ h }}</span>
                  </div>
                </div>
                <button type="button" class="icon-btn pc-hard-clear" :style="{ visibility: r.l.hardness ? 'visible' : 'hidden' }"
                  :aria-label="t('hardClear')" @click="r.l.hardness = null"><Icon name="close" size="16" /></button>
              </div>
              <p v-if="hardnessHint(r.l, hardnessIndex)" class="hh-note">{{ t(hardnessHint(r.l, hardnessIndex)) }}</p>
            </div>

            <!-- Simple: the quick marks instead of grain type and wetness -->
            <div v-if="!expert" class="opts r-gap">
              <button v-for="m in MARKS" :key="m" type="button" :class="['opt', { on: r.l.marks.includes(m) }]"
                :disabled="!markFits(m, r.l.hardness)" @click="toggleMark(r.l, m)">{{ t(`m_${m}`) }}</button>
            </div>

            <template v-if="expert">
            <p class="r-label">{{ t('grain') }}</p>
            <div class="opts opts-5">
              <button v-for="g in GRAINS" :key="g" type="button" :class="['opt', { on: r.l.grain === g }]"
                :disabled="!grainFits(g, r.l.hardness)" @click="pick(r.l, 'grain', g)">{{ g }}</button>
            </div>
            <template v-if="r.l.grain">
              <p class="r-label">{{ t('grainSecondary') }}</p>
              <div class="opts opts-5">
                <button v-for="g in GRAINS.filter((x) => x !== r.l.grain)" :key="g" type="button" :class="['opt', { on: r.l.grain2 === g }]"
                  :disabled="!grainFits(g, r.l.hardness)" @click="pick(r.l, 'grain2', g)">{{ g }}</button>
              </div>
            </template>

            <div class="r-row r-row-3">
              <label class="r-field"><span>{{ t('grainSizeAvg') }}</span>
                <input class="r-input" type="number" inputmode="decimal" min="0" step="0.25" :value="r.l.grainSize ?? ''" @change="num(r.l, 'grainSize', $event)" /></label>
              <label class="r-field"><span>{{ t('grainSizeMax') }}</span>
                <input class="r-input" type="number" inputmode="decimal" min="0" step="0.25" :value="r.l.grainSizeMax ?? ''" @change="num(r.l, 'grainSizeMax', $event)" /></label>
              <label class="r-field"><span>{{ t('density') }}</span>
                <input class="r-input" type="number" inputmode="numeric" :value="r.l.density ?? ''" @change="num(r.l, 'density', $event)" /></label>
            </div>

            <p class="r-label">{{ t('wetness') }}</p>
            <div class="opts opts-5">
              <button v-for="w in WETNESS" :key="w" type="button" :class="['opt', { on: r.l.wetness === w }]" @click="pick(r.l, 'wetness', w)">{{ w }}</button>
            </div>

            <!-- Snow temperatures inside this layer, each at its own depth -->
            <p class="r-label">{{ t('pcTemps') }}</p>
            <div v-for="(x, k) in tempsIn(r)" :key="k" class="pc-temp-row">
              <label class="pc-temp-f"><input class="r-input" type="number" inputmode="numeric" :min="r.top" :max="r.bottom" :aria-label="t('pcTempDepth')"
                :value="x.depth ?? ''" @change="num(x, 'depth', $event)" /><span>cm</span></label>
              <label class="pc-temp-f"><input class="r-input" type="number" inputmode="decimal" step="0.1" max="0" :aria-label="t('tempC')"
                :value="x.t ?? ''" @change="num(x, 't', $event)" /><span>°C</span></label>
              <button type="button" class="icon-btn" :aria-label="t('remove')" @click="removeTemp(x)"><Icon name="trash" size="16" /></button>
            </div>
            <button type="button" class="r-add r-add-sm" @click="addTemp(r)"><Icon name="plus" size="16" />{{ t('pcAddTemp') }}</button>
            </template>

            <div v-if="fracsIn(r).length" class="pc-tests">
              <span class="pc-tests-at">{{ t('pcFracturedHere') }}: {{ fracText(fracsIn(r)) }}</span>
            </div>
            <p v-if="structural.get(r.i)" class="pc-struct"><WarnMark :level="structural.get(r.i).sign" size="14" />
              <span>{{ t('pcStruct') }} {{ structural.get(r.i).count }}/6: {{ flagText(structural.get(r.i)) }}</span></p>

            <!-- Only delete: the layer closes by tapping its line, or by opening another -->
            <div class="pc-actions">
              <button type="button" class="btn-sm danger" :aria-label="t('remove')" @click="remove(r.i)"><Icon name="trash" size="16" /></button>
            </div>
          </div>
        </li>
      </template>
      <li v-if="fracsAt(described).length && described > 0" :class="['pc-frac', `sign${signOf(fracsAt(described))}`]"><span>{{ fracText(fracsAt(described)) }} · {{ described }} cm</span></li>
      <!-- The column has reached the ground (the snow depth): no further layer -->
      <li v-if="limit && described >= limit" class="pc-ground fine">{{ t('pcGround') }} · {{ limit }} cm</li>
      <li v-else>
        <button type="button" class="pc-next" @click="addLayer">
          <b><Icon name="plus" size="16" />{{ t('pcNextFrom') }} {{ described }} cm</b>
          <span v-if="limit && described < limit" class="fine">{{ described }}–{{ limit }} cm {{ t('pcNotDescribed') }}</span>
        </button>
      </li>
    </ol>
  </div>
  <!-- The pit's level of signs of instability, from the tests, the layers and what was seen -->
  <div v-if="level" class="pc-level">
    <p class="pc-level-line">
      <WarnMark v-if="level !== 'none'" :level="level === 'few' ? 1 : 2" size="18" />
      <span>{{ t('lvlHead') }}: <b>{{ t(`lvl_${level}`) }}</b></span>
      <button type="button" class="pc-more" :aria-expanded="more" @click="more = !more">{{ more ? t('less') : t('more') }}</button>
    </p>
    <div v-if="more" class="pc-more-text fine">
      <p>{{ t('signsMore1') }}</p><p>{{ t('signsMore2') }}</p><p>{{ t('signsMore3') }}</p>
    </div>
  </div>
</template>

<style scoped>
.pc-status { margin: 0 0 8px; }
.pc-over { color: var(--danger); }
.pc { display: flex; gap: 10px; align-items: stretch; }
/* The strip keeps one height and stays in view while a layer is open below it */
/* Height: about 40 % of the screen (280–400 px): thin layers stay visible, the form stays in view */
.pc-strip { position: sticky; top: 8px; align-self: flex-start; width: 36px; height: clamp(280px, 40vh, 400px); flex-shrink: 0; border-radius: 6px;
  background: var(--bg); overflow: hidden; }
.pc-s { position: absolute; left: 0; right: 0; display: flex; justify-content: flex-end; border-top: 1px solid var(--bg); box-sizing: border-box; }
.pc-s i { display: block; height: 100%; opacity: .7; }
.pc-s.on { outline: 2px solid var(--accent); outline-offset: -2px; }
.pc-rest { background: repeating-linear-gradient(135deg, transparent 0 5px, rgba(255, 255, 255, .06) 5px 10px); }
/* Fractures by sign of instability (lib/signs.js): a sign is a solid red band, a weaker sign the
   yellow dashed line, no sign a grey dashed line. No text: the drawing marks, it does not declare. */
.pc-sf { position: absolute; left: 0; right: 0; border-top: 2px dashed var(--accent); }
.pc-sf.sign0 { border-top-color: var(--muted); opacity: .7; }
.pc-sf.sign2 { border-top: 4px solid var(--danger); margin-top: -1px; box-shadow: 0 0 0 1px var(--bg); }
.pc-list { list-style: none; margin: 0; padding: 0; flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 4px; }
.pc-row { border-radius: 10px; background: var(--bg); border: 1px solid transparent; }
/* Caution marks on the strip, on the left where weak (soft) layers leave the strip empty */
.pc-sw { position: absolute; left: 2px; transform: translateY(-50%); }
/* Read by screen readers only: what the caution mark means */
.pc-sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
.pc-struct { display: flex; align-items: flex-start; gap: 6px; margin: 8px 0 0; font-size: var(--fs-sm); color: var(--muted); }
.pc-struct .warn-mark { margin-top: 2px; }
.pc-level { margin-top: 10px; }
.pc-level-line { display: flex; align-items: center; gap: 8px; margin: 0; font-size: var(--fs-sm); }
.pc-level-line b { color: var(--text); }
.pc-more { margin-left: auto; min-height: 32px; padding: 0 12px; border-radius: 16px; border: 1px solid var(--line); background: transparent;
  color: var(--accent); font: inherit; font-size: var(--fs-xs); cursor: pointer; }
.pc-more-text p { margin: 6px 0 0; }
.pc-row.open { border-color: var(--line); }
.pc-top { display: flex; align-items: stretch; }
.pc-grip { width: 44px; flex-shrink: 0; border: 0; background: transparent; color: var(--muted); cursor: grab; touch-action: none;
  display: flex; align-items: center; justify-content: center; border-radius: 0 10px 10px 0; }
.pc-grip:active { cursor: grabbing; color: var(--text); }
.pc-row.drag { border-color: var(--accent); box-shadow: 0 4px 14px rgba(0, 0, 0, .35); }
.pc-head { flex: 1; min-width: 0; width: 100%; min-height: 48px; padding: 6px 10px; border: 0; background: transparent; color: var(--text); text-align: left;
  display: flex; align-items: center; gap: 8px; cursor: pointer; font: inherit; }
/* Closed: one line, cut with … when long */
.pc-line { flex: 1; min-width: 0; font-size: var(--fs-sm); color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pc-line b { color: var(--text); }
.pc-tag { font-size: var(--fs-2xs); font-weight: 700; color: var(--accent-text); background: var(--accent); border-radius: 6px; padding: 1px 6px; }
.pc-frac { display: flex; align-items: center; gap: 8px; min-height: 22px; font-size: var(--fs-xs); font-weight: 600; color: var(--accent); }
.pc-frac::before, .pc-frac::after { content: ''; border-top: 2px dashed var(--accent); }
.pc-frac::before { flex: 1; }
.pc-frac::after { width: 12px; }
.pc-frac.sign0 { color: var(--muted); }
.pc-frac.sign0::before, .pc-frac.sign0::after { border-top-color: var(--muted); }
.pc-frac.sign2 { color: var(--danger); }
.pc-frac.sign2::before, .pc-frac.sign2::after { border-top: 3px solid var(--danger); }
/* The open layer's editor: a line under its header, and room above the first fields */
.pc-edit { padding: 10px 8px; border-top: 1px solid var(--line); }
/* Open layer, depths: [bottom wheel] | thickness, each with its caption above it. The wheel takes
   the width (up to 320 px); the thickness is anchored on the right behind its divider. */
.pc-depths { display: flex; align-items: flex-end; gap: 0; padding: 4px 2px 2px 0; }
.pc-span { flex: 1; min-width: 0; display: flex; align-items: flex-end; padding-right: 12px; }
.pc-dcol { display: flex; flex-direction: column; align-items: center; gap: 6px; flex-shrink: 0; } /* fixed space caption → value */
.pc-cap { font-size: var(--fs-2xs); color: var(--muted); white-space: nowrap; }
.pc-cap-edit { color: var(--accent); font-weight: 600; }
.pc-wcol { flex: 1 1 auto; max-width: 320px; min-width: 0; align-items: stretch; }
.pc-wcol .pc-cap { text-align: center; }
.pc-wheel { height: 44px; margin-top: 0; }
.pc-thk-val small { font-size: var(--fs-2xs); color: var(--muted); }
/* The thickness apart on the far right, behind a divider: the result, not an input */
.pc-thk { padding-left: 12px; border-left: 1px solid var(--line); flex-shrink: 0; }
.pc-thk-val { height: 44px; display: flex; align-items: center; gap: 3px; }
.pc-thk-val b { font-size: var(--fs-md); color: var(--text); }
/* Phones under 420 px (iPhone SE / mini, most Androids at 360–393): a narrower column strip */
@media (max-width: 420px) {
  .pc { gap: 8px; }
  .pc-strip { width: 30px; }
  .pc-span { padding-right: 8px; }
  .pc-thk { padding-left: 8px; }
}
@media (min-width: 480px) {
  .pc-span { padding-right: 16px; }
  .pc-thk { padding-left: 16px; }
}
.pc-tolimit { display: block; margin: 8px 0 2px; min-height: 32px; padding: 0 12px; border-radius: 16px; border: 1px dashed var(--line);
  background: transparent; color: var(--accent); font: inherit; font-size: var(--fs-xs); cursor: pointer; }
.pc-temp-row { display: grid; grid-template-columns: 1fr 1fr auto; gap: 8px; align-items: center; margin-bottom: 6px; }
.pc-temp-f { display: flex; align-items: center; gap: 6px; }
.pc-temp-f .r-input { flex: 1; min-width: 0; }
.pc-temp-f span { color: var(--muted); font-size: var(--fs-sm); }
.pc-hard { margin-top: 4px; }
.pc-hard-row { display: flex; align-items: flex-start; gap: 4px; }
.pc-hard-track { flex: 1; min-width: 0; }
/* A grain type or mark the hardness rules out */
.pc-edit .opt:disabled { opacity: .3; cursor: default; }
.pc-hard-clear { margin-top: 2px; }
.pc-range { display: block; width: 100%; height: 32px; margin: 0; accent-color: var(--accent); cursor: pointer; }
.pc-range.unset { opacity: .45; }
/* The scale sits right under the track, each label under its step (11 px = half the thumb) */
.pc-ticks { position: relative; height: 16px; margin-top: -4px; font-size: var(--fs-xs); color: var(--muted); }
.pc-ticks span { position: absolute; top: 0; transform: translateX(-50%); line-height: 16px; }
.pc-ticks span.on { color: var(--accent); font-weight: 700; }
.pc-tests { margin-top: 10px; display: flex; flex-direction: column; gap: 4px; }
.pc-tests-at { font-size: var(--fs-sm); color: var(--accent); font-weight: 600; }
.pc-actions { display: flex; gap: 8px; margin-top: 12px; }
.pc-actions .danger { margin-left: auto; }
.pc-next { width: 100%; min-height: 52px; border-radius: 10px; border: 1px dashed var(--line); background: transparent; color: var(--text);
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px; cursor: pointer; font: inherit; }
.pc-next b { display: inline-flex; align-items: center; gap: 6px; font-size: var(--fs-sm); }
.pc-ground { text-align: center; padding: 8px 0; border-top: 3px solid var(--line); }
</style>
