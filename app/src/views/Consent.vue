<!-- Consent after the first sign-in, and again when the terms change (O-09).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { giveConsent, needsConsent, profile, session, signOut } from '../lib/supabase.js'
import { t } from '../lib/i18n.js'
import Icon from '../components/Icon.vue'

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
  <div class="acct">
    <div class="acct-hero">
      <span class="avatar avatar-lg"><Icon name="shield" size="30" /></span>
      <h1>{{ t('consentTitle') }}</h1>
      <p class="acct-email">{{ t('consentIntro') }}</p>
    </div>

    <section class="acct-card acct-list">
      <a class="acct-row acct-action" :href="`${base}privacy.html`" target="_blank" rel="noopener">
        <Icon name="drafts" size="18" class="muted" /><span class="acct-row-text">{{ t('privacyPolicy') }}</span>
        <Icon name="chevron" size="16" class="muted" /></a>
      <a class="acct-row acct-action" :href="`${base}terms.html`" target="_blank" rel="noopener">
        <Icon name="drafts" size="18" class="muted" /><span class="acct-row-text">{{ t('termsOfUse') }}</span>
        <Icon name="chevron" size="16" class="muted" /></a>
    </section>

    <section class="acct-card">
      <label class="acct-label" for="nick">{{ t('nicknameShort') }}</label>
      <input id="nick" class="acct-input" type="text" v-model="nick" maxlength="32" autocomplete="nickname" />
      <p class="fine">{{ t('nicknameHint') }}</p>
    </section>

    <section class="acct-card acct-list">
      <label v-for="k in ['privacy', 'licence', 'bulletin']" :key="k" class="acct-row consent-row">
        <input type="checkbox" v-model="ok[k]" class="tick" />
        <span class="acct-row-text">{{ t(k === 'privacy' ? 'consentPrivacy' : k === 'licence' ? 'consentLicence' : 'consentBulletin') }}</span>
      </label>
    </section>

    <p v-if="error" class="acct-msg err">{{ error }}</p>
    <div class="consent-actions">
      <button class="btn-sm primary consent-go" :disabled="!ready || busy" @click="accept">
        <Icon name="check" size="16" />{{ t('consentAccept') }}</button>
      <button class="btn-sm" @click="decline">{{ t('consentDecline') }}</button>
    </div>
  </div>
</template>
