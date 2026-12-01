// Send a draft to the database. Media stay on the phone until the upload step exists (O-12).
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { supabase } from './supabase.js'
import { saveDraft } from './drafts.js'
import { lang } from './i18n.js'

function finalValue(d, key) {
  return d.override[key] ?? d.auto[key] ?? null
}

export async function submitDraft(d) {
  if (!d.location) throw new Error('needLocation')
  const kind = d.media.some((m) => m.kind === 'video' || m.kind === 'audio') && !d.signs.length
    && d.newSnowCm == null && !d.surface.length ? 'media' : 'quick'
  const row = {
    client_id: d.id,
    observed_at: new Date(d.observedAt).toISOString(),
    location: `SRID=4326;POINT(${d.location.lon} ${d.location.lat})`,
    location_source: d.location.source,
    gps_accuracy_m: d.location.accuracy ?? null,
    blur_location: d.blur,
    elevation_m: finalValue(d, 'elevation_m'),
    slope_deg: finalValue(d, 'slope_deg'),
    aspect_deg: finalValue(d, 'aspect_deg'),
    auto_values: d.auto,
    overridden: Object.keys(d.override).filter((k) => d.override[k] != null),
    kind,
    signs: d.signs,
    new_snow_cm: d.newSnowCm,
    surface: d.surface,
    wind_transport: d.windTransport,
    notes: d.notes || null,
    media_count: d.media.length,
    language: lang.value,
  }
  const { error } = await supabase.from('observations').insert(row)
  // 23505 = this draft was already sent (client_id is unique), e.g. a retry after a lost reply.
  if (error && error.code !== '23505') throw error
  d.status = 'submitted'
  d.submittedAt = new Date().toISOString()
  await saveDraft(d)
}
