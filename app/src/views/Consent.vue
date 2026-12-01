<!-- Consent after the first sign-in, and again when the terms change (O-09).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { giveConsent, needsConsent, profile, session, signOut } from '../lib/supabase.js'
import { t } from '../lib/i18n.js'

const router = useRouter()
const nick = ref('')
const ok = ref({ privacy: false, licence: false, bulletin: false })
const busy = ref(false)
const error = ref(null)
const base = import.meta.env.BASE_URL

watch(profile, (p) => { if (p?.nickname && !nick.value) nick.value = p.nickname }, { immediate: true })
watch(needsConsent, (n) => { if (session.value && !n) router.replace('/') })

const ready = computed(() => ok.value.privacy && ok.value.licence && ok.value.bulletin
  && nick.value.trim().length >= 2)

async function accept() {
  busy.value = true
  error.value = null
  try {
    await giveConsent(nick.value.trim())
    router.replace('/')
  } catch (e) {
    error.value = e.code === '23505' ? t('nickTaken') : e.message
  } finally {
    busy.value = false
  }
}

async function decline() {
  await signOut()
  router.replace('/')
}
</script>

<template>
  <h1>{{ t('consentTitle') }}</h1>
  <p>{{ t('consentIntro') }}</p>
  <p>
    <a :href="`${base}privacy.html`" target="_blank" rel="noopener">📄 {{ t('privacyPolicy') }}</a> ·
    <a :href="`${base}terms.html`" target="_blank" rel="noopener">📄 {{ t('termsOfUse') }}</a>
  </p>

  <label class="field"><span>{{ t('nickname') }}</span>
    <input type="text" v-model="nick" maxlength="32" autocomplete="nickname" /></label>
  <p class="hint">{{ t('nicknameHint') }}</p>

  <label class="check consent"><input type="checkbox" v-model="ok.privacy" /> {{ t('consentPrivacy') }}</label>
  <label class="check consent"><input type="checkbox" v-model="ok.licence" /> {{ t('consentLicence') }}</label>
  <label class="check consent"><input type="checkbox" v-model="ok.bulletin" /> {{ t('consentBulletin') }}</label>

  <div v-if="error" class="status err">{{ error }}</div>
  <button class="big primary" :disabled="!ready || busy" @click="accept">✓ {{ t('consentAccept') }}</button>
  <button class="btn wide" @click="decline">{{ t('consentDecline') }}</button>
</template>
