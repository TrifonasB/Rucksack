<!-- Profile / account: who you are, your public nickname, consent, sign out, delete (O-09).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { deleteMyAccount, profile, saveNickname, session, signOut } from '../lib/supabase.js'
import { avatarError, avatarUrl, displayName, initials } from '../lib/user.js'
import { lang, t } from '../lib/i18n.js'
import Icon from '../components/Icon.vue'
import GoogleSignIn from '../components/GoogleSignIn.vue'
import ObserverStats from '../components/ObserverStats.vue'
import { loadObserver } from '../lib/badges.js'

const router = useRouter()
const nick = ref('')
const message = ref(null)
const saving = ref(false)
const deleteStep = ref(0) // 0 idle, 1 asked, 2 deleting
const base = import.meta.env.BASE_URL
watch(profile, (p) => { nick.value = p?.nickname || '' }, { immediate: true })

// Own points and badges, from the same public view others see (O-40)
const myStats = ref(null)
watch(() => profile.value?.nickname, async (n) => {
  myStats.value = null
  if (!n) return
  try { myStats.value = await loadObserver(n) } catch { myStats.value = null } // view missing before migration 0008
}, { immediate: true })

async function save() {
  message.value = null
  saving.value = true
  try { await saveNickname(nick.value.trim()); message.value = { kind: 'ok', text: t('saved') } }
  catch (e) { message.value = { kind: 'err', text: e.code === '23505' ? t('nickTaken') : e.message } }
  finally { saving.value = false }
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
  <div class="acct">
    <template v-if="!session">
      <div class="acct-hero">
        <span class="avatar avatar-lg"><Icon name="user" size="30" /></span>
        <h1>{{ t('account') }}</h1>
      </div>
      <GoogleSignIn />
      <p class="fine acct-note">{{ t('signInWhy') }}</p>
    </template>

    <template v-else>
      <div class="acct-hero">
        <span class="avatar avatar-lg">
          <img v-if="avatarUrl" :src="avatarUrl" alt="" referrerpolicy="no-referrer" @error="avatarError">
          <template v-else>{{ initials }}</template>
        </span>
        <h1>{{ displayName }}</h1>
        <p class="acct-email">{{ session.user.email }}</p>
        <span v-if="profile?.verified_observer" class="acct-badge"><Icon name="check" size="14" />{{ t('verifiedObserver') }}</span>
      </div>

      <section class="acct-card">
        <label class="acct-label" for="nick">{{ t('nicknameShort') }}</label>
        <div class="acct-inline">
          <input id="nick" type="text" v-model="nick" maxlength="32" autocomplete="nickname" />
          <button class="btn-sm primary" :disabled="saving || nick.trim() === (profile?.nickname || '')" @click="save">
            {{ t('save') }}</button>
        </div>
        <p class="fine">{{ t('nicknameHint') }}</p>
        <p v-if="message" :class="['acct-msg', message.kind]">{{ message.text }}</p>
      </section>

      <!-- Points and badges (O-40); the public profile shows the earned badges only -->
      <section v-if="myStats" class="acct-card">
        <p class="acct-label"><Icon name="award" size="16" /> {{ t('pointsBadges') }}</p>
        <ObserverStats :stats="myStats" />
        <router-link :to="`/observer/${encodeURIComponent(myStats.nickname)}`" class="fine">{{ t('publicProfile') }}</router-link>
      </section>

      <section class="acct-card acct-list">
        <div v-if="profile?.consented_at" class="acct-row">
          <Icon name="shield" size="18" class="muted" />
          <span class="acct-row-text">{{ t('consentGiven') }} {{ when(profile.consented_at) }}
            <small><a :href="`${base}privacy.html`" target="_blank" rel="noopener">{{ t('privacyPolicy') }}</a> ·
              <a :href="`${base}terms.html`" target="_blank" rel="noopener">{{ t('termsOfUse') }}</a></small></span>
        </div>
        <button class="acct-row acct-action" @click="signOut">
          <Icon name="logout" size="18" class="muted" />
          <span class="acct-row-text">{{ t('signOut') }}</span>
        </button>
      </section>

      <section class="acct-danger">
        <p class="fine">{{ t('deleteAccountHint') }}</p>
        <button :class="['btn-sm', 'danger', { armed: deleteStep === 1 }]" :disabled="deleteStep === 2" @click="removeAccount">
          <Icon name="trash" size="16" />{{ deleteStep === 1 ? t('deleteAccountConfirm') : t('deleteAccount') }}</button>
      </section>
    </template>
  </div>
</template>
