// The danger forecast under test (O-19, testing phase; table in supabase/migrations/…_forecasts.sql).
// Signed-in testers only: the table is readable by signed-in users and nobody else.
// Design (author, 2026-12-30): two elevation bands split at one height; problems on 4 aspects (N, E,
// S, W); a low-confidence level is drawn hatched, not as a range such as "2–3".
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

/** What the map shows for a range: its highest level, hatched when that band's confidence is low. */
export function mapLevel(f) {
  const bands = [f.bands?.low, f.bands?.high].filter((b) => b?.danger)
  if (!bands.length) return null
  const top = bands.reduce((a, b) => (b.danger > a.danger ? b : a))
  return { danger: top.danger, low: bands.some((b) => b.danger === top.danger && b.confidence === 'low') }
}

// Fill patterns for the map, one per level, plain and hatched (white diagonal stripes for low
// confidence). 16 px at pixel ratio 2, so the stripes stay fine on phones.
export function addDangerPatterns(map) {
  for (const [lvl, color] of Object.entries(DANGER_COLORS)) {
    for (const low of [false, true]) {
      const id = `danger-${lvl}${low ? '-low' : ''}`
      if (map.hasImage(id)) continue
      const s = 16
      const c = document.createElement('canvas')
      c.width = c.height = s
      const g = c.getContext('2d')
      g.fillStyle = color
      g.fillRect(0, 0, s, s)
      if (low) {
        g.strokeStyle = 'rgba(255,255,255,0.85)'
        g.lineWidth = 3
        for (const o of [-s, 0, s]) { g.beginPath(); g.moveTo(o, s); g.lineTo(o + s, 0); g.stroke() }
      }
      map.addImage(id, g.getImageData(0, 0, s, s), { pixelRatio: 2 })
    }
  }
}
export const patternOf = (lv) => `danger-${lv.danger}${lv.low ? '-low' : ''}`
