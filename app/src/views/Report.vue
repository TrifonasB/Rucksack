<!-- One report screen (O-21): location map, Conditions (default) or Pit & tests, quick or detailed,
     media, notes, details, send. Saved on the phone as you go.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import LocationMap from '../components/LocationMap.vue'
import MediaBar from '../components/MediaBar.vue'
import ConditionsForm from '../components/ConditionsForm.vue'
import PitForm from '../components/PitForm.vue'
import FormSection from '../components/FormSection.vue'
import AssessmentForm from '../components/AssessmentForm.vue'
import Icon from '../components/Icon.vue'
import ReportCheck from '../components/ReportCheck.vue'
import { checkReport, draftAsRow } from '../lib/checks.js'
import { upgradeDraft } from '../lib/report.js'
import { deleteDraft, loadDraft, newDraft, saveDraft } from '../lib/drafts.js'
import { submitDraft } from '../lib/submit.js'
import { pendingMedia, uploadMedia } from '../lib/media.js'
import { terrainAt } from '../lib/terrain.js'
import { applyForecast, forecastAt } from '../lib/forecast.js'
import { needsConsent, profile, session } from '../lib/supabase.js'
import { lang, t } from '../lib/i18n.js'
import { setReportMode } from '../lib/mode.js'

const props = defineProps({ id: String })
const router = useRouter()
const draft = ref(null)
const message = ref(null)
const busy = ref(false)
const confirmDelete = ref(false)
const autoState = ref('idle')
let autoTimer = null

const sent = computed(() => draft.value?.status === 'submitted')
// Checked as the observer types, on the phone (O-39)
const check = computed(() => checkReport(draftAsRow(draft.value)))
const observedLocal = computed({
  get: () => {
    const d = new Date(draft.value.observedAt)
    return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
  },
  set: (v) => { draft.value.observedAt = new Date(v).toISOString() },
})

const whenText = computed(() => new Date(draft.value.observedAt).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
  { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }))
const posText = computed(() => {
  const a = draft.value.auto, o = draft.value.override
  const el = o.elevation_m ?? a.elevation_m, sl = o.slope_deg ?? a.slope_deg
  return [el != null && `${el} m`, sl != null && `${sl}°`].filter(Boolean).join(' · ')
})

onMounted(load)
// Another report opened in this screen (e.g. "Add observations from this place")
watch(() => props.id, () => { message.value = null; confirmDelete.value = false; load() })

async function load() {
  const d = await loadDraft(props.id)
  if (!d) return router.replace('/')
  // Drafts saved by an earlier version lack the newer fields.
  draft.value = { ...newDraft(), ...d, pit: { ...newDraft().pit, ...(d.pit || {}) } }
  if (!draft.value.report || draft.value.report === 'quick') draft.value.report = 'conditions'
  upgradeDraft(draft.value) // older drafts: today's choices and avalanche shape (local copy only)
  if (draft.value.location && !sent.value) {
    if (!draft.value.auto.elevation_m && draft.value.auto.elevation_m !== 0) fillAuto()
    else if (!draft.value.auto.forecast) fillForecast() // drafts from before the forecast
  }
}

// After a snow profile: an Observations report from the same place and time (O-42), so the weather
// and what was seen around the pit are one tap away
async function observeHere() {
  const p = draft.value
  const nd = { ...newDraft(), report: 'conditions', detailed: p.detailed, observedAt: p.observedAt,
    location: p.location && { ...p.location }, auto: { ...p.auto }, override: { ...p.override }, blur: p.blur }
  if (p.auto.forecast) applyForecast(nd, p.auto.forecast)
  await saveDraft(nd)
  router.push(`/report/${nd.id}`)
}

watch(draft, (d) => { if (d) saveDraft(d) }, { deep: true })

// Elevation, slope and aspect follow the position (O-15), a moment after it stops moving.
function onMoved() {
  clearTimeout(autoTimer)
  autoTimer = setTimeout(fillAuto, 800)
}
async function fillAuto() {
  if (!draft.value.location) return
  autoState.value = 'loading'
  try {
    draft.value.auto = { ...await terrainAt(draft.value.location.lat, draft.value.location.lon), forecast: draft.value.auto.forecast }
    autoState.value = 'done'
  } catch {
    autoState.value = 'failed'
  }
  await fillForecast()
}

