// Send a draft to the database. Media stay on the phone until the upload step exists (O-12).
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { supabase } from './supabase.js'
import { saveDraft } from './drafts.js'
import { lang } from './i18n.js'
import { toCaaml } from './pit.js'

function finalValue(d, key) {
  return d.override[key] ?? d.auto[key] ?? null
}

function compact(obj) {
  const out = Object.fromEntries(Object.entries(obj || {}).filter(([, v]) => v !== null && v !== '' && v !== undefined))
  return Object.keys(out).length ? out : null
}

export async function submitDraft(d) {
  if (!d.location) throw new Error('needLocation')
  const elevation = finalValue(d, 'elevation_m')
  const slope = finalValue(d, 'slope_deg')
  const aspect = finalValue(d, 'aspect_deg')
  const row = {
    client_id: d.id,
    observed_at: new Date(d.observedAt).toISOString(),
    location: `SRID=4326;POINT(${d.location.lon} ${d.location.lat})`,
    location_source: d.location.source,
    gps_accuracy_m: d.location.accuracy ?? null,
    blur_location: d.blur,
    elevation_m: elevation,
    slope_deg: slope,
    aspect_deg: aspect,
    auto_values: d.auto,
    overridden: Object.keys(d.override).filter((k) => d.override[k] != null),
    kind: d.report,
    detail_level: d.detailed ? 'detailed' : 'quick',
    signs: d.signs.filter((s) => s !== 'none'), // "none" was dropped 2026-12-02: nothing ticked = nothing seen
    new_snow_cm: d.newSnowCm,
    surface: d.surface,
    wind_transport: d.windTransport,
    weather: compact(d.weather),
    avalanches: d.avalanches.length ? d.avalanches : null,
    penetration: compact(d.penetration),
    danger_layer_visible: false, // no danger layer exists yet (O-16 amended, O-19)
    notes: d.notes || null,
    media_count: d.media.length,
    language: lang.value,
  }

  let obsId
  const ins = await supabase.from('observations').insert(row).select('id').single()
  if (ins.error) {
    // 23505 = this draft was already sent (client_id is unique), e.g. a retry after a lost reply.
    if (ins.error.code !== '23505') throw ins.error
    const again = await supabase.from('observations').select('id').eq('client_id', d.id).single()
    if (again.error) throw again.error
    obsId = again.data.id
  } else {
    obsId = ins.data.id
  }

  if (d.report === 'pit') {
    const caaml = toCaaml(d.pit, {
      observedAt: row.observed_at, lat: d.location.lat, lon: d.location.lon, elevation, slope, aspect,
    })
    const pitRow = { observation_id: obsId, caaml, total_depth_cm: d.pit.hs ?? caaml.snowProfileResults.profileDepth ?? null }
    const p = await supabase.from('pits').upsert(pitRow, { onConflict: 'observation_id' })
    if (p.error) throw p.error
  }

  d.status = 'submitted'
  d.submittedAt = new Date().toISOString()
  d.serverId = obsId
  await saveDraft(d)
}
