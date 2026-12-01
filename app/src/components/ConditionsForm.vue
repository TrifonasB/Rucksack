<!-- Conditions / weather report: quick and detailed (O-22). Records what was seen, not judgements (O-16).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { t } from '../lib/i18n.js'

const props = defineProps({ draft: Object })
const d = props.draft

const SIGNS = ['whumpf', 'cracks', 'recent_avalanches', 'none']
const SURFACES = ['powder', 'wind_affected', 'crust', 'wet', 'ice', 'sastrugi', 'other']
const SNOW = [0, 5, 10, 20, 30, 50]
const SKY = ['sky_clear', 'sky_few', 'sky_broken', 'sky_overcast', 'sky_fog']
const PRECIP = ['p_none', 'p_snow', 'p_graupel', 'p_mixed', 'p_rain']
const INTENSITY = ['i_light', 'i_moderate', 'i_heavy']
const WIND = ['w_calm', 'w_light', 'w_moderate', 'w_strong', 'w_extreme']
const DIRS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
const AV_TYPES = ['a_slab', 'a_loose', 'a_wet', 'a_glide', 'a_cornice']
const TRIGGERS = ['t_natural', 't_human', 't_explosive', 't_unknown']

function toggle(list, value) {
  const arr = d[list]
  const i = arr.indexOf(value)
  if (i >= 0) { arr.splice(i, 1); return }
  if (list === 'signs') {
    if (value === 'none') arr.splice(0, arr.length)
    else { const n = arr.indexOf('none'); if (n >= 0) arr.splice(n, 1) }
  }
  arr.push(value)
}
function pick(obj, key, value) { obj[key] = obj[key] === value ? null : value }
function num(obj, key, ev) { obj[key] = ev.target.value === '' ? null : Number(ev.target.value) }
function addAvalanche() {
  d.avalanches.push({ count: 1, size: null, type: null, trigger: null, aspect: null, elevation: null })
}
</script>

