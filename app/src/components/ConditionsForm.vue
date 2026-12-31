<!-- Observations report (O-22, O-42): weather, snow, how the snow behaves and avalanches seen. Records
     what was seen, not judgements (O-16). Only what gets used: simple mode is four one-tap
     questions; expert mode follows the standard classes (EAWS, benchmark O-33 to O-37) without the
     ones of little use (ski penetration, precipitation intensity, cloud cover).
     part="quick": signs, weather, new snow, surface. part="more" (expert): foot penetration, avalanches.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref } from 'vue'
import { t } from '../lib/i18n.js'
import {
  AV_MOISTURE, AV_SIZES, AV_TYPES, AV_WHEN, DIRS, PEOPLE, SIGNS, SIGNS_SIMPLE, SURFACES, SURFACES_SIMPLE, TRIGGERS,
  newAvalanche, sawNoSigns, setNoAvalanches, setNoSigns, toggleSign,
} from '../lib/report.js'
import FormSection from './FormSection.vue'
import WeatherSection from './WeatherSection.vue'
import Icon from './Icon.vue'
import { elevationAt } from '../lib/mapbase.js'
import { terrainAt } from '../lib/terrain.js'

const props = defineProps({ draft: Object, part: { type: String, default: 'quick' } })
const d = props.draft

// Nothing ticked = not reported; "Saw none" = looked and saw none (O-33).
// Drafts from older versions are upgraded when the report opens (Report.vue).
const SNOW = [0, 5, 10, 20, 30, 50]
const signs = computed(() => (d.detailed ? SIGNS : SIGNS_SIMPLE))
const surfaces = computed(() => (d.detailed ? SURFACES : SURFACES_SIMPLE))

function toggle(list, value) {
  const i = list.indexOf(value)
  if (i >= 0) list.splice(i, 1); else list.push(value)
}
// New snow: the chips cover most days; the exact field opens from "50+" or for a value between chips
const SNOW_CHIPS = SNOW.slice(0, -1)
const snowExact = ref(d.newSnowCm != null && !SNOW_CHIPS.includes(d.newSnowCm))
function pickSnow(n) {
  if (n === 50) {
    snowExact.value = !snowExact.value
    d.newSnowCm = snowExact.value ? 50 : null
    return
  }
  snowExact.value = false
  d.newSnowCm = d.newSnowCm === n ? null : n
}
// The snowline seen (author, 2026-12-31: "a snowline input that accepts the elevation along with in my
// current position button"): typed, or the height of where the observer stands now (a fresh GPS fix,
// the height from the elevation tiles, which a saved range keeps offline; Open-Meteo's if none)
const lineBusy = ref(false)
const lineErr = ref(false)
function lineHere() {
  lineErr.value = false
  if (!navigator.geolocation) { lineErr.value = true; return }
  lineBusy.value = true
  navigator.geolocation.getCurrentPosition(async ({ coords }) => {
    let m = await elevationAt(coords.longitude, coords.latitude)
    if (m == null) m = await terrainAt(coords.latitude, coords.longitude).then((r) => r.elevation_m).catch(() => null)
    if (m == null && Number.isFinite(coords.altitude)) m = Math.round(coords.altitude)
    lineBusy.value = false
    if (m == null) { lineErr.value = true; return }
    d.snowlineM = Math.round(m / 10) * 10
  }, () => { lineBusy.value = false; lineErr.value = true }, { enableHighAccuracy: true, maximumAge: 60000, timeout: 20000 })
}
function lineInput(ev) {
  const v = ev.target.value === '' ? null : Number(ev.target.value)
  d.snowlineM = v == null || !Number.isFinite(v) ? null : Math.min(3000, Math.max(0, Math.round(v)))
}

function pick(obj, key, value) { obj[key] = obj[key] === value ? null : value }
function num(obj, key, ev) { obj[key] = ev.target.value === '' ? null : Number(ev.target.value) }
function addAvalanche() {
  d.noAvalanches = null
  d.avalanches.push(newAvalanche())
}
function togglePeople(a) { a.people = a.people ? null : { caught: null, buried: null, injured: null, killed: null } }

