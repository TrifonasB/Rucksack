// Report vocabulary (O-33 to O-38, docs/sources/report-form-benchmark.md): the choices the forms
// offer, EAWS codes for export, and the upgrade of drafts and records saved by older versions.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

// Signs of instability. 'none' = looked and saw none (O-33); an empty list = not reported.
// Simple mode asks the three anyone recognises; expert adds glide cracks and remote triggering
// (O-42). 'rain_on_snow' is no longer asked (rain is in the weather) but stays valid for old rows.
export const SIGNS_SIMPLE = ['whumpf', 'cracks', 'recent_avalanches']
export const SIGNS = [...SIGNS_SIMPLE, 'glide_cracks', 'remote_trigger']
export const SURFACES_SIMPLE = ['powder', 'wind_affected', 'crust', 'wet', 'ice']
export const SURFACES = ['powder', 'wind_affected', 'crust', 'surface_hoar', 'near_surface_facets', 'graupel', 'wet', 'ice', 'other']
export const SKY = ['sky_clear', 'sky_partly', 'sky_overcast', 'sky_fog']
export const PRECIP = ['p_snow', 'p_graupel', 'p_mixed', 'p_rain']
export const INTENSITY = ['i_light', 'i_moderate', 'i_heavy']
export const WIND = ['w_calm', 'w_light', 'w_moderate', 'w_strong', 'w_extreme']
export const DIRS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']

// One avalanche entry (EAWS avalanche size, type, moisture, trigger; O-36, O-37)
export const AV_SIZES = [1, 2, 3, 4, 5, 'unknown']
export const AV_TYPES = ['a_slab', 'a_loose', 'a_glide', 'a_cornice']
export const AV_MOISTURE = ['dry', 'wet']
export const TRIGGERS = ['t_natural', 't_person', 't_vehicle', 't_explosive']
export const AV_WHEN = ['today', 'yesterday', 'earlier']
export const PEOPLE = ['caught', 'buried', 'injured', 'killed']

// Expert opinion (O-34): EAWS danger level, avalanche problems, snowpack stability
export const DANGER = [1, 2, 3, 4, 5]
export const PROBLEMS = ['new_snow', 'wind_slab', 'persistent_weak_layers', 'wet_snow', 'gliding_snow', 'cornices', 'no_distinct_avalanche_problem']
export const STABILITY = ['good', 'fair', 'poor', 'very_poor']

// remote: asked until 2026-12-29, now a sign of instability (O-42); kept on older entries
export function newAvalanche() {
  return {
    count: 1, size: null, type: null, moisture: null, trigger: null, remote: null,
    aspects: [], elevation: null, when: null, people: null,
  }
}

// Avalanche entries saved before 2026-12-10: one aspect, "wet" as a type, "human" trigger.
export function upgradeAvalanche(a) {
  const out = { ...newAvalanche(), ...a }
  if (!Array.isArray(out.aspects)) out.aspects = []
  if (a.aspect && !out.aspects.includes(a.aspect)) out.aspects.push(a.aspect)
  delete out.aspect
  if (out.type === 'a_wet') { out.type = null; out.moisture = out.moisture || 'wet' }
  if (out.trigger === 't_human') out.trigger = 't_person'
  if (out.trigger === 't_unknown') out.trigger = null
  return out
}

// Drafts saved by older versions: bring their values onto today's choices.
export function upgradeDraft(d) {
  if (d.weather?.precip === 'p_none') d.weather.precip = null
  if (d.weather?.sky === 'sky_few' || d.weather?.sky === 'sky_broken') d.weather.sky = 'sky_partly'
  const s = d.surface.indexOf('sastrugi')
  if (s >= 0) {
    d.surface.splice(s, 1)
    if (!d.surface.includes('wind_affected')) d.surface.push('wind_affected')
  }
  d.avalanches = d.avalanches.map(upgradeAvalanche)
  if (d.noAvalanches === undefined) d.noAvalanches = null
  if (!d.assessment) d.assessment = {}
}