<template>
  <h2>{{ t('signs') }}</h2>
  <div class="grid">
    <button v-for="s in SIGNS" :key="s" type="button" :class="['toggle', { on: d.signs.includes(s) }]"
      @click="toggle('signs', s)">{{ t(s) }}</button>
  </div>

  <h2>{{ t('newSnow') }}</h2>
  <div class="grid3">
    <button v-for="n in SNOW" :key="n" type="button" :class="['toggle', { on: d.newSnowCm === n }]"
      @click="d.newSnowCm = d.newSnowCm === n ? null : n">{{ n === 50 ? '50+' : n }}</button>
  </div>
  <input type="number" inputmode="numeric" min="0" max="500" placeholder="…" style="margin-top:10px"
    :value="d.newSnowCm ?? ''" @change="num(d, 'newSnowCm', $event)" />

  <h2>{{ t('surface') }}</h2>
  <div class="grid">
    <button v-for="s in SURFACES" :key="s" type="button" :class="['toggle', { on: d.surface.includes(s) }]"
      @click="toggle('surface', s)">{{ t(s) }}</button>
  </div>

  <h2>{{ t('windTransport') }}</h2>
  <div class="grid3">
    <button type="button" :class="['toggle', { on: d.windTransport === true }]"
      @click="d.windTransport = d.windTransport === true ? null : true">{{ t('yes') }}</button>
    <button type="button" :class="['toggle', { on: d.windTransport === false }]"
      @click="d.windTransport = d.windTransport === false ? null : false">{{ t('no') }}</button>
  </div>

  <template v-if="d.detailed">
    <h2>{{ t('weather') }}</h2>
    <p class="hint">{{ t('sky') }}</p>
    <div class="grid">
      <button v-for="s in SKY" :key="s" type="button" :class="['toggle', { on: d.weather.sky === s }]"
        @click="pick(d.weather, 'sky', s)">{{ t(s) }}</button>
    </div>
    <p class="hint">{{ t('precip') }}</p>
    <div class="grid">
      <button v-for="s in PRECIP" :key="s" type="button" :class="['toggle', { on: d.weather.precip === s }]"
        @click="pick(d.weather, 'precip', s)">{{ t(s) }}</button>
    </div>
    <div v-if="d.weather.precip && d.weather.precip !== 'p_none'" class="grid3" style="margin-top:10px">
      <button v-for="s in INTENSITY" :key="s" type="button" :class="['toggle', { on: d.weather.precipIntensity === s }]"
        @click="pick(d.weather, 'precipIntensity', s)">{{ t(s) }}</button>
    </div>
    <p class="hint">{{ t('windSpeed') }}</p>
    <div class="grid">
      <button v-for="s in WIND" :key="s" type="button" :class="['toggle', { on: d.weather.wind === s }]"
        @click="pick(d.weather, 'wind', s)">{{ t(s) }}</button>
    </div>
    <p class="hint">{{ t('windDir') }}</p>
    <div class="grid4">
      <button v-for="s in DIRS" :key="s" type="button" :class="['toggle', { on: d.weather.windDir === s }]"
        @click="pick(d.weather, 'windDir', s)">{{ s }}</button>
    </div>
    <label class="field"><span>{{ t('airTemp') }}</span>
      <input type="number" inputmode="decimal" step="0.5" :value="d.weather.airTemp ?? ''" @change="num(d.weather, 'airTemp', $event)" /></label>

    <h2>{{ t('penetration') }}</h2>
    <div class="row">
      <label class="field"><span>{{ t('foot') }}</span>
        <input type="number" inputmode="numeric" :value="d.penetration.foot_cm ?? ''" @change="num(d.penetration, 'foot_cm', $event)" /></label>
      <label class="field"><span>{{ t('ski') }}</span>
        <input type="number" inputmode="numeric" :value="d.penetration.ski_cm ?? ''" @change="num(d.penetration, 'ski_cm', $event)" /></label>
    </div>

    <h2>{{ t('avalanchesSeen') }}</h2>
    <div v-for="(a, i) in d.avalanches" :key="i" class="card">
      <div class="row">
        <label class="field"><span>{{ t('count') }}</span>
          <input type="number" inputmode="numeric" min="1" :value="a.count ?? ''" @change="num(a, 'count', $event)" /></label>
        <label class="field"><span>{{ t('elevAbout') }}</span>
          <input type="number" inputmode="numeric" :value="a.elevation ?? ''" @change="num(a, 'elevation', $event)" /></label>
      </div>
      <p class="hint">{{ t('size') }}</p>
      <div class="grid5">
        <button v-for="s in [1, 2, 3, 4, 5]" :key="s" type="button" :class="['toggle', { on: a.size === s }]"
          @click="pick(a, 'size', s)">{{ s }}</button>
      </div>
      <p class="hint">{{ t('avType') }}</p>
      <div class="grid">
        <button v-for="s in AV_TYPES" :key="s" type="button" :class="['toggle', { on: a.type === s }]"
          @click="pick(a, 'type', s)">{{ t(s) }}</button>
      </div>
      <p class="hint">{{ t('trigger') }}</p>
      <div class="grid">
        <button v-for="s in TRIGGERS" :key="s" type="button" :class="['toggle', { on: a.trigger === s }]"
          @click="pick(a, 'trigger', s)">{{ t(s) }}</button>
      </div>
      <p class="hint">{{ t('aspectPick') }}</p>
      <div class="grid4">
        <button v-for="s in DIRS" :key="s" type="button" :class="['toggle', { on: a.aspect === s }]"
          @click="pick(a, 'aspect', s)">{{ s }}</button>
      </div>
      <button type="button" class="btn danger wide" @click="d.avalanches.splice(i, 1)">{{ t('remove') }}</button>
    </div>
    <button type="button" class="btn wide" @click="addAvalanche">{{ t('addAvalanche') }}</button>
  </template>
</template>