// The weather from the forecast for this place and time (O-42), after the elevation is known; a
// failure only leaves the fields empty
async function fillForecast() {
  const d = draft.value
  if (!d.location || sent.value) return
  try {
    const f = await forecastAt(d.location.lat, d.location.lon, d.override.elevation_m ?? d.auto.elevation_m, d.observedAt)
    d.auto.forecast = f
    applyForecast(d, f)
  } catch { /* offline or the service is down: nothing filled */ }
}
let timeTimer = null
watch(() => draft.value?.observedAt, (now, before) => {
  if (!before || !now || now === before) return
  clearTimeout(timeTimer)
  timeTimer = setTimeout(fillForecast, 800)
})

// Simple or expert: this report, and the mode new reports open in. Values entered in expert mode
// stay in the draft when switching back; they are hidden, not deleted.
function setMode(expert) {
  draft.value.detailed = expert
  setReportMode(expert ? 'expert' : 'simple')
}

function overrideValue(key, ev) {
  draft.value.override[key] = ev.target.value === '' ? null : Number(ev.target.value)
}

async function send() {
  message.value = null
  if (!session.value) { message.value = { kind: 'err', text: t('needSignIn') }; return }
  if (needsConsent.value) { router.push('/consent'); return }
  if (!draft.value.location) { message.value = { kind: 'err', text: t('needLocation') }; return }
  // A pit always has its snow depth, or 2 m+ with the depth dug (O-41)
  const p = draft.value.pit
  if (draft.value.report === 'pit' && !(p.deep ? p.pitDepth > 0 : p.hs > 0)) { message.value = { kind: 'err', text: t('needHs') }; return }
  if (!navigator.onLine) { message.value = { kind: 'err', text: t('offline') }; return }
  busy.value = true
  try {
    if (!Object.keys(draft.value.auto).length) await fillAuto()
    await submitDraft(draft.value)
    message.value = { kind: 'ok', text: t('sentOk') }
  } catch (e) {
    message.value = { kind: 'err', text: e.message === 'needLocation' ? t('needLocation') : `${e.message || e}` }
    busy.value = false
    return
  }
  busy.value = false
  if (left.value) await upload()
}

// Media go up after the report itself, so a weak signal never loses the report (O-12).
const left = computed(() => (sent.value && draft.value.serverId ? pendingMedia(draft.value).length : 0))
const uploading = ref(false)
const progress = ref(0)
async function upload() {
  if (!navigator.onLine) { message.value = { kind: 'err', text: t('mediaUploadFailed') }; return }
  uploading.value = true
  progress.value = 0
  try {
    await uploadMedia(draft.value, (f) => { progress.value = f })
    message.value = { kind: 'ok', text: `${t('sentOk')} ${t('mediaUploaded')}` }
  } catch (e) {
    message.value = { kind: 'err', text: `${t('mediaUploadFailed')} (${e.message || e})` }
  } finally {
    uploading.value = false
  }
}

// Leave the report to where it was opened from: the drafts list, or the map
function leave() {
  router.replace(window.history.state?.back === '/drafts' ? '/drafts' : '/')
}

async function remove() {
  if (!confirmDelete.value) { confirmDelete.value = true; return }
  await deleteDraft(draft.value)
  leave()
}
</script>

