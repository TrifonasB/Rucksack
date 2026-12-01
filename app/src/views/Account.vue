<!-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { deleteMyAccount, profile, saveNickname, session, signInWithGoogle, signOut } from '../lib/supabase.js'
import { lang, t } from '../lib/i18n.js'

const router = useRouter()
const nick = ref('')
const message = ref(null)
const deleteStep = ref(0) // 0 idle, 1 asked, 2 deleting
const base = import.meta.env.BASE_URL
watch(profile, (p) => { nick.value = p?.nickname || '' }, { immediate: true })

async function save() {
  message.value = null
  try { await saveNickname(nick.value.trim()); message.value = { kind: 'ok', text: t('saved') } }
  catch (e) { message.value = { kind: 'err', text: e.code === '23505' ? t('nickTaken') : e.message } }
}

async function removeAccount() {
  if (deleteStep.value === 0) { deleteStep.value = 1; return }
  deleteStep.value = 2
  try {
    await deleteMyAccount()
    router.replace('/')
  } catch (e) {
    deleteStep.value = 0
    message.value = { kind: 'err', text: e.message }
  }
}

function when(iso) {
  return new Date(iso).toLocaleDateString(lang.value === 'en' ? 'en-GB' : 'el-GR', { day: 'numeric', month: 'long', year: 'numeric' })
}
</script>

<template>
  <h1>{{ t('account') }}</h1>
  <template v-if="!session">
    <p class="hint">{{ t('signInWhy') }}</p>
    <button class="big primary" @click="signInWithGoogle">{{ t('signIn') }}</button>
    <p class="hint">{{ t('signInNotice') }}
      <a :href="`${base}privacy.html`" target="_blank" rel="noopener">{{ t('privacyPolicy') }}</a> ·
      <a :href="`${base}terms.html`" target="_blank" rel="noopener">{{ t('termsOfUse') }}</a></p>
  </template>
  <template v-else>
    <p>{{ session.user.email }}</p>
    <label class="field"><span>{{ t('nickname') }}</span>
      <input type="text" v-model="nick" maxlength="32" /></label>
    <button class="btn primary wide" @click="save">{{ t('save') }}</button>
    <div v-if="message" :class="['status', message.kind]">{{ message.text }}</div>

    <p v-if="profile?.consented_at" class="hint">✓ {{ t('consentGiven') }} {{ when(profile.consented_at) }}
      (<a :href="`${base}privacy.html`" target="_blank" rel="noopener">{{ t('privacyPolicy') }}</a> ·
      <a :href="`${base}terms.html`" target="_blank" rel="noopener">{{ t('termsOfUse') }}</a>)</p>

    <button class="btn wide" @click="signOut">{{ t('signOut') }}</button>

    <h2>{{ t('deleteAccount') }}</h2>
    <p class="hint">{{ t('deleteAccountHint') }}</p>
    <button class="btn danger wide" :disabled="deleteStep === 2" @click="removeAccount">
      {{ deleteStep === 1 ? t('deleteAccountConfirm') : t('deleteAccount') }}</button>
  </template>
</template>
