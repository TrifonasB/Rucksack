<!-- Weather in an Observations report (O-42). Simple mode: five "weather now" chips (snowing, raining,
     strong wind, blowing snow, fog). Expert mode: the same facts in the standard classes, the wind
     direction (where snow is being loaded), air temperature and the rain/snow line, the value
     models get wrong most often. Precipitation intensity and cloud cover are no longer asked;
     values from older reports are kept.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { t } from '../lib/i18n.js'
import {
  DIRS, PRECIP, WIND, isFog, isRaining, isSnowing, isStrongWind, toggleBlowing, toggleFog, togglePrecip, toggleStrongWind,
} from '../lib/report.js'
import FormSection from './FormSection.vue'

const props = defineProps({ draft: Object })
const d = props.draft
const w = d.weather

function pick(obj, key, value) { obj[key] = obj[key] === value ? null : value }
function num(obj, key, ev) { obj[key] = ev.target.value === '' ? null : Number(ev.target.value) }

const summary = computed(() => [
  w.precip && t(w.precip), w.wind && t(w.wind), w.windDir, d.windTransport && t('blowingSnow'), isFog(w) && t('wn_fog'),
  w.airTemp != null && `${w.airTemp} °C`, w.snowLine != null && `${t('snowLineShort')} ${w.snowLine} m`,
].filter(Boolean).join(' · '))
</script>

<template>
  <FormSection icon="cloud" :title="t('weatherNow')" :summary="summary">
    <!-- Simple: what anyone can tell at a glance -->
    <div v-if="!d.detailed" class="opts">
      <button type="button" :class="['opt', { on: isSnowing(w) }]" @click="togglePrecip(w, 'snow')">{{ t('wn_snow') }}</button>
      <button type="button" :class="['opt', { on: isRaining(w) }]" @click="togglePrecip(w, 'rain')">{{ t('wn_rain') }}</button>
      <button type="button" :class="['opt', { on: isStrongWind(w) }]" @click="toggleStrongWind(w)">{{ t('wn_wind') }}</button>
      <button type="button" :class="['opt', { on: d.windTransport === true }]" @click="toggleBlowing(d)">{{ t('blowingSnow') }}</button>
      <button type="button" :class="['opt', { on: isFog(w) }]" @click="toggleFog(w)">{{ t('wn_fog') }}</button>
    </div>

    <template v-else>
      <p class="r-label">{{ t('precip') }}</p>
      <div class="opts opts-4">
        <button v-for="s in PRECIP" :key="s" type="button" :class="['opt', { on: w.precip === s }]" @click="pick(w, 'precip', s)">{{ t(s) }}</button>
      </div>
      <p class="r-label">{{ t('windSpeed') }}</p>
      <div class="opts">
        <button v-for="s in WIND" :key="s" type="button" :class="['opt', { on: w.wind === s }]" @click="pick(w, 'wind', s)">{{ t(s) }}</button>
      </div>
      <template v-if="w.wind && w.wind !== 'w_calm'">
        <p class="r-label">{{ t('windDir') }}</p>
        <div class="opts opts-8">
          <button v-for="s in DIRS" :key="s" type="button" :class="['opt', { on: w.windDir === s }]" @click="pick(w, 'windDir', s)">{{ s }}</button>
        </div>
      </template>
      <div class="opts opts-2 r-gap">
        <button type="button" :class="['opt', { on: d.windTransport === true }]" @click="toggleBlowing(d)">{{ t('blowingSnow') }}</button>
        <button type="button" :class="['opt', { on: isFog(w) }]" @click="toggleFog(w)">{{ t('wn_fog') }}</button>
      </div>
      <div class="r-row">
        <label class="r-field"><span>{{ t('airTemp') }}</span>
          <input class="r-input" type="number" inputmode="decimal" step="0.5" :value="w.airTemp ?? ''" @change="num(w, 'airTemp', $event)" /></label>
        <label class="r-field"><span>{{ t('snowLine') }}</span>
          <input class="r-input" type="number" inputmode="numeric" step="50" min="0" max="3000" :value="w.snowLine ?? ''" @change="num(w, 'snowLine', $event)" /></label>
      </div>
    </template>
  </FormSection>
</template>
