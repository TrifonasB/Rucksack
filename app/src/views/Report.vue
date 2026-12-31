<!-- One report screen (O-21): location map, Conditions (default) or Pit & tests, quick or detailed,
     media, notes, details, send. Saved on the phone as you go.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRouter } from 'vue-router'
import ReportMeta from '../components/ReportMeta.vue'
import MediaBar from '../components/MediaBar.vue'
import ConditionsForm from '../components/ConditionsForm.vue'
import PitForm from '../components/PitForm.vue'
import FormSection from '../components/FormSection.vue'
import AssessmentForm from '../components/AssessmentForm.vue'
import Icon from '../components/Icon.vue'
import ReportCheck from '../components/ReportCheck.vue'
import { checkReport, draftAsRow } from '../lib/checks.js'
import { upgradeDraft } from '../lib/report.js'
import { deleteDraft, hasContent, loadDraft, newDraft, saveDraft } from '../lib/drafts.js'
import { submitDraft } from '../lib/submit.js'
import { pendingMedia, uploadMedia } from '../lib/media.js'
import { terrainAt } from '../lib/terrain.js'
import { applyForecast, forecastAt } from '../lib/forecast.js'
import { needsConsent, profile, session } from '../lib/supabase.js'
import { t } from '../lib/i18n.js'
import { reportModeFor, setReportMode } from '../lib/mode.js'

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
onMounted(load)
// Another report opened in this screen (e.g. "Add observations from this place")
watch(() => props.id, () => { message.value = null; confirmDelete.value = false; load() })

async function load() {
  const d = await loadDraft(props.id)
  if (!d) return router.replace('/')
  // Drafts saved by an earlier version lack the newer fields (and were all kept: they were in the list)
  draft.value = { ...newDraft(), kept: true, ...d, pit: { ...newDraft().pit, ...(d.pit || {}) } }
  if (!draft.value.report || draft.value.report === 'quick') draft.value.report = 'conditions'
  upgradeDraft(draft.value) // older drafts: today's choices and avalanche shape (local copy only)
  // The place name moved from the snow profile to the report (O-43)
  if (!draft.value.siteName && draft.value.pit.siteName) draft.value.siteName = draft.value.pit.siteName
  draft.value.pit.siteName = null
  if (draft.value.location && !sent.value) {
    if (!draft.value.auto.elevation_m && draft.value.auto.elevation_m !== 0) fillAuto()
    else if (!draft.value.auto.forecast) fillForecast() // drafts from before the forecast
  }
}

// After a snow profile: an Observations report from the same place and time (O-42), so the weather
// and what was seen around the pit are one tap away
async function observeHere() {
  const p = draft.value
  // in the mode remembered for Observations (newDraft), not the profile's (O-43)
  const nd = { ...newDraft(), report: 'conditions', observedAt: p.observedAt,
    location: p.location && { ...p.location }, auto: { ...p.auto }, override: { ...p.override }, blur: p.blur, siteName: p.siteName }
  if (p.auto.forecast) applyForecast(nd, p.auto.forecast)
  await saveDraft(nd)
  router.push(`/report/${nd.id}`)
}

watch(draft, (d) => { if (d && !leaving) saveDraft(d) }, { deep: true })

// Leaving a report that was never saved for later or sent (author, 2026-12-31: "just browsing the app
// shouldn't create drafts"): with nothing entered it is dropped; otherwise ask, in the page.
let leaving = false
const leaveTo = ref(null)
onBeforeRouteLeave(async (to) => {
  const d = draft.value
  if (leaving || !d || sent.value || d.kept) return true
  if (!hasContent(d)) { leaving = true; await deleteDraft(d); return true }
  leaveTo.value = to.fullPath
  return false
})
async function keepAndLeave() {
  draft.value.kept = true
  await saveDraft(draft.value)
  leaving = true
  router.push(leaveTo.value)
}
async function discardAndLeave() {
  leaving = true
  await deleteDraft(draft.value)
  router.push(leaveTo.value)
}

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
// A corrected time or elevation changes the forecast (the temperature is for the elevation)
let timeTimer = null
watch(() => draft.value && [draft.value.observedAt, draft.value.override.elevation_m].join('|'), (now, before) => {
  if (!before || !now || now === before) return
  clearTimeout(timeTimer)
  timeTimer = setTimeout(fillForecast, 800)
})

// Simple or expert: this report, and the mode new reports open in. Values entered in expert mode
// stay in the draft when switching back; they are hidden, not deleted.
function setMode(expert) {
  draft.value.detailed = expert
  setReportMode(draft.value.report, expert ? 'expert' : 'simple')
}
// Each report keeps its own remembered mode (O-43): switching tabs opens the other in its own
function setReport(kind) {
  if (draft.value.report === kind) return
  draft.value.report = kind
  draft.value.detailed = reportModeFor(kind) === 'expert'
}

