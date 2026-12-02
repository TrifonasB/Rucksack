// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { createClient } from '@supabase/supabase-js'
import { computed, ref } from 'vue'

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY,
  {
    auth: {
      // PKCE returns ?code= in the query string, which doesn't collide with the hash router.
      flowType: 'pkce',
      detectSessionInUrl: true,
      persistSession: true,
    },
  },
)

export const session = ref(null)
export const profile = ref(null)
export const isReviewer = ref(false)
export const profileLoaded = ref(false)

// Version of the privacy policy + terms (public/privacy.html, public/terms.html). Bump it when either
// changes materially: everyone is asked to consent again (terms §6).
export const CONSENT_VERSION = '2026-12-02' // privacy v2: media, map providers
export const needsConsent = computed(() => !!session.value && profileLoaded.value
  && profile.value?.consent_version !== CONSENT_VERSION)

async function loadProfile() {
  if (!session.value) { profile.value = null; isReviewer.value = false; profileLoaded.value = false; return }
  const { data } = await supabase.from('profiles').select('id, nickname, verified_observer, consent_version, consented_at')
    .eq('id', session.value.user.id).maybeSingle()
  profile.value = data
  profileLoaded.value = true
  const { data: rev } = await supabase.rpc('is_reviewer')
  isReviewer.value = rev === true
}

supabase.auth.getSession().then(({ data }) => { session.value = data.session; loadProfile() })
supabase.auth.onAuthStateChange((_event, s) => {
  session.value = s
  loadProfile()
  // Remove ?code=... from the address bar after sign-in.
  if (s && location.search.includes('code=')) {
    history.replaceState(null, '', location.pathname + location.hash)
  }
})

export function signInWithGoogle() {
  return supabase.auth.signInWithOAuth({
    provider: 'google',
    options: { redirectTo: location.origin + import.meta.env.BASE_URL },
  })
}

export function signOut() {
  return supabase.auth.signOut()
}

export async function giveConsent(nickname) {
  const { error } = await supabase.rpc('give_consent', { version: CONSENT_VERSION, nick: nickname })
  if (error) throw error
  await loadProfile()
}

// Withdraws consent by deleting the account and, with it, every report (O-09, privacy policy).
export async function deleteMyAccount() {
  const { error } = await supabase.rpc('delete_my_account')
  if (error) throw error
  await supabase.auth.signOut()
}

export async function saveNickname(nickname) {
  const { error } = await supabase.from('profiles').update({ nickname })
    .eq('id', session.value.user.id)
  if (error) throw error
  await loadProfile()
}