// "Saw none" is exclusive with the signs it denies (O-33). Blowing snow is weather now (O-42),
// so "saw none" no longer answers it.
export function sawNoSigns(d) { return d.signs.includes('none') }
export function setNoSigns(d, on) {
  if (on) {
    d.signs.splice(0, d.signs.length, 'none')
    if (d.noAvalanches == null && !d.avalanches.length) d.noAvalanches = true
  } else {
    d.signs.splice(0, d.signs.length)
  }
}
export function toggleSign(d, value) {
  const n = d.signs.indexOf('none')
  if (n >= 0) d.signs.splice(n, 1)
  const i = d.signs.indexOf(value)
  if (i >= 0) d.signs.splice(i, 1); else d.signs.push(value)
  if (value === 'recent_avalanches' && i < 0) d.noAvalanches = null
}
export function toggleBlowing(d) { d.windTransport = d.windTransport ? null : true }

// "Weather now" (simple mode, O-42): five chips written onto the expert fields, so both modes
// store the same thing. Snowing and raining together are mixed precipitation.
const SNOWING = ['p_snow', 'p_graupel', 'p_mixed'], RAINING = ['p_rain', 'p_mixed']
export const isSnowing = (w) => SNOWING.includes(w.precip)
export const isRaining = (w) => RAINING.includes(w.precip)
export function togglePrecip(w, which) {
  const snow = which === 'snow' ? !isSnowing(w) : isSnowing(w)
  const rain = which === 'rain' ? !isRaining(w) : isRaining(w)
  w.precip = snow && rain ? 'p_mixed' : snow ? (w.precip === 'p_graupel' ? 'p_graupel' : 'p_snow') : rain ? 'p_rain' : null
}
export const isStrongWind = (w) => w.wind === 'w_strong' || w.wind === 'w_extreme'
export function toggleStrongWind(w) { w.wind = isStrongWind(w) ? null : 'w_strong' }
export const isFog = (w) => w.sky === 'sky_fog'
export function toggleFog(w) { w.sky = isFog(w) ? null : 'sky_fog' }
export function setNoAvalanches(d, on) {
  d.noAvalanches = on ? true : null
  if (on) {
    d.avalanches.splice(0, d.avalanches.length)
    const i = d.signs.indexOf('recent_avalanches')
    if (i >= 0) d.signs.splice(i, 1)
  }
}

// One avalanche entry as a line of text; t is the i18n function. Reads old and new shapes.
export function avalancheText(raw, t) {
  const a = upgradeAvalanche(raw)
  const people = a.people && PEOPLE.filter((p) => a.people[p] != null).map((p) => `${t(`pp_${p}`)} ${a.people[p]}`).join(', ')
  return [
    `${a.count ?? 1}×`,
    a.size != null ? `${t('sizeShort')} ${a.size === 'unknown' ? '?' : a.size}` : null,
    a.type ? t(a.type) : null,
    a.moisture ? t(`m2_${a.moisture}`) : null,
    a.trigger ? t(a.trigger) + (a.remote ? ` (${t('remote').toLowerCase()})` : '') : null,
    a.aspects.length ? a.aspects.join(' ') : null,
    a.elevation ? `${a.elevation} m` : null,
    a.when ? t(`when_${a.when}`) : null,
    people || null,
  ].filter(Boolean).join(' · ')
}

// ---------------------------------------------------------------- export (O-38)
const EAWS_TYPE = { a_slab: 'slab', a_loose: 'loose', a_glide: 'glide', a_cornice: 'cornice' }
const EAWS_TRIGGER = { t_natural: 'natural', t_person: 'person', t_vehicle: 'vehicle', t_explosive: 'explosives' }
const strip = (k) => (k ? k.replace(/^(sky|p|i|w)_/, '') : null)

