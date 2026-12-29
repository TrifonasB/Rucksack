// The weather at the report's place and time from Open-Meteo's forecast API (O-15, O-42): air
// temperature at the report's elevation, wind, precipitation and the freezing level, for the hour
// of the observation. The raw values are kept with the report (auto_values.forecast) so observed
// and forecast weather can be compared later (O-16); the form is prefilled from them, marked as
// "from the forecast" until the observer confirms or changes a value.
// Open-Meteo: free for non-commercial use, no key; attribution "Weather data by Open-Meteo.com".
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

const DIRS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']

export async function forecastAt(lat, lon, elevation, iso) {
  const at = new Date(iso)
  const day = at.toISOString().slice(0, 10)
  const url = 'https://api.open-meteo.com/v1/forecast'
    + `?latitude=${lat.toFixed(4)}&longitude=${lon.toFixed(4)}`
    // the elevation makes Open-Meteo correct the temperature from its grid height to this point
    + (elevation != null ? `&elevation=${Math.round(elevation)}` : '')
    + '&hourly=temperature_2m,rain,snowfall,wind_speed_10m,wind_direction_10m,freezing_level_height'
    + `&start_date=${day}&end_date=${day}&timezone=GMT`
  const res = await fetch(url)
  if (!res.ok) throw new Error(`forecast service ${res.status}`)
  const j = await res.json()
  const hr = j.hourly
  const i = Math.min(hr.time.length - 1, at.getUTCHours())
  return {
    source: 'open-meteo',
    time: `${hr.time[i]}Z`,
    elevation_m: j.elevation ?? null,
    temp_c: hr.temperature_2m[i],
    rain_mm: hr.rain[i],
    snowfall_cm: hr.snowfall[i],
    wind_kmh: hr.wind_speed_10m[i],
    wind_from_deg: hr.wind_direction_10m[i],
    freezing_level_m: hr.freezing_level_height[i],
  }
}

// The forecast in the form's own classes (WeatherSection): the same choices an observer makes
export function forecastToWeather(f) {
  if (!f) return {}
  const out = {}
  if (f.temp_c != null) out.airTemp = Math.round(f.temp_c * 2) / 2
  if (f.wind_kmh != null) {
    const v = f.wind_kmh
    out.wind = v < 1 ? 'w_calm' : v <= 25 ? 'w_light' : v <= 40 ? 'w_moderate' : v <= 60 ? 'w_strong' : 'w_extreme'
    if (v >= 1 && f.wind_from_deg != null) out.windDir = DIRS[Math.round(f.wind_from_deg / 45) % 8]
  }
  const snow = (f.snowfall_cm ?? 0) >= 0.1, rain = (f.rain_mm ?? 0) >= 0.1
  if (snow || rain) out.precip = snow && rain ? 'p_mixed' : snow ? 'p_snow' : 'p_rain'
  // Snow usually reaches about 300 m below the freezing level (a rule of thumb, not a model value);
  // rounded to 50 m. Only while it precipitates, when a snow line means something.
  if ((snow || rain) && f.freezing_level_m != null) out.snowLine = Math.max(0, Math.round((f.freezing_level_m - 300) / 50) * 50)
  return out
}

// Fill the empty weather fields from the forecast and mark them (weather.fromForecast). A field
// still marked is refreshed when the forecast is fetched again (a new place or time); a field the
// observer set or confirmed is never touched.
export function applyForecast(d, f) {
  const w = d.weather
  const fw = forecastToWeather(f)
  const marked = new Set(w.fromForecast || [])
  for (const k of [...marked]) if (!(k in fw)) { w[k] = null; marked.delete(k) } // e.g. it stopped snowing
  for (const [k, v] of Object.entries(fw)) {
    if (w[k] == null || marked.has(k)) { w[k] = v; marked.add(k) }
  }
  w.fromForecast = [...marked]
}

export const isForecast = (w, k) => !!w.fromForecast?.includes(k)
// The observer confirmed or changed a value: it is theirs now
export function confirmField(w, k) {
  if (!w.fromForecast) return
  const i = w.fromForecast.indexOf(k)
  if (i >= 0) w.fromForecast.splice(i, 1)
}
