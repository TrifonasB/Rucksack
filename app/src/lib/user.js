// The signed-in user as shown in the menu and on the account page: picture, name, initials.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { computed, ref, watch } from 'vue'
import { profile, session } from './supabase.js'

/** Set when the Google picture fails to load; the initials show instead. Reset for each new user. */
export const avatarFailed = ref(false)
watch(() => session.value?.user?.id, () => { avatarFailed.value = false })
/** For <img @error>: templates can't assign to an imported ref. */
export function avatarError() { avatarFailed.value = true }

export const avatarUrl = computed(() => {
  const m = session.value?.user?.user_metadata
  return (!avatarFailed.value && (m?.avatar_url || m?.picture)) || null
})

export const displayName = computed(() => profile.value?.nickname || session.value?.user?.user_metadata?.full_name
  || session.value?.user?.email || '')

export const initials = computed(() => displayName.value.split(/[\s@._-]+/).filter(Boolean).slice(0, 2)
  .map((w) => w[0].toUpperCase()).join('') || '?')
