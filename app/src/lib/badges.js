// Points and badges (O-40). The server decides who has which badge (view observer_profiles,
// migration 0008); this file only names and orders them. Keep the keys in step with the migration.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { supabase } from './supabase.js'

export const BADGES = [
  { key: 'first_report', icon: 'snow' },
  { key: 'reports_10', icon: 'award' },
  { key: 'reports_50', icon: 'award' },
  { key: 'reports_100', icon: 'award' },
  { key: 'first_pit', icon: 'pit' },
  { key: 'full_profile', icon: 'pit' },
  { key: 'full_10', icon: 'award' },
  { key: 'saw_none_10', icon: 'check' },
  { key: 'media_10', icon: 'image' },
  { key: 'weeks_5', icon: 'clock' },
  { key: 'verified', icon: 'review' },
]

// Points per report, as report_points() in the migration: brief 2, good 5, full 10; pits × 1.5
export function reportPoints(kind, level) {
  const base = level === 'pro' ? 10 : level === 'good' ? 5 : 2
  return Math.floor(base * (kind === 'pit' ? 3 : 2) / 2)
}

export async function loadObserver(nickname) {
  const { data, error } = await supabase.from('observer_profiles').select('*').eq('nickname', nickname).maybeSingle()
  if (error) throw error
  return data
}
