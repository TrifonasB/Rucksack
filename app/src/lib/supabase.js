// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { createClient } from '@supabase/supabase-js'
import { ref } from 'vue'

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

async function loadProfile() {
  if (!session.value) { profile.value = null; isReviewer.value = false; return }
  const { data } = await supabase.from('profiles').select('id, nickname, verified_observer')
    .eq('id', session.value.user.id).maybeSingle()
  profile.value = data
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

export async function saveNickname(nickname) {
  const { error } = await supabase.from('profiles').update({ nickname })
    .eq('id', session.value.user.id)
  if (error) throw error
  await loadProfile()
}
