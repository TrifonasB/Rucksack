// Report checks in code, no AI (O-39): consistency warnings and a completeness score, the same for
// the observer before sending (on the phone, offline too) and for the reviewer. Warnings never block.
// Works on the stored row shape (published_observations / observations_review); a draft is turned
// into that shape first (draftAsRow).
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { hardnessHint, toCaaml } from './pit.js'
import { hardnessIndex } from './profile.js'

const finalValue = (d, k) => d.override?.[k] ?? d.auto?.[k] ?? null

// The fields of a draft as submit.js will store them
export function draftAsRow(d) {
  const pit = d.report === 'pit'
    ? toCaaml(d.pit, { observedAt: d.observedAt, lat: d.location?.lat, lon: d.location?.lon, siteName: d.siteName || null })
    : null
  return {
    kind: d.report,
    site_name: d.siteName || null,
    detail_level: d.detailed ? 'detailed' : 'quick',
    signs: d.signs, new_snow_cm: d.newSnowCm, snowline_m: d.snowlineM ?? null, surface: d.surface, wind_transport: d.windTransport,
    weather: d.weather, avalanches: d.avalanches, no_avalanches: d.noAvalanches && !d.avalanches.length,
    penetration: d.penetration, assessment: d.assessment, notes: d.notes, media_count: d.media.length,
    location_source: d.location?.source, gps_accuracy_m: d.location?.accuracy ?? null,
    elevation_m: finalValue(d, 'elevation_m'), slope_deg: finalValue(d, 'slope_deg'),
    pit, total_depth_cm: d.report === 'pit' ? (d.pit.hs ?? null) : null,
  }
}

const WET = ['M', 'W', 'V', 'S']
const has = (v) => v !== undefined && v !== null && v !== ''
const filled = (obj) => Object.values(obj || {}).filter(has).length

// Rough density ranges (kg/m³) for a few grain types: our own wide bounds, not from a source, so
// only values far outside the usual are pointed out ('note', not 'warn'). To refine with reviewers.
const DENSITY = { PP: [20, 300], DF: [40, 350], IF: [600, 950] }

// Each issue: { key, level: 'warn' (probably a mistake) | 'note' (worth a look), detail }
function pitIssues(o, out) {
  const r = o.pit?.snowProfileResults || {}
  const layers = r.stratProfile?.layers || []
  const tests = r.stbTests || []
  const temps = r.tempProfile?.obs || []
  const hs = o.total_depth_cm ?? r.hS ?? null
  const sum = layers.reduce((s, l) => s + (l.thickness || 0), 0)
  const bottom = hs ?? sum

  if (!layers.length && !tests.length && hs == null) out.push({ key: 'k_pitEmpty', level: 'warn' })
  if (tests.length && !layers.length) out.push({ key: 'k_testsNoLayers', level: 'note' })
  if (hs != null && sum > hs * 1.05 + 2) out.push({ key: 'k_layersOverHs', level: 'warn', detail: `Σ ${sum} / HS ${hs} cm` })
  if (hs != null && o.new_snow_cm != null && o.new_snow_cm > hs) {
    out.push({ key: 'k_newSnowOverHs', level: 'warn', detail: `${o.new_snow_cm} / HS ${hs} cm` })
  }
  for (const x of tests) {
    if (x.depthTop != null && bottom && x.depthTop > bottom) {
      out.push({ key: 'k_testBelow', level: 'warn', detail: `${x.notation} · ${bottom} cm` })
    }
    if (['ECTP', 'ECTN'].includes(x.code) && x.taps == null) out.push({ key: 'k_tapsMissing', level: 'warn', detail: x.notation })
    if (x.taps != null && (x.taps < 1 || x.taps > 30)) out.push({ key: 'k_tapsRange', level: 'warn', detail: x.notation })
    if (x.depthTop == null && x.code && !['ECTX', 'CTN', 'RB7'].includes(x.code) && x.type !== 'PropSawTest') {
      out.push({ key: 'k_testNoDepth', level: 'note', detail: x.notation })
    }
  }
  for (const x of temps) {
    if (x.snowTemp > 0) out.push({ key: 'k_tempPositive', level: 'warn', detail: `${x.depth} cm: ${x.snowTemp} °C` })
    if (bottom && x.depth > bottom) out.push({ key: 'k_tempBelow', level: 'warn', detail: `${x.depth} cm` })
  }
  for (const l of layers) {
    const at = `${l.depthTop}–${l.depthTop + (l.thickness || 0)} cm`
    // Wet snow is at 0 °C: a clearly colder reading inside a layer called wet does not fit
    const cold = temps.find((x) => x.depth >= l.depthTop && x.depth <= l.depthTop + (l.thickness || 0) && x.snowTemp < -1)
    if (WET.includes(l.wetness) && cold) out.push({ key: 'k_wetCold', level: 'warn', detail: `${at}: ${l.wetness}, ${cold.snowTemp} °C` })
    if (l.density != null) {
      const range = DENSITY[l.grainFormPrimary?.slice(0, 2) === 'IF' ? 'IF' : l.grainFormPrimary?.slice(0, 2)]
      if (l.density < 20 || l.density > 950) out.push({ key: 'k_densityRange', level: 'warn', detail: `${at}: ${l.density}` })
      else if (range && (l.density < range[0] || l.density > range[1])) {
        out.push({ key: 'k_densityGrain', level: 'note', detail: `${at}: ${l.grainFormPrimary} ${l.density} kg/m³` })
      }
    }
    const g = l.grainSize
    if (g?.avg != null && g.avgMax != null && g.avgMax < g.avg) out.push({ key: 'k_sizeOrder', level: 'warn', detail: `${at}: ${g.avg} > ${g.avgMax} mm` })
    if (g?.avg != null && g.avg > 20) out.push({ key: 'k_sizeLarge', level: 'note', detail: `${at}: ${g.avg} mm` })
    // Ice and crusts are hard (pit.js hardnessHint)
    const hint = hardnessHint({ hardness: l.hardness, grain: l.grainFormPrimary, marks: l.rucksackMarks }, hardnessIndex)
    if (hint) out.push({ key: hint === 'hh_ice' ? 'k_iceSoft' : 'k_crustSoft', level: 'note', detail: `${at}: ${l.grainFormPrimary || ''} ${l.hardness}`.trim() })
  }
}

