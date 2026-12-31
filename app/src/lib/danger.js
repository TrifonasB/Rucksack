// The danger forecast under test (O-19, testing phase; table in supabase/migrations/…_forecasts.sql).
// Signed-in testers only: the table is readable by signed-in users and nobody else.
// Design (author, 2026-12-30): a band per model point (two or three, by height); problems on 4 aspects
// (N, E, S, W); one level, not a range such as "2–3". Low confidence is not drawn (author, 2026-12-30:
// no hatching while every forecast is low confidence); the range sheet's status line says it.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { supabase } from './supabase.js'

// EAWS danger level colours (EAWS Standards, "Danger Scale" pictograms). Level 5 is a red and black
// chequer in print; a dark red here, as maps of the services draw it.
export const DANGER_COLORS = { 1: '#ccff66', 2: '#ffff00', 3: '#ff9900', 4: '#ff0000', 5: '#8b0000' }
export const ASPECTS4 = ['N', 'E', 'S', 'W']

/**
 * Each range's forecast days: Map rangeId → rows, one per day, earliest first. Empty when signed out or
 * none. The job writes a row per day (today and the days ahead, 06:00 to 06:00 Greek time); of rows for
 * the same day the latest issued is kept. Only days not yet over are read, so the first row is the one
 * for now (or, before 06:00, the coming day).
 */
export async function loadForecasts() {
  const { data, error } = await supabase.from('forecasts')
    .select('range_id, issued_at, valid_from, valid_to, bands, model, note_el, note_en')
    .gt('valid_to', new Date().toISOString())
    .order('issued_at', { ascending: false })
    .limit(1000)
  if (error) throw error
  const out = new Map()
  for (const r of data || []) {
    const days = out.get(r.range_id) || []
    if (!days.some((d) => d.valid_from === r.valid_from)) days.push(r)
    out.set(r.range_id, days)
  }
  for (const days of out.values()) days.sort((a, b) => new Date(a.valid_from) - new Date(b.valid_from))
  return out
}

// The bands, one per model point (author, 2026-12-30: a middle point at 1,800 m where the range is high
// enough): low, mid, high. Each starts halfway between its point and the one below, rounded down to
// 50 m, as the job's band_edges (trial/gr_forecast.py); rows before the middle point have low and high,
// split at split_m.
export const BAND_KEYS = ['low', 'mid', 'high']
const halfway = (a, b) => Math.floor((a + b) / 2 / 50) * 50

// Rules gr-v1.2: a band with too little snow has no level ("no rating", as EAWS): danger null, rating
// 'no_snow'. Shown as "–", never painted (no problem aspects), and with the field-test note like level 1.
export const rated = (b) => !!b && (!!b.danger || b.rating === 'no_snow')
/** Level 1 or no rating: the bands that get the "check the snow yourself" note. */
export const lowBand = (b) => rated(b) && (b.danger ?? 0) <= 1

/** A forecasts row's bands, highest first: [{ k, b, from (m, null for the lowest), height }]. */
export function forecastBands(bands) {
  const list = BAND_KEYS.filter((k) => rated(bands?.[k])).map((k) => ({ k, b: bands[k], height: bands[k].height_m }))
  list.forEach((x, i) => { x.from = i === 0 ? null : x.b.from_m ?? (x.k === 'high' ? bands.split_m ?? null : null) })
  return list.reverse()
}

/** Of a list from forecastBands (or slopeBands), the one a height falls in. */
export const bandAt = (list, z) => list.find((x) => x.from == null || z >= x.from) || null

/** A model_profiles row's points, highest first: [{ k, height, from }], bands from their heights. */
export function slopeBands(slopes) {
  const list = BAND_KEYS.map((k) => ({ k, height: slopes.find((s) => s.band === k)?.height_m })).filter((x) => x.height != null)
  list.forEach((x, i) => { x.from = i === 0 ? null : halfway(list[i - 1].height, x.height) })
  return list.reverse()
}

/** A range's highest level, and whether that band's confidence is low. */
export function mapLevel(f) {
  const bands = BAND_KEYS.map((k) => f.bands?.[k]).filter((b) => b?.danger)
  if (!bands.length) return BAND_KEYS.some((k) => rated(f.bands?.[k])) ? { danger: null, low: false } : null
  const top = bands.reduce((a, b) => (b.danger > a.danger ? b : a))
  return { danger: top.danger, low: bands.some((b) => b.danger === top.danger && b.confidence === 'low') }
}

// The map paints the levels ground by ground from the elevation tiles (overlays.js `danger`), in these
// colours: stronger on the problems' aspects, white stripes for low confidence.