// Data from other services in a published report, to credit as their licences ask (O-42, O-43):
// the elevation, slope and aspect always come from Open-Meteo's elevation API (Copernicus GLO-90);
// weather left as the forecast filled it from Open-Meteo's forecast. Open-Meteo data: CC BY 4.0.
export const usesForecast = (o) => !!o?.weather?.fromForecast?.length
export function dataSources(o) {
  return [
    { what: 'elevation, slope, aspect', by: 'Open-Meteo.com (Copernicus GLO-90)', licence: 'CC BY 4.0', url: 'https://open-meteo.com/' },
    ...(usesForecast(o) ? [{ what: 'forecast weather', by: 'Open-Meteo.com', licence: 'CC BY 4.0', url: 'https://open-meteo.com/' }] : []),
  ]
}

// One published observation (a row of published_observations) in the Rucksack export format:
// field names in English, codes from EAWS / CAAML v6 where one exists; null = not reported.
export function exportObservation(o) {
  const signs = o.signs || []
  const w = o.weather || {}
  const sky = w.sky === 'sky_few' || w.sky === 'sky_broken' ? 'sky_partly' : w.sky
  return {
    format: 'rucksack-observation/1',
    licence: 'CC BY 4.0',
    attribution: `${o.nickname || 'anonymous'} / Rucksack`,
    data_sources: dataSources(o),
    id: o.id,
    observed_at: o.observed_at,
    observer: { nickname: o.nickname, verified: !!o.verified_observer },
    location: {
      lat: Number(o.lat), lon: Number(o.lon),
      uncertainty_m: o.location_uncertainty_m ?? null,
      rounded: !!o.blur_location,
      place_name: o.site_name || o.pit?.locRef?.name || null,
    },
    elevation_m: o.elevation_m, slope_deg: o.slope_deg, aspect_deg: o.aspect_deg,
    report_type: o.kind === 'pit' ? 'snow_pit' : 'conditions',
    detail_level: o.detail_level ?? null,
    signs_of_instability: signs.includes('none') ? { none_observed: true, observed: [] }
      : { none_observed: false, observed: [...signs, ...(o.wind_transport ? ['blowing_snow'] : [])] },
    blowing_snow: o.wind_transport ?? null,
    new_snow_24h_cm: o.new_snow_cm ?? null,
    snowline_m: o.snowline_m ?? null, // where the snow on the ground starts, as seen (migration 0020)
    surface: (o.surface || []).map((s) => (s === 'sastrugi' ? 'wind_affected' : s)),
    weather: Object.keys(w).length ? {
      sky: strip(sky), precipitation: strip(w.precip), intensity: strip(w.precipIntensity),
      wind: strip(w.wind), wind_from: w.windDir ?? null, air_temp_c: w.airTemp ?? null,
      rain_snow_line_m: w.snowLine ?? null,
      from_forecast: w.fromForecast ?? [], // fields not confirmed by the observer (Open-Meteo)
    } : null,
    penetration_cm: o.penetration ?? null,
    avalanches: o.no_avalanches ? { none_observed: true, observed: [] } : {
      none_observed: false,
      observed: (o.avalanches || []).map(upgradeAvalanche).map((a) => ({
        count: a.count ?? 1,
        size: a.size ?? null,
        type: EAWS_TYPE[a.type] ?? null,
        moisture: a.moisture ?? null,
        trigger: EAWS_TRIGGER[a.trigger] ?? null,
        remote: a.remote ?? null,
        aspects: a.aspects,
        elevation_m: a.elevation ?? null,
        released: a.when ?? null,
        people: a.people ?? null,
      })),
    },
    expert_opinion: o.assessment ? {
      danger_level: o.assessment.danger ?? null,
      avalanche_problems: o.assessment.problems ?? [],
      snowpack_stability: o.assessment.stability ?? null,
    } : null,
    snow_pit_caaml: o.pit ?? null,
    notes: o.notes ?? null,
    media_count: o.media_count ?? 0,
  }
}

export function downloadFile(name, text, mime) {
  const url = URL.createObjectURL(new Blob([text], { type: mime }))
  const a = document.createElement('a')
  a.href = url
  a.download = name
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
