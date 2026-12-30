// "Save this range" for use with no signal (docs/sources/map-download.md §4, step 1): fetch the
// tiles that cover one range ahead of time, from the same servers the map uses, so the service
// worker keeps them (vite.config.js: Mapterhorn in "map-tiles", 30 days; OpenFreeMap in
// "openfreemap", 30 days). Nothing new is hosted by us.
//   - elevation (Mapterhorn, 512 px): z5–12. Relief, contours, slopes and 3D are all drawn on the
//     phone from these, so they need nothing more;
//   - streets, paths and names (OpenFreeMap vector tiles): z9–14, from the tile address the map is
//     using now. OpenFreeMap moves to a new address when it updates its data (every few weeks), so a
//     range saved long ago may lose its paths: saving again before a trip refreshes everything.
// The satellite backgrounds are not saved (Esri's terms on storing tiles are unverified, and Sentinel
// tiles are large).
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { DEM_MAX_Z, DEM_URL } from './overlays.js'
import { featureBounds } from './mapbase.js'

const DEM_ZOOMS = [5, DEM_MAX_Z]
const VECTOR_ZOOMS = [9, 14]
const MAX_VECTOR_TILES = 900 // a very wide range leaves out z14 rather than download thousands
const PARALLEL = 6
const KEY = 'savedRanges'

// The xyz tiles at zoom z that cover [[w, s], [e, n]]
function tilesIn([[w, s], [e, n]], z) {
  const k = 2 ** z
  const tx = (lon) => Math.min(k - 1, Math.max(0, Math.floor(((lon + 180) / 360) * k)))
  const ty = (lat) => Math.min(k - 1, Math.max(0, Math.floor(((1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2) * k)))
  const out = []
  for (let x = tx(w); x <= tx(e); x++) for (let y = ty(n); y <= ty(s); y++) out.push({ z, x, y })
  return out
}
const fill = (tpl, { z, x, y }) => tpl.replace('{z}', z).replace('{x}', x).replace('{y}', y)

// Every tile address for one range. A margin of about 2 km keeps the approach in view.
export function rangeTileUrls(feature, vectorTemplate) {
  const [[w, s], [e, n]] = featureBounds(feature)
  const m = 0.02
  const box = [[w - m, s - m], [e + m, n + m]]
  const urls = []
  for (let z = DEM_ZOOMS[0]; z <= DEM_ZOOMS[1]; z++) urls.push(...tilesIn(box, z).map((t) => fill(DEM_URL, t)))
  if (vectorTemplate) {
    let vec = []
    for (let z = VECTOR_ZOOMS[0]; z <= VECTOR_ZOOMS[1]; z++) vec.push(...tilesIn(box, z))
    if (vec.length > MAX_VECTOR_TILES) vec = vec.filter((t) => t.z < VECTOR_ZOOMS[1])
    urls.push(...vec.map((t) => fill(vectorTemplate, t)))
  }
  return urls
}

/**
 * Fetch every tile of a range; onProgress(done, total) after each. Resolves to { tiles, bytes, failed }.
 * A 404 is not a failure: Mapterhorn leaves out tiles over open sea.
 */
export async function saveRange(feature, vectorTemplate, onProgress, signal) {
  const urls = rangeTileUrls(feature, vectorTemplate)
  // Ask the browser to keep this site's storage under pressure (no prompt in most browsers)
  try { await navigator.storage?.persist?.() } catch { /* not offered */ }
  let next = 0, done = 0, bytes = 0, failed = 0
  async function worker() {
    while (next < urls.length && !signal?.aborted) {
      const url = urls[next++]
      try {
        const r = await fetch(url, { mode: 'cors', signal })
        if (r.ok) bytes += (await r.arrayBuffer()).byteLength
        else if (r.status !== 404) failed++
      } catch { if (!signal?.aborted) failed++ }
      onProgress?.(++done, urls.length)
    }
  }
  await Promise.all(Array.from({ length: PARALLEL }, worker))
  return { tiles: urls.length, bytes, failed }
}

// When each range was last saved on this phone: { [rangeId]: { at, bytes } }
export function savedRanges() {
  try { return JSON.parse(localStorage.getItem(KEY) || '{}') } catch { return {} }
}
export function rememberSaved(id, info) {
  const all = savedRanges()
  all[id] = info
  try { localStorage.setItem(KEY, JSON.stringify(all)) } catch { /* full or private */ }
}
