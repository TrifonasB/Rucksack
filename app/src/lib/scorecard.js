// Model vs field (author, 2026-12-31: "go on with the comparisons as discussed"): the test forecast and
// the modelled snowpack against the testers' reports. Plain counts, no score of our own; small numbers
// are shown as they are. Two parts:
//   - forecastCard: the nightly check's rows (forecast_checks, gr_forecast.py check): the model's level
//     against the experts' opinions, the model's quiet days (level 1 or no rating) where reports saw
//     signs of instability or avalanches, and the problem types on both sides;
//   - pitCard: each published pit beside the model point that stands for it (lib/modelMatch.js): snow
//     depth, key layers, a persistent weak layer within a skier's reach on both sides, and the pit's
//     own signs of instability (lib/signs.js) against the model's weak layer.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { compareLayers, modelDay, modelPointFor, slopeFor } from './modelMatch.js'
import { signsLevel } from './signs.js'
import { supabase } from './supabase.js'

const median = (xs) => { const s = [...xs].sort((a, b) => a - b); return s.length ? s[Math.floor(s.length / 2)] : null }
const mean = (xs) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null)

/** forecast_checks rows from `since` (YYYY-MM-DD), the given lead; signed-in users only (RLS). */
export async function loadChecks(since, lead) {
  const { data, error } = await supabase.from('forecast_checks').select('*')
    .gte('day', since).eq('lead_days', lead).order('day', { ascending: false }).limit(5000)
  if (error) throw error
  return data || []
}

/** The forecast side: rows with at least one report (a band-day). */
export function forecastCard(rows) {
  const seen = rows.filter((r) => r.reports > 0)
  // Level against the median expert opinion
  const pairs = seen.filter((r) => r.opinion_levels?.length).map((r) => ({ r, m: r.model_level ?? 0, o: median(r.opinion_levels) }))
  const level = {
    n: pairs.length,
    same: pairs.filter((p) => p.m === p.o).length,
    near: pairs.filter((p) => Math.abs(p.m - p.o) <= 1).length,
    lower: pairs.filter((p) => p.m < p.o).length,
    higher: pairs.filter((p) => p.m > p.o).length,
    lowByTwo: pairs.filter((p) => p.o - p.m >= 2).map((p) => p.r), // the model two or more levels under
  }
  // Quiet days (rules gr-v1.2: level 1 or no rating) with signs of instability or avalanches seen
  const quiet = seen.filter((r) => (r.model_level ?? 0) <= 1)
  const alarming = (r) => r.seen_signs > 0 || r.avalanche_reports > 0
  const safety = { quiet: quiet.length, quietWithSigns: quiet.filter(alarming),
    rated: seen.filter((r) => (r.model_level ?? 0) >= 2).length, ratedWithSigns: seen.filter((r) => (r.model_level ?? 0) >= 2 && alarming(r)).length }
  // Problem types, where an expert gave problems
  const withOps = seen.filter((r) => r.opinion_problems?.length || r.opinion_levels?.length)
  const types = new Set(withOps.flatMap((r) => [...(r.model_problems || []), ...(r.opinion_problems || [])]))
  const problems = [...types].map((type) => ({
    type,
    both: withOps.filter((r) => r.model_problems?.includes(type) && r.opinion_problems?.includes(type)).length,
    model: withOps.filter((r) => r.model_problems?.includes(type) && !r.opinion_problems?.includes(type)).length,
    field: withOps.filter((r) => !r.model_problems?.includes(type) && r.opinion_problems?.includes(type)).length,
  })).sort((a, b) => b.both + b.model + b.field - (a.both + a.model + a.field))
  // Per range
  const byRange = new Map()
  for (const r of seen) {
    const x = byRange.get(r.range_id) || { range_id: r.range_id, bandDays: 0, reports: 0, signs: 0, pits: 0, days: new Set() }
    x.bandDays++; x.reports += r.reports; x.signs += r.seen_signs + r.avalanche_reports; x.pits += r.pits; x.days.add(r.day)
    byRange.set(r.range_id, x)
  }
  return { bandDays: seen.length, days: new Set(seen.map((r) => r.day)).size, level, safety, problems,
    ranges: [...byRange.values()].map((x) => ({ ...x, days: x.days.size })).sort((a, b) => b.bandDays - a.bandDays) }
}

