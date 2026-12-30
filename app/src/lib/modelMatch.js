// A published pit beside the model (forecast mock-up 3.4): the model point that stands for it and
// how their key layers compare. Our rules, not from a source; for testers judging the model.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { bandAt, slopeBands } from './danger.js'
import { grainBase, grainOf } from './profile.js'
import { inRange, loadRanges } from './ranges.js'
import { supabase } from './supabase.js'

// The nearest of the model's 4 aspects (N 315–45°, E, S, W)
export const aspect4 = (deg) => (deg == null ? null : ['N', 'E', 'S', 'W'][Math.round((((deg % 360) + 360) % 360) / 90) % 4])

// The day in Greece (the model reads at 09:00 UTC, 11:00 or 12:00 Greek time)
const greekDay = (iso) => new Date(iso).toLocaleDateString('en-CA', { timeZone: 'Europe/Athens' })

/**
 * The model point for an observation: { range, elevation, aspect, day } or null when it is outside the
 * model ranges or has no position or time. Elevation and aspect may be missing: then they are null and
 * the caller says so. The band comes from that day's points (slopeFor), 2 or 3 heights by range.
 */
export async function modelPointFor(o) {
  if (o?.lat == null || o?.lon == null || !o.observed_at) return null
  const ranges = await loadRanges()
  const range = ranges.features.find((f) => f.properties.model && inRange(f, Number(o.lat), Number(o.lon)))
  if (!range) return null
  return {
    range,
    elevation: o.elevation_m == null ? null : Number(o.elevation_m),
    aspect: aspect4(o.aspect_deg),
    day: greekDay(o.observed_at),
  }
}

/** Of a model_profiles row, the slope that stands for the point: its band by height, its aspect. */
export function slopeFor(day, point) {
  const band = bandAt(slopeBands(day.slopes), point.elevation)?.k
  return day.slopes.find((s) => s.band === band && s.aspect === point.aspect) || null
}

/** That day's model profiles of the range (latest issued), or null. Signed-in users only (RLS). */
export async function modelDay(rangeId, day) {
  const { data, error } = await supabase.from('model_profiles').select('valid_at, model, split_m, slopes')
    .eq('range_id', rangeId).eq('valid_at', `${day}T09:00:00Z`).order('issued_at', { ascending: false }).limit(1)
  if (error || !data?.length) return null
  return data[0]
}

// Key layers: the ones a pit is dug for. Persistent grains and crusts, in two groups.
const GROUP = { FC: 'persistent', DH: 'persistent', SH: 'persistent', MFcr: 'crust', IF: 'crust' }
const keyOf = (l) => {
  const g = grainOf(l)
  const cls = g === 'MFcr' ? 'MFcr' : grainBase(g)
  return GROUP[cls] ? { cls, group: GROUP[cls] } : null
}
const mid = (l) => (l.depthTop ?? 0) + (l.thickness ?? 0) / 2
export const AGREE_CM = 10, PARTLY_CM = 20

/**
 * Pairs the pit's key layers with the model's, depth from the surface: "agree" when the same class
 * lies within AGREE_CM, "partly" when the same group (persistent or crust) lies within PARTLY_CM, else
 * "not" (not in the model). Each model layer pairs once, nearest first. Model key layers above the
 * pit's floor that pair with nothing are counted as "only in the model".
 */
export function compareLayers(pitLayers, modelLayers, pitDepth) {
  const pit = pitLayers.map((l) => ({ l, k: keyOf(l) })).filter((x) => x.k)
  const model = modelLayers.map((l) => ({ l, k: keyOf(l) })).filter((x) => x.k)
  const pairs = []
  for (const a of pit) for (const b of model) {
    const d = Math.abs(mid(a.l) - mid(b.l))
    const kind = a.k.cls === b.k.cls && d <= AGREE_CM ? 'agree' : a.k.group === b.k.group && d <= PARTLY_CM ? 'partly' : null
    if (kind) pairs.push({ a, b, d, kind })
  }
  pairs.sort((x, y) => (x.kind === y.kind ? x.d - y.d : x.kind === 'agree' ? -1 : 1))
  const usedA = new Set(), usedB = new Set(), links = []
  for (const p of pairs) {
    if (usedA.has(p.a) || usedB.has(p.b)) continue
    usedA.add(p.a); usedB.add(p.b)
    links.push({ pit: p.a.l, model: p.b.l, kind: p.kind })
  }
  const missed = pit.filter((x) => !usedA.has(x)).map((x) => x.l)
  const floor = pitDepth ?? Math.max(0, ...pitLayers.map((l) => (l.depthTop ?? 0) + (l.thickness ?? 0)))
  // The model writes a weak zone as several thin layers: neighbours of one group (within 2 cm) count once
  const onlyModel = []
  for (const x of model.filter((m) => !usedB.has(m) && (m.l.depthTop ?? 0) < floor)) {
    const prev = onlyModel.at(-1)
    if (prev && prev.group === x.k.group && (x.l.depthTop ?? 0) - prev.bottom <= 2) prev.bottom = (x.l.depthTop ?? 0) + (x.l.thickness ?? 0)
    else onlyModel.push({ l: x.l, group: x.k.group, bottom: (x.l.depthTop ?? 0) + (x.l.thickness ?? 0) })
  }
  return {
    links, missed, onlyModel,
    agree: links.filter((x) => x.kind === 'agree').length,
    partly: links.filter((x) => x.kind === 'partly').length,
    not: missed.length,
  }
}