// One-line summaries for the section headers
const list = (arr) => arr.map((x) => t(x)).join(', ')
const sum = computed(() => ({
  signs: sawNoSigns(d) ? t('none') : list(d.signs),
  snow: d.newSnowCm == null ? '' : `${d.newSnowCm} cm`,
  line: d.snowlineM == null ? '' : `${d.snowlineM} m`,
  surface: list(d.surface),
  pen: d.penetration.foot_cm != null ? `${d.penetration.foot_cm} cm` : '',
  av: d.noAvalanches ? t('none') : d.avalanches.length ? String(d.avalanches.reduce((s, a) => s + (a.count || 1), 0)) : '',
}))
</script>

<template>
  <template v-if="part === 'quick'">
    <FormSection icon="alert" :title="t('signs')" :summary="sum.signs">
      <div class="opts">
        <button v-for="s in signs" :key="s" type="button" :class="['opt', { on: d.signs.includes(s) }]"
          @click="toggleSign(d, s)">{{ t(s) }}</button>
        <button type="button" :class="['opt', 'opt-none', { on: sawNoSigns(d) }]"
          @click="setNoSigns(d, !sawNoSigns(d))">{{ t('none') }}</button>
      </div>
    </FormSection>

    <WeatherSection :draft="d" />

    <FormSection icon="snow" :title="t('newSnow')" :summary="sum.snow">
      <div class="opts opts-6">
        <button v-for="n in SNOW" :key="n" type="button"
          :class="['opt', { on: n === 50 ? snowExact : d.newSnowCm === n && !snowExact }]"
          @click="pickSnow(n)">{{ n === 50 ? '50+' : n }}</button>
      </div>
      <input v-if="snowExact" class="r-input" type="number" inputmode="numeric" min="0" max="500" :placeholder="t('newSnow')"
        :value="d.newSnowCm ?? ''" @change="num(d, 'newSnowCm', $event)" />
    </FormSection>

    <FormSection icon="elevation" :title="t('snowlineObs')" :summary="sum.line">
      <p class="fine">{{ t('snowlineHelp') }}</p>
      <div class="r-row line-row">
        <label class="r-field"><span>{{ t('snowlineM') }}</span>
          <input class="r-input" type="number" inputmode="numeric" min="0" max="3000" step="10"
            :value="d.snowlineM ?? ''" @change="lineInput" /></label>
        <button type="button" class="btn-sm line-here" :disabled="lineBusy" @click="lineHere">
          <Icon name="target" size="16" />{{ lineBusy ? t('snowlineLocating') : t('snowlineHere') }}</button>
      </div>
      <p v-if="lineErr" class="fine err-text">{{ t('snowlineNoFix') }}</p>
    </FormSection>

    <FormSection icon="pit" :title="t('surface')" :summary="sum.surface">
      <div class="opts">
        <button v-for="s in surfaces" :key="s" type="button" :class="['opt', { on: d.surface.includes(s) }]"
          @click="toggle(d.surface, s)">{{ t(s) }}</button>
      </div>
    </FormSection>
  </template>

  <template v-else>
    <!-- Foot penetration only: ski penetration depends on the skis, so it compares badly -->
    <FormSection icon="boot" :title="t('penetrationFoot')" :summary="sum.pen" :open="false">
      <input class="r-input" type="number" inputmode="numeric" min="0" :aria-label="t('penetrationFoot')"
        :value="d.penetration.foot_cm ?? ''" @change="num(d.penetration, 'foot_cm', $event)" />
    </FormSection>

    <FormSection icon="avalanche" :title="t('avalanchesSeen')" :summary="sum.av" :open="false">
      <div class="opts">
        <button type="button" :class="['opt', 'opt-none', { on: d.noAvalanches }]"
          @click="setNoAvalanches(d, !d.noAvalanches)">{{ t('none') }}</button>
      </div>
      <div v-for="(a, i) in d.avalanches" :key="i" class="r-sub">
        <div class="r-sub-head">
          <span>#{{ i + 1 }}</span>
          <button type="button" class="icon-btn" :aria-label="t('remove')" @click="d.avalanches.splice(i, 1)"><Icon name="trash" size="16" /></button>
        </div>
        <div class="r-row">
          <label class="r-field"><span>{{ t('count') }}</span>
            <input class="r-input" type="number" inputmode="numeric" min="1" :value="a.count ?? ''" @change="num(a, 'count', $event)" /></label>
          <label class="r-field"><span>{{ t('elevAbout') }}</span>
            <input class="r-input" type="number" inputmode="numeric" :value="a.elevation ?? ''" @change="num(a, 'elevation', $event)" /></label>
        </div>
        <p class="r-label">{{ t('avWhen') }}</p>
        <div class="opts opts-3">
          <button v-for="s in AV_WHEN" :key="s" type="button" :class="['opt', { on: a.when === s }]"
            @click="pick(a, 'when', s)">{{ t(`when_${s}`) }}</button>
        </div>
        <p class="r-label">{{ t('size') }}</p>
        <div class="opts opts-6">
          <button v-for="s in AV_SIZES" :key="s" type="button" :class="['opt', { on: a.size === s }]"
            @click="pick(a, 'size', s)">{{ s === 'unknown' ? '?' : s }}</button>
        </div>
        <details class="r-details">
          <summary>{{ t('sizeHelp') }}</summary>
          <table class="size-table">
            <tbody>
              <tr v-for="s in [1, 2, 3, 4, 5]" :key="s"><th>{{ s }}</th><td>{{ t(`size${s}`) }}</td></tr>
            </tbody>
          </table>
          <p class="fine">EAWS · avalanche.report</p>
        </details>
        <p class="r-label">{{ t('avType') }}</p>
        <div class="opts opts-4">
          <button v-for="s in AV_TYPES" :key="s" type="button" :class="['opt', { on: a.type === s }]"
            @click="pick(a, 'type', s)">{{ t(s) }}</button>
        </div>
        <p class="r-label">{{ t('moisture') }}</p>
        <div class="opts opts-2">
          <button v-for="s in AV_MOISTURE" :key="s" type="button" :class="['opt', { on: a.moisture === s }]"
            @click="pick(a, 'moisture', s)">{{ t(`m2_${s}`) }}</button>
        </div>
        <p class="r-label">{{ t('trigger') }}</p>
        <div class="opts opts-4">
          <button v-for="s in TRIGGERS" :key="s" type="button" :class="['opt', { on: a.trigger === s }]"
            @click="pick(a, 'trigger', s)">{{ t(s) }}</button>
        </div>
        <p class="r-label">{{ t('aspectsPick') }}</p>
        <div class="opts opts-8">
          <button v-for="s in DIRS" :key="s" type="button" :class="['opt', { on: a.aspects.includes(s) }]"
            @click="toggle(a.aspects, s)">{{ s }}</button>
        </div>
        <!-- People involved: a note to the avalanche, not main data (O-35) -->
        <button type="button" :class="['r-more', 'r-gap', { open: a.people }]" @click="togglePeople(a)">
          {{ t('peopleInvolved') }}<Icon name="more" size="16" /></button>
        <template v-if="a.people">
          <p class="r-note"><Icon name="alert" size="16" />{{ t('call112') }}</p>
          <div class="r-row r-row-4">
            <label v-for="p in PEOPLE" :key="p" class="r-field"><span>{{ t(`pp_${p}`) }}</span>
              <input class="r-input" type="number" inputmode="numeric" min="0" :value="a.people[p] ?? ''"
                @change="num(a.people, p, $event)" /></label>
          </div>
        </template>
      </div>
      <button type="button" class="r-add" @click="addAvalanche"><Icon name="plus" size="16" />{{ t('addAvalancheShort') }}</button>
    </FormSection>
  </template>
</template>