async function send() {
  message.value = null
  draft.value.kept = true // tapped Send: it is the observer's now, sent or not (sign-in, consent, no signal)
  if (!session.value) { message.value = { kind: 'err', text: t('needSignIn') }; return }
  if (needsConsent.value) { router.push('/consent'); return }
  if (!draft.value.location) { message.value = { kind: 'err', text: t('needLocation') }; return }
  // A pit always has its snow depth, or 2 m+ (O-41)
  const p = draft.value.pit
  // Over 2 m the pit's depth is the layers' sum (O-43), so at least one layer is needed
  const layerSum = p.layers.reduce((s, l) => s + (l.thickness || 0), 0)
  if (draft.value.report === 'pit' && !p.deep && !(p.hs > 0)) { message.value = { kind: 'err', text: t('needHs') }; return }
  if (draft.value.report === 'pit' && p.deep && !layerSum) { message.value = { kind: 'err', text: t('needLayersDeep') }; return }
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
// "Save for later": now it is a draft
async function saveForLater() {
  draft.value.kept = true
  await saveDraft(draft.value)
  leave()
}

async function remove() {
  if (!confirmDelete.value) { confirmDelete.value = true; return }
  leaving = true
  await deleteDraft(draft.value)
  leave()
}
</script>

<template>
  <div v-if="draft" class="report">
    <!-- Time and place: one box above both reports, filled in automatically, correctable (O-43) -->
    <ReportMeta :draft="draft" :readonly="sent" :auto-state="autoState" @moved="onMoved" />

    <p v-if="sent" class="r-banner ok"><Icon name="check" size="16" />{{ t('sentOk') }}</p>

    <fieldset :disabled="sent" class="plain r-stack">
      <!-- Report type -->
      <div class="r-tabs" role="tablist">
        <button type="button" role="tab" :aria-selected="draft.report === 'conditions'"
          :class="{ on: draft.report === 'conditions' }" @click="setReport('conditions')">
          <Icon name="snow" size="18" />{{ t('conditions') }}</button>
        <button type="button" role="tab" :aria-selected="draft.report === 'pit'"
          :class="{ on: draft.report === 'pit' }" @click="setReport('pit')">
          <Icon name="pit" size="18" />{{ t('pitTests') }}</button>
      </div>

      <!-- Simple or expert mode: one small switch, unlike the report tabs above; remembered for the
           next report of this kind -->
      <div class="r-mode">
        <span class="r-mode-text">{{ draft.detailed ? t('modeExpertNote') : t('modeSimpleNote') }}</span>
        <label class="r-mode-switch">{{ t('modeExpert') }}
          <button type="button" :class="['switch', { on: draft.detailed }]" role="switch" :aria-checked="draft.detailed"
            :aria-label="t('reportModeLabel')" @click="setMode(!draft.detailed)"><span></span></button></label>
      </div>

      <MediaBar :draft="draft" :readonly="sent" />

      <!-- Quick report: the essentials -->
      <ConditionsForm v-if="draft.report === 'conditions'" :draft="draft" part="quick" />
      <PitForm v-else :draft="draft" part="quick" />

      <!-- Expert mode: the rest of the record -->
      <template v-if="draft.detailed">
        <ConditionsForm v-if="draft.report === 'conditions'" :draft="draft" part="more" />
        <PitForm v-else :draft="draft" part="more" />
      </template>

      <!-- At the very bottom: the expert opinion (snow profile only, Expert mode, verified observers
           only, O-34, O-43), then notes (both reports) -->
      <AssessmentForm v-if="draft.report === 'pit' && draft.detailed && profile?.verified_observer" :draft="draft" />

      <FormSection icon="note" :title="t('notes')" :summary="draft.notes ? draft.notes.slice(0, 30) : ''" :open="!!draft.notes">
        <textarea class="r-input r-text" v-model="draft.notes" :placeholder="t('notesHint')"></textarea>
      </FormSection>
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
        <button v-if="!sent" class="btn-sm" @click="saveForLater"><Icon name="drafts" size="16" />{{ t('finishLater') }}</button>
        <button :class="['btn-sm', 'danger', { armed: confirmDelete }]" @click="remove">
          <Icon name="trash" size="16" />{{ confirmDelete ? t('confirmDelete') : t('deleteDraft') }}</button>
      </div>
    </div>

    <!-- Leaving an unsaved report with something in it -->
    <div v-if="leaveTo" class="r-leave" role="dialog" aria-modal="true" :aria-label="t('leaveTitle')" @click.self="leaveTo = null">
      <div class="r-leave-card">
        <p class="r-leave-title">{{ t('leaveTitle') }}</p>
        <p class="fine">{{ t('leaveText') }}</p>
        <button class="btn-sm primary" @click="keepAndLeave"><Icon name="drafts" size="16" />{{ t('finishLater') }}</button>
        <button class="btn-sm danger" @click="discardAndLeave"><Icon name="trash" size="16" />{{ t('leaveDiscard') }}</button>
        <button class="btn-sm" @click="leaveTo = null">{{ t('leaveStay') }}</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.r-leave { position: fixed; inset: 0; z-index: 50; background: rgba(0, 0, 0, .55); display: flex; align-items: flex-end; justify-content: center; padding: 16px; }
.r-leave-card { width: 100%; max-width: 420px; background: var(--card, #16222d); border-radius: 14px; padding: 18px; display: flex; flex-direction: column; gap: 10px; }
.r-leave-card .btn-sm { min-height: 48px; justify-content: center; }
.r-leave-title { margin: 0; font-weight: 700; font-size: var(--fs-lg); }
.r-leave-card .fine { margin: 0 0 4px; }
</style>
