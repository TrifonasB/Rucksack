// Range outlines (O-27, O-28): drawn from the elevation model, corrected by the author.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

let cached = null
export function loadRanges() {
  if (!cached) {
    cached = fetch(`${import.meta.env.BASE_URL}ranges.geojson`).then((r) => {
      if (!r.ok) throw new Error(`ranges ${r.status}`)
      return r.json()
    }).catch((e) => { cached = null; throw e })
  }
  return cached
}

// Ray casting on [lon, lat] rings; polygons and multipolygons, outer rings only (no holes stored).
function inRing(lon, lat, ring) {
  let inside = false
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i]
    const [xj, yj] = ring[j]
    if ((yi > lat) !== (yj > lat) && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside
  }
  return inside
}

export function inRange(feature, lat, lon) {
  const g = feature.geometry
  const polys = g.type === 'Polygon' ? [g.coordinates] : g.coordinates
  return polys.some((p) => inRing(lon, lat, p[0]))
}

export function rangeName(feature, lang) {
  return lang === 'en' ? feature.properties.name_en : feature.properties.name_el
}
