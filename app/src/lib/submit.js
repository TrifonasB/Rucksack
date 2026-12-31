// Send a draft to the database. Media stay on the phone until the upload step exists (O-12).
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { profile, supabase } from './supabase.js'
import { saveDraft } from './drafts.js'
import { lang } from './i18n.js'
import { toCaaml } from './pit.js'
import { checkReport, draftAsRow } from './checks.js'

function finalValue(d, key) {
  return d.override[key] ?? d.auto[key] ?? null
}

function compact(obj) {
  const out = Object.fromEntries(Object.entries(obj || {}).filter(([, v]) => v !== null && v !== '' && v !== undefined))
  return Object.keys(out).length ? out : null
}

function cleanAvalanche(a) {
  const out = compact({ ...a, aspects: a.aspects?.length ? a.aspects : null, people: compact(a.people) }) || {}
  out.count = a.count ?? 1
  return out
}

function cleanAssessment(a) {
  return compact({ danger: a?.danger, stability: a?.stability, problems: a?.problems?.length ? a.problems : null })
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
    // Nothing ticked = not reported; 'none' alone = looked and saw none (O-33)
    signs: d.signs.includes('none') ? ['none'] : d.signs,
    new_snow_cm: d.newSnowCm,
    surface: d.surface,
    wind_transport: d.windTransport,
    // fromForecast: the fields still as the forecast filled them, not confirmed by the observer (O-42)
    weather: compact({ ...d.weather, fromForecast: d.weather.fromForecast?.length ? d.weather.fromForecast : null }),
    avalanches: d.avalanches.length ? d.avalanches.map(cleanAvalanche) : null,
    no_avalanches: d.noAvalanches === true && !d.avalanches.length ? true : null,
    // Expert opinion: only sent by verified observers; the database refuses it from others (O-34)
    assessment: profile.value?.verified_observer ? cleanAssessment(d.assessment) : null,
    penetration: compact(d.penetration),
    danger_layer_visible: false, // no danger layer exists yet (O-16 amended, O-19)
    notes: d.notes || null,
    site_name: d.siteName?.trim() || null, // both reports (O-43, migration 0010)
    media_count: d.media.length,
    language: lang.value,
  }
  // The snowline seen (migration 0020): only when filled in, so other reports work before it is applied
  if (d.report === 'conditions' && d.snowlineM != null) row.snowline_m = Math.round(d.snowlineM)
  // The report check's result, for points (O-39, O-40); the reviewer sees if it was tampered with
  const check = checkReport(draftAsRow(d))
  row.check_score = check.score
  row.check_level = check.level

  let obsId
  let ins = await supabase.from('observations').insert(row).select('id').single()
  if (ins.error?.code === 'PGRST204') { // a database without migration 0008 / 0010 yet: send without them
    delete row.check_score
    delete row.check_level
    delete row.site_name // a snow profile still keeps it in its CAAML
    ins = await supabase.from('observations').insert(row).select('id').single()
  }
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
      observedAt: row.observed_at, lat: d.location.lat, lon: d.location.lon, elevation, slope, aspect, siteName: row.site_name,
    })
    const pitRow = { observation_id: obsId, caaml, total_depth_cm: d.pit.deep ? null : (d.pit.hs ?? caaml.snowProfileResults.profileDepth ?? null) } // 2 m+: not measured
    const p = await supabase.from('pits').upsert(pitRow, { onConflict: 'observation_id' })
    if (p.error) throw p.error
  }

  d.status = 'submitted'
  d.submittedAt = new Date().toISOString()
  d.serverId = obsId
  await saveDraft(d)
}
