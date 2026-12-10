<!-- Weather at the site (O-22): sky, precipitation, wind, air temperature. Used by both report types,
     so a pit carries the weather header a snow-profile sheet has (avalanche.report, SnowPilot).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { t } from '../lib/i18n.js'
import { DIRS, INTENSITY, PRECIP, SKY, WIND } from '../lib/report.js'
import FormSection from './FormSection.vue'

const props = defineProps({ draft: Object })
const w = props.draft.weather

function pick(obj, key, value) { obj[key] = obj[key] === value ? null : value }
function num(obj, key, ev) { obj[key] = ev.target.value === '' ? null : Number(ev.target.value) }

const summary = computed(() => [w.sky, w.precip, w.wind].filter(Boolean).map((x) => t(x)).join(' · ')
  + (w.airTemp != null ? ` · ${w.airTemp} °C` : ''))
</script>

<template>
  <FormSection icon="cloud" :title="t('weather')" :summary="summary" :open="false">
    <p class="r-label">{{ t('sky') }}</p>
    <div class="opts">
      <button v-for="s in SKY" :key="s" type="button" :class="['opt', { on: w.sky === s }]"
        @click="pick(w, 'sky', s)">{{ t(s) }}</button>
    </div>
    <p class="r-label">{{ t('precip') }}</p>
    <div class="opts">
      <button v-for="s in PRECIP" :key="s" type="button" :class="['opt', { on: w.precip === s }]"
        @click="pick(w, 'precip', s)">{{ t(s) }}</button>
    </div>
    <div v-if="w.precip" class="opts opts-3 r-gap">
      <button v-for="s in INTENSITY" :key="s" type="button" :class="['opt', { on: w.precipIntensity === s }]"
        @click="pick(w, 'precipIntensity', s)">{{ t(s) }}</button>
    </div>
    <p class="r-label">{{ t('windSpeed') }}</p>
    <div class="opts">
      <button v-for="s in WIND" :key="s" type="button" :class="['opt', { on: w.wind === s }]"
        @click="pick(w, 'wind', s)">{{ t(s) }}</button>
    </div>
    <p class="r-label">{{ t('windDir') }}</p>
    <div class="opts opts-8">
      <button v-for="s in DIRS" :key="s" type="button" :class="['opt', { on: w.windDir === s }]"
        @click="pick(w, 'windDir', s)">{{ s }}</button>
    </div>
    <label class="r-field"><span>{{ t('airTemp') }}</span>
      <input class="r-input" type="number" inputmode="decimal" step="0.5" :value="w.airTemp ?? ''"
        @change="num(w, 'airTemp', $event)" /></label>
  </FormSection>
</template>
