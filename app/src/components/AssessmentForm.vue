<!-- Expert opinion (O-34): shown only to verified observers (IFMGA guides, instructors, rescue teams,
     snow scientists). Observers record what they saw; experts may add their judgement, in EAWS terms.
     The database refuses an opinion from anyone else.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { t } from '../lib/i18n.js'
import { DANGER, PROBLEMS, STABILITY } from '../lib/report.js'
import FormSection from './FormSection.vue'

const props = defineProps({ draft: Object })
const a = props.draft.assessment

function pick(key, value) { a[key] = a[key] === value ? null : value }
function toggleProblem(p) {
  if (!a.problems) a.problems = []
  const i = a.problems.indexOf(p)
  if (i >= 0) a.problems.splice(i, 1); else a.problems.push(p)
}
const summary = computed(() => [
  a.danger && `${t('dangerLevel')} ${a.danger}`,
  a.stability && t(`stab_${a.stability}`),
  a.problems?.length && a.problems.map((p) => t(`prob_${p}`)).join(', '),
].filter(Boolean).join(' · '))
</script>

<template>
  <FormSection icon="review" :title="t('expertOpinion')" :summary="summary" :open="false">
    <p class="fine">{{ t('expertOpinionHint') }}</p>
    <p class="r-label">{{ t('dangerLevel') }} (EAWS)</p>
    <div class="opts opts-5">
      <button v-for="n in DANGER" :key="n" type="button" :class="['opt', { on: a.danger === n }]"
        @click="pick('danger', n)">{{ n }}</button>
    </div>
    <p class="r-label">{{ t('avProblems') }}</p>
    <div class="opts">
      <button v-for="p in PROBLEMS" :key="p" type="button" :class="['opt', { on: a.problems?.includes(p) }]"
        @click="toggleProblem(p)">{{ t(`prob_${p}`) }}</button>
    </div>
    <p class="r-label">{{ t('stability') }}</p>
    <div class="opts opts-4">
      <button v-for="s in STABILITY" :key="s" type="button" :class="['opt', { on: a.stability === s }]"
        @click="pick('stability', s)">{{ t(`stab_${s}`) }}</button>
    </div>
  </FormSection>
</template>