function conditionsIssues(o, out) {
  const w = o.weather || {}
  if (w.precip && w.sky === 'sky_clear') out.push({ key: 'k_precipClear', level: 'warn' })
  if (w.airTemp != null && (w.airTemp < -40 || w.airTemp > 25)) out.push({ key: 'k_airTemp', level: 'warn', detail: `${w.airTemp} °C` })
  // Rain is weather since O-42 (precipitation rain or mixed); older reports have it as a sign
  const raining = w.precip === 'p_rain' || w.precip === 'p_mixed' || o.signs?.includes('rain_on_snow')
  if (raining && w.airTemp != null && w.airTemp < -3) out.push({ key: 'k_rainCold', level: 'warn', detail: `${w.airTemp} °C` })
  if (o.surface?.includes('wet') && w.airTemp != null && w.airTemp < -5) out.push({ key: 'k_wetSurfaceCold', level: 'note', detail: `${w.airTemp} °C` })
  if (o.new_snow_cm != null && o.new_snow_cm > 0 && w.precip === 'p_rain' && w.airTemp != null && w.airTemp > 5) {
    out.push({ key: 'k_snowWarmRain', level: 'note' })
  }
  for (const a of o.avalanches || []) {
    if (a.count > 50) out.push({ key: 'k_avCount', level: 'note', detail: String(a.count) })
    if (!a.type && !a.size) out.push({ key: 'k_avBare', level: 'note' })
  }
  if (o.penetration?.foot_cm != null && o.penetration?.ski_cm != null && o.penetration.ski_cm > o.penetration.foot_cm) {
    out.push({ key: 'k_penetration', level: 'warn', detail: `${o.penetration.ski_cm} > ${o.penetration.foot_cm} cm` })
  }
}

// Completeness: points for each part a report can carry, out of 100. Answers that say "saw none"
// count like any other answer: a negative observation is useful information (O-33).
function completeness(o) {
  const parts = []
  const add = (key, pts, ok) => parts.push({ key, pts, ok: !!ok })
  const w = o.weather || {}
  const media = o.media_count > 0
  const notes = (o.notes || '').trim().length >= 20
  if (o.kind === 'pit') {
    const r = o.pit?.snowProfileResults || {}
    const layers = r.stratProfile?.layers || []
    const tests = r.stbTests || []
    const all = (f) => layers.length > 0 && layers.every(f)
    add('c_hs', 10, o.total_depth_cm != null)
    add('c_layers', 15, all((l) => l.hardness))
    add('c_grains', 10, all((l) => l.grainFormPrimary))
    add('c_sizes', 10, all((l) => l.grainSize?.avg != null))
    add('c_wetness', 5, all((l) => l.wetness))
    add('c_density', 5, layers.some((l) => l.density != null))
    add('c_temps', 10, (r.tempProfile?.obs || []).length >= 3)
    add('c_tests', 15, tests.some((x) => x.code && (x.depthTop != null || ['ECTX', 'CTN', 'RB7'].includes(x.code))))
    add('c_weather', 5, filled(w) >= 2)
    add('c_place', 5, o.site_name || o.pit?.locRef?.name) // older profiles: only in the CAAML
    add('c_media', 5, media)
    add('c_notes', 5, notes)
  } else {
    add('c_signs', 15, o.signs?.length || o.wind_transport != null)
    add('c_avalanches', 15, o.avalanches?.length || o.no_avalanches)
    add('c_newSnow', 10, o.new_snow_cm != null)
    add('c_surface', 10, o.surface?.length)
    add('c_weather', 15, filled(w) >= 2)
    add('c_penetration', 5, filled(o.penetration) > 0)
    add('c_media', 15, media)
    add('c_notes', 10, notes)
    add('c_position', 5, o.location_source === 'map' || (o.gps_accuracy_m != null && o.gps_accuracy_m <= 50))
  }
  const score = parts.reduce((s, p) => s + (p.ok ? p.pts : 0), 0)
  return { score, parts }
}

// Brief / good / pro, from completeness; a report with warnings is held one level down until fixed
export function levelOf(score, warnings) {
  const lvl = score >= 75 ? 'pro' : score >= 40 ? 'good' : 'brief'
  if (!warnings) return lvl
  return lvl === 'pro' ? 'good' : 'brief'
}

export function checkReport(o) {
  const issues = []
  if (o.kind === 'pit') pitIssues(o, issues)
  conditionsIssues(o, issues)
  const { score, parts } = completeness(o)
  const warnings = issues.filter((x) => x.level === 'warn').length
  return { issues, warnings, score, parts, level: levelOf(score, warnings) }
}