<template>
  <div v-if="draft" class="report">
    <p v-if="sent" class="r-banner ok"><Icon name="check" size="16" />{{ t('sentOk') }}</p>

    <LocationMap :draft="draft" :readonly="sent" @moved="onMoved" />
    <p class="fine" v-if="autoState === 'failed'">{{ t('autoFailed') }}</p>

    <fieldset :disabled="sent" class="plain r-stack">
      <!-- Report type -->
      <div class="r-tabs" role="tablist">
        <button type="button" role="tab" :aria-selected="draft.report === 'conditions'"
          :class="{ on: draft.report === 'conditions' }" @click="draft.report = 'conditions'">
          <Icon name="snow" size="18" />{{ t('conditions') }}</button>
        <button type="button" role="tab" :aria-selected="draft.report === 'pit'"
          :class="{ on: draft.report === 'pit' }" @click="draft.report = 'pit'">
          <Icon name="pit" size="18" />{{ t('pitTests') }}</button>
      </div>

      <!-- Simple or expert mode; the choice is remembered for the next report -->
      <div class="seg-mini r-mode" role="radiogroup" :aria-label="t('reportModeLabel')">
        <button type="button" role="radio" :aria-checked="!draft.detailed" :class="{ on: !draft.detailed }" @click="setMode(false)">{{ t('modeSimple') }}</button>
        <button type="button" role="radio" :aria-checked="draft.detailed" :class="{ on: draft.detailed }" @click="setMode(true)">{{ t('modeExpert') }}</button>
      </div>

      <MediaBar :draft="draft" :readonly="sent" />

      <!-- Quick report: the essentials -->
      <ConditionsForm v-if="draft.report === 'conditions'" :draft="draft" part="quick" />
      <PitForm v-else :draft="draft" part="quick" />

      <!-- Expert opinion: verified observers only (O-34) -->
      <AssessmentForm v-if="profile?.verified_observer" :draft="draft" />

      <FormSection icon="note" :title="t('notes')" :summary="draft.notes ? draft.notes.slice(0, 30) : ''" :open="!!draft.notes">
        <textarea class="r-input r-text" v-model="draft.notes" :placeholder="t('notesHint')"></textarea>
      </FormSection>

      <!-- Expert mode: the rest of the record -->
      <template v-if="draft.detailed">
        <ConditionsForm v-if="draft.report === 'conditions'" :draft="draft" part="more" />
        <PitForm v-else :draft="draft" part="more" />

        <!-- Time and place corrections, in one section -->
        <FormSection icon="clock" :title="t('timePlace')" :summary="[whenText, posText].filter(Boolean).join(' · ')" :open="false">
          <label class="r-field"><span>{{ t('when') }}</span>
            <input class="r-input" type="datetime-local" v-model="observedLocal" /></label>
          <div class="r-row r-row-3">
            <label class="r-field"><span>{{ t('elevation') }}</span>
              <input class="r-input" type="number" inputmode="numeric" :placeholder="draft.auto.elevation_m ?? ''"
                :value="draft.override.elevation_m ?? ''" @change="overrideValue('elevation_m', $event)" /></label>
            <label class="r-field"><span>{{ t('slope') }}</span>
              <input class="r-input" type="number" inputmode="numeric" :placeholder="draft.auto.slope_deg ?? ''"
                :value="draft.override.slope_deg ?? ''" @change="overrideValue('slope_deg', $event)" /></label>
            <label class="r-field"><span>{{ t('aspect') }}</span>
              <input class="r-input" type="number" inputmode="numeric" :placeholder="draft.auto.aspect_deg ?? ''"
                :value="draft.override.aspect_deg ?? ''" @change="overrideValue('aspect_deg', $event)" /></label>
          </div>
          <p class="fine">{{ t('autoFrom') }} Copernicus GLO-90 (Open-Meteo)</p>
          <label class="consent-row acct-row r-check"><input type="checkbox" class="tick" v-model="draft.blur" />
            <span class="acct-row-text">{{ t('blur') }}</span></label>
        </FormSection>
      </template>
    </fieldset>

    <ReportCheck v-if="!sent" :check="check" />

    <p v-if="message" :class="['r-banner', message.kind]">{{ message.text }}</p>
    <div v-if="uploading" class="r-progress">
      <span class="fine">{{ t('uploadingMedia') }} {{ Math.round(progress * 100) }}%</span>
      <div class="bar"><div :style="{ width: `${progress * 100}%` }"></div></div>
    </div>
    <button v-else-if="left" class="btn-sm primary r-send" @click="upload">
      <Icon name="send" size="16" />{{ t('retryUpload') }} · {{ left }} {{ t('filesLeft') }}</button>
    <p v-if="!session && !sent" class="fine"><router-link to="/account">{{ t('signIn') }}</router-link></p>

    <div class="r-actions">
      <button v-if="!sent" class="btn-sm primary r-send" :disabled="busy" @click="send">
        <Icon name="send" size="16" />{{ busy ? t('sending') : t('send') }}</button>
      <button v-if="sent && draft.report === 'pit'" class="btn-sm primary r-send" @click="observeHere">
        <Icon name="plus" size="16" />{{ t('observeHere') }}</button>
      <div class="r-actions-row">
        <button v-if="!sent" class="btn-sm" @click="leave"><Icon name="drafts" size="16" />{{ t('finishLater') }}</button>
        <button :class="['btn-sm', 'danger', { armed: confirmDelete }]" @click="remove">
          <Icon name="trash" size="16" />{{ confirmDelete ? t('confirmDelete') : t('deleteDraft') }}</button>
      </div>
    </div>
  </div>
</template>
