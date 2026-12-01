<!-- Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { ref, watch } from 'vue'
import { profile, saveNickname, session, signInWithGoogle, signOut } from '../lib/supabase.js'
import { t } from '../lib/i18n.js'

const nick = ref('')
const message = ref(null)
watch(profile, (p) => { nick.value = p?.nickname || '' }, { immediate: true })

async function save() {
  message.value = null
  try { await saveNickname(nick.value.trim()); message.value = { kind: 'ok', text: t('saved') } }
  catch (e) { message.value = { kind: 'err', text: e.message } }
}
</script>

<template>
  <h1>{{ t('account') }}</h1>
  <template v-if="!session">
    <p class="hint">{{ t('signInWhy') }}</p>
    <button class="big primary" @click="signInWithGoogle">{{ t('signIn') }}</button>
  </template>
  <template v-else>
    <p>{{ session.user.email }}</p>
    <label class="field"><span>{{ t('nickname') }}</span>
      <input type="text" v-model="nick" maxlength="32" /></label>
    <button class="btn primary wide" @click="save">{{ t('save') }}</button>
    <div v-if="message" :class="['status', message.kind]">{{ message.text }}</div>
    <button class="btn wide" @click="signOut">{{ t('signOut') }}</button>
  </template>
</template>