// A persistent weak layer within a skier's reach: its top 18–94 cm below the surface (the app's pit rule,
// lib/profile.js FLAG_RULES depth; Schweizer & Jamieson 2007)
const REACH = [18, 94]
const PERSISTENT = /^(FC|DH|SH)/
const inReach = (l) => (l.depthTop ?? 0) >= REACH[0] && (l.depthTop ?? 0) <= REACH[1]
const pitWeak = (layers) => layers.some((l) => inReach(l) && [l.grainFormPrimary, l.grainFormSecondary].some((g) => g && PERSISTENT.test(g)))
const modelWeak = (layers) => layers.some((l) => l.weak && inReach(l))

/** Published pits observed from `since`, each beside its model point; signed-in users only. */
export async function loadPits(since) {
  const { data, error } = await supabase.from('published_observations')
    .select('id, observed_at, lat, lon, elevation_m, aspect_deg, signs, pit, total_depth_cm, site_name')
    .eq('kind', 'pit').gte('observed_at', `${since}T00:00:00Z`).order('observed_at', { ascending: false }).limit(500)
  if (error) throw error
  const days = new Map() // range|day → model_profiles row (one query each)
  const out = []
  for (const o of data || []) {
    const layers = o.pit?.snowProfileResults?.stratProfile?.layers || []
    const tests = o.pit?.snowProfileResults?.stbTests || []
    const row = { o, layers, range: null, slope: null, why: null }
    const p = await modelPointFor(o).catch(() => null)
    if (!p) { row.why = 'outside'; out.push(row); continue }
    row.range = p.range
    if (p.elevation == null || !p.aspect) { row.why = 'spot'; out.push(row); continue }
    const key = `${p.range.properties.id}|${p.day}`
    if (!days.has(key)) days.set(key, await modelDay(p.range.properties.id, p.day))
    const day = days.get(key)
    if (!day) { row.why = 'norun'; out.push(row); continue }
    const s = slopeFor(day, p)
    if (!s) { row.why = 'norun'; out.push(row); continue }
    row.slope = s
    row.cmp = layers.length && s.layers?.length ? compareLayers(layers, s.layers, o.total_depth_cm) : null
    row.pitWeak = pitWeak(layers)
    row.modelWeak = modelWeak(s.layers || [])
    row.signs = signsLevel({ tests, layers, seen: o.signs || [] })
    out.push(row)
  }
  return out
}

/** Totals over the matched pits. */
export function pitCard(rows) {
  const m = rows.filter((r) => r.slope)
  const hs = m.filter((r) => r.o.total_depth_cm != null && r.slope.hs != null).map((r) => r.slope.hs - r.o.total_depth_cm)
  const cmp = m.filter((r) => r.cmp)
  const sum = (k) => cmp.reduce((a, r) => a + (k === 'onlyModel' ? r.cmp.onlyModel.length : r.cmp[k]), 0)
  const grid = (xs, a, b) => ({ n: xs.length, both: xs.filter((r) => a(r) && b(r)).length, pitOnly: xs.filter((r) => a(r) && !b(r)).length,
    modelOnly: xs.filter((r) => !a(r) && b(r)).length, neither: xs.filter((r) => !a(r) && !b(r)).length })
  const unstable = (r) => r.signs === 'several' || r.signs === 'many'
  const tested = m.filter((r) => r.signs != null) // pits with a test result or a scorable layer boundary
  return {
    pits: rows.length, matched: m.length,
    unmatched: { outside: rows.filter((r) => r.why === 'outside').length, spot: rows.filter((r) => r.why === 'spot').length,
      norun: rows.filter((r) => r.why === 'norun').length },
    hs: { n: hs.length, mean: mean(hs), median: median(hs) },
    layers: { pits: cmp.length, agree: sum('agree'), partly: sum('partly'), not: sum('not'), onlyModel: sum('onlyModel') },
    weak: grid(m.filter((r) => r.layers.length), (r) => r.pitWeak, (r) => r.modelWeak),
    tests: grid(tested, unstable, (r) => r.modelWeak),
  }
}
