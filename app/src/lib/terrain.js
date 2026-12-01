// Elevation, slope and aspect from the Copernicus GLO-90 elevation model, via Open-Meteo's
// elevation API (O-15). Always correctable by the observer.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

const STEP_M = 90 // one grid cell of the 90 m model

export async function terrainAt(lat, lon) {
  const dLat = STEP_M / 111320
  const dLon = STEP_M / (111320 * Math.cos((lat * Math.PI) / 180))
  // centre, north, south, east, west
  const lats = [lat, lat + dLat, lat - dLat, lat, lat]
  const lons = [lon, lon, lon, lon + dLon, lon - dLon]
  const url = `https://api.open-meteo.com/v1/elevation?latitude=${lats.map((v) => v.toFixed(6)).join(',')}`
    + `&longitude=${lons.map((v) => v.toFixed(6)).join(',')}`
  const res = await fetch(url)
  if (!res.ok) throw new Error(`elevation service ${res.status}`)
  const [zc, zn, zs, ze, zw] = (await res.json()).elevation
  const dzdx = (ze - zw) / (2 * STEP_M) // rise towards east
  const dzdy = (zn - zs) / (2 * STEP_M) // rise towards north
  const slope = (Math.atan(Math.hypot(dzdx, dzdy)) * 180) / Math.PI
  // Aspect = compass direction the slope faces (downhill)
  let aspect = (Math.atan2(-dzdx, -dzdy) * 180) / Math.PI
  if (aspect < 0) aspect += 360
  return {
    elevation_m: Math.round(zc),
    slope_deg: Math.round(slope),
    aspect_deg: slope < 3 ? null : Math.round(aspect) % 360, // flat ground has no aspect
  }
}

const POINTS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
export function aspectName(deg) {
  if (deg == null) return '–'
  return POINTS[Math.round(deg / 45) % 8]
}
