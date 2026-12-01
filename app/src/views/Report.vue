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
import { deleteDraft, loadDraft, newDraft, saveDraft } from '../lib/drafts.js'
import { submitDraft } from '../lib/submit.js'
import { terrainAt } from '../lib/terrain.js'
import { needsConsent, session } from '../lib/supabase.js'
import { t } from '../lib/i18n.js'

const props = defineProps({ id: String })
const router = useRouter()
const draft = ref(null)
const message = ref(null)
const busy = ref(false)
const confirmDelete = ref(false)
const autoState = ref('idle')
let autoTimer = null

const sent = computed(() => draft.value?.status === 'submitted')
const observedLocal = computed({
  get: () => {
    const d = new Date(draft.value.observedAt)
    return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
  },
  set: (v) => { draft.value.observedAt = new Date(v).toISOString() },
})

onMounted(async () => {
  const d = await loadDraft(props.id)
  if (!d) return router.replace('/')
  // Drafts saved by an earlier version lack the newer fields.
  draft.value = { ...newDraft(), ...d, pit: { ...newDraft().pit, ...(d.pit || {}) } }
  if (!draft.value.report || draft.value.report === 'quick') draft.value.report = 'conditions'
  if (draft.value.location && !Object.keys(draft.value.auto).length && !sent.value) fillAuto()
})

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
    draft.value.auto = await terrainAt(draft.value.location.lat, draft.value.location.lon)
    autoState.value = 'done'
  } catch {
    autoState.value = 'failed'
  }
}

function overrideValue(key, ev) {
  draft.value.override[key] = ev.target.value === '' ? null : Number(ev.target.value)
}

async function send() {
  message.value = null
  if (!session.value) { message.value = { kind: 'err', text: t('needSignIn') }; return }
  if (needsConsent.value) { router.push('/consent'); return }
  if (!draft.value.location) { message.value = { kind: 'err', text: t('needLocation') }; return }
  if (!navigator.onLine) { message.value = { kind: 'err', text: t('offline') }; return }
  busy.value = true
  try {
    if (!Object.keys(draft.value.auto).length) await fillAuto()
    await submitDraft(draft.value)
    message.value = { kind: 'ok', text: t('sentOk') }
  } catch (e) {
    message.value = { kind: 'err', text: e.message === 'needLocation' ? t('needLocation') : `${e.message || e}` }
  } finally {
    busy.value = false
  }
}

async function remove() {
  if (!confirmDelete.value) { confirmDelete.value = true; return }
  await deleteDraft(draft.value)
  router.replace('/')
}
</script>

<template>
  <template v-if="draft">
    <div v-if="sent" class="status ok">✅ {{ t('sentOk') }}</div>

    <LocationMap :draft="draft" :readonly="sent" @moved="onMoved" />
    <p class="hint" v-if="autoState === 'failed'">{{ t('autoFailed') }}</p>

    <fieldset :disabled="sent" class="plain">
      <div class="seg">
        <button type="button" :class="['toggle', { on: draft.report === 'conditions' }]" @click="draft.report = 'conditions'">
          🌤️ {{ t('conditions') }}</button>
        <button type="button" :class="['toggle', { on: draft.report === 'pit' }]" @click="draft.report = 'pit'">
          🕳️ {{ t('pitTests') }}</button>
      </div>
      <div class="seg seg-small">
        <button type="button" :class="['toggle', { on: !draft.detailed }]" @click="draft.detailed = false">{{ t('quick') }}</button>
        <button type="button" :class="['toggle', { on: draft.detailed }]" @click="draft.detailed = true">{{ t('detailed') }}</button>
      </div>

      <MediaBar :draft="draft" :readonly="sent" />

      <ConditionsForm v-if="draft.report === 'conditions'" :draft="draft" />
      <PitForm v-else :draft="draft" />

      <h2>{{ t('notes') }}</h2>
      <textarea v-model="draft.notes"></textarea>

      <h2>{{ t('when') }}</h2>
      <input type="datetime-local" v-model="observedLocal" />

      <details>
        <summary>{{ t('details') }}</summary>
        <div class="row">
          <label class="field"><span>{{ t('elevation') }}</span>
            <input type="number" inputmode="numeric" :placeholder="draft.auto.elevation_m ?? ''"
              :value="draft.override.elevation_m ?? ''" @change="overrideValue('elevation_m', $event)" /></label>
          <label class="field"><span>{{ t('slope') }}</span>
            <input type="number" inputmode="numeric" :placeholder="draft.auto.slope_deg ?? ''"
              :value="draft.override.slope_deg ?? ''" @change="overrideValue('slope_deg', $event)" /></label>
          <label class="field"><span>{{ t('aspect') }}</span>
            <input type="number" inputmode="numeric" :placeholder="draft.auto.aspect_deg ?? ''"
              :value="draft.override.aspect_deg ?? ''" @change="overrideValue('aspect_deg', $event)" /></label>
        </div>
        <p class="hint">{{ t('auto') }}: Copernicus GLO-90 (Open-Meteo)</p>
        <label class="check"><input type="checkbox" v-model="draft.blur" /> {{ t('blur') }}</label>
      </details>
    </fieldset>

    <div v-if="message" :class="['status', message.kind]">{{ message.text }}</div>
    <p v-if="!session && !sent" class="hint"><router-link to="/account">{{ t('signIn') }}</router-link></p>

    <button v-if="!sent" class="big primary" :disabled="busy" @click="send">
      {{ busy ? t('sending') : `📤 ${t('send')}` }}
    </button>
    <button v-if="!sent" class="btn wide" @click="router.push('/')">💾 {{ t('done') }}</button>
    <button class="btn danger wide" @click="remove">{{ confirmDelete ? t('confirmDelete') : t('deleteDraft') }}</button>
  </template>
</template>
