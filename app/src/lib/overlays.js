// The terrain filter (O-24), computed in the browser from Copernicus GLO-30 elevation tiles: slopes of
// at least a chosen angle, facing chosen aspects, above a chosen elevation. It replaced separate slope,
// aspect and elevation layers on 2026-12-02 (see git history for those). Elevation comes from
// Mapterhorn's public Terrarium tiles (512 px WebP); for Greece the source is Copernicus GLO-30 (30 m).
// The painted layers (filter, slopes, snow, glow, danger, avalanche terrain) are MapLibre raster sources
// whose tiles are painted on request through the `rk-terrain://` protocol, from the same cached
// elevation tiles the relief and contours use. The pixels are painted in workers (painters.js,
// paint.worker.js) and handed to MapLibre as ImageBitmaps.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

import { blur } from './avyterrain.js'
import { gradient, paintTile, set, setPaintState } from './painters.js'

export { ASPECTS, AVY_COLORS, FLAT_MAX, FLAT_RGB, SLOPE_CLASSES } from './painters.js'

export const DEM_URL = 'https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'
export const DEM_MAX_Z = 12 // 512 px tiles at z12 ≈ 15–20 m pixels in Greece; GLO-30 has no more detail
const EARTH = 40075016.686

// Short form on the map; the full Copernicus acknowledgement is on the Credits page (#/credits)
export const DEM_ATTRIBUTION = 'Terrain: <a href="https://mapterhorn.com/attribution">Mapterhorn</a> · <a href="#/credits">Copernicus</a>'

// Latitude of a pixel row in a web-mercator tile
function rowLat(z, y, row, size) {
  const n = Math.PI - (2 * Math.PI * (y + row / size)) / 2 ** z
  return (180 / Math.PI) * Math.atan(Math.sinh(n))
}

// What the painters read. Kept here too, for the quick "nothing to paint" answers and the fallback.
const st = { snowGrid: null, glowRanges: null, glowOn: true, dangerRanges: null }
function setState(patch) {
  Object.assign(st, patch)
  setPaintState(patch) // the fallback painters on this page
  for (const w of workers) w.postMessage({ state: patch })
}

// The day's snowline map (snowlines.grid, migration 0015): int16 metres on a lon/lat grid, row 0 north
export function setSnowGrid(g) {
  const bytes = Uint8Array.from(atob(g.data), (ch) => ch.charCodeAt(0))
  setState({ snowGrid: { ...g, m: new Int16Array(bytes.buffer) } }) // little-endian, as every browser
}

// The ranges' glow: set by the main map; off with the highlight switch
export function setGlowRanges(features) {
  setState({ glowRanges: features.map((f) => {
    const g = f.geometry
    const rings = (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).map((p) => p[0])
    const pts = rings.flat()
    return { rings, bbox: [Math.min(...pts.map((q) => q[0])), Math.min(...pts.map((q) => q[1])),
      Math.max(...pts.map((q) => q[0])), Math.max(...pts.map((q) => q[1]))] }
  }) })
}
export function setGlowOn(on) { setState({ glowOn: on }) }

/** The danger shading: ranges [{ geometry, bands }] with bands from danger.js forecastBands (highest first), or null. */
export function setDangerRanges(ranges) {
  setState({ dangerRanges: ranges && ranges.map(({ geometry: g, bands }) => {
    const rings = (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).map((p) => p[0])
    const pts = rings.flat()
    return { rings,
      bands: bands.map(({ from, b }) => ({ from: from ?? -Infinity, danger: b.danger,
        aspects: new Set((b.problems || []).flatMap((q) => q.aspects || [])) })),
      bbox: [Math.min(...pts.map((q) => q[0])), Math.min(...pts.map((q) => q[1])),
        Math.max(...pts.map((q) => q[0])), Math.max(...pts.map((q) => q[1]))] }
  }) })
}
export const dangerActive = () => !!st.dangerRanges?.length

// Avalanche terrain (author, 2026-12-30: "a runout and avalanche terrain filter layer"): where
// avalanches start and how far they may run, from the terrain alone (no snow, no forecast).
// - Release: slopes of 30° and more. The 30 m elevation model smooths the ground, so a real 35° pitch
//   can come out near 28°: 25–30° is drawn fainter, as possible release.
// - Runout: from the top of each release zone, the path of steepest descent, kept while the line
//   back to its start is at least ALPHA steep (the reach angle, "Fahrböschung"; Lied & Bakkehøi 1980;
//   about 24° for usual avalanches, 18–20° for extreme ones), at most RUN_MAX_M long, widened a little.
// Painted from a 3×3 block of elevation tiles, so paths from slopes just outside a tile still reach it.
// The calculation: avyterrain.js, in a worker.
export const AVY_MIN_Z = 11 // ~30 m cells in Greece; coarser ones flatten the slopes below 25°
const avyCache = new Map() // `${z}/${x}/${y}` -> the tile's terrain, the last few tiles

/** A tile's avalanche terrain: { size, slope, runSect, runTop } per pixel of the tile. runSect: bits of
 *  the aspects (N 1, E 2, S 4, W 8) of the release tops whose runout reaches it; runTop: the highest of
 *  those tops (m). Shared by the avalanche layer and the danger shading. */
// Computed once per AVY_MIN_Z tile (~30 m cells, the elevation model's own detail) and cut out for the
// closer zooms: a phone asked for 9 elevation tiles and a calculation per z12 tile, and the shared
// elevation queue then dropped the snow and base tiles (author, 2026-12-30: "render issues again").
async function avyTerrain(getDemTile, z, x, y, abort) {
  const f = 2 ** (z - AVY_MIN_Z)
  const T = await raceAbort(blockTerrain(getDemTile, AVY_MIN_Z, Math.floor(x / f), Math.floor(y / f)), abort)
  if (!T || f === 1) return T
  const key = `${z}/${x}/${y}`
  if (avyCache.has(key)) return avyCache.get(key)
  // The part of the parent tile under this one, blended between the cells (author, 2026-12-31: blocky
  // up close, "it does not smooth the edges"): the slope bilinear, so the 25° and 30° lines run smooth;
  // the runout where the blended share of runout cells is half or more, with its neighbours' aspects
  // and highest top.
  const { size } = T, part = size / f, ox = (x % f) * part, oy = (y % f) * part
  const C = { size, slope: new Float32Array(size * size), runSect: new Uint8Array(size * size), runTop: new Float32Array(size * size) }
  const { cols, rows } = blendIndex(size, f, ox, oy)
  for (let r = 0; r < size; r++) {
    const [y0, y1, ty] = rows[r]
    for (let c = 0; c < size; c++) {
      const [x0, x1, tx] = cols[c], o = r * size + c
      const a = y0 * size + x0, b = y0 * size + x1, d = y1 * size + x0, e = y1 * size + x1
      C.slope[o] = (T.slope[a] * (1 - tx) + T.slope[b] * tx) * (1 - ty) + (T.slope[d] * (1 - tx) + T.slope[e] * tx) * ty
      const run = ((T.runSect[a] ? 1 - tx : 0) + (T.runSect[b] ? tx : 0)) * (1 - ty) + ((T.runSect[d] ? 1 - tx : 0) + (T.runSect[e] ? tx : 0)) * ty
      if (run >= 0.5) {
        C.runSect[o] = T.runSect[a] | T.runSect[b] | T.runSect[d] | T.runSect[e]
        C.runTop[o] = Math.max(T.runTop[a], T.runTop[b], T.runTop[d], T.runTop[e])
      }
    }
  }
  cachePut(key, C)
  return C
}

// For a tile f times finer than its parent, starting at parent pixel (ox, oy): per column and row the
// two parent cells around the pixel's centre and the weight of the second
function blendIndex(size, f, ox, oy) {
  const axis = (o) => Array.from({ length: size }, (_, k) => {
    const g = Math.min(Math.max(o + (k + 0.5) / f - 0.5, 0), size - 1)
    const i0 = Math.floor(g)
    return [i0, Math.min(i0 + 1, size - 1), g - i0]
  })
  return { cols: axis(ox), rows: axis(oy) }
}

// Past the elevation data's zoom (DEM_MAX_Z), heights blended from the parent tile, so the danger and
// avalanche layers can be painted finer than the 512 px tiles of zoom 12 (PAINT_MAX_Z)
export const PAINT_MAX_Z = 14
const demFine = new Map()
async function demTile(getDemTile, z, x, y, abort) {
  if (z <= DEM_MAX_Z) return getDemTile(z, x, y, abort)
  const key = `${z}/${x}/${y}`
  if (demFine.has(key)) return demFine.get(key)
  const f = 2 ** (z - DEM_MAX_Z)
  const P = await getDemTile(DEM_MAX_Z, Math.floor(x / f), Math.floor(y / f), abort)
  const size = P.width, part = size / f
  const { cols, rows } = blendIndex(size, f, (x % f) * part, (y % f) * part)
  const h = new Float32Array(size * size), p = P.data
  for (let r = 0; r < size; r++) {
    const [y0, y1, ty] = rows[r]
    for (let c = 0; c < size; c++) {
      const [x0, x1, tx] = cols[c]
      h[r * size + c] = (p[y0 * size + x0] * (1 - tx) + p[y0 * size + x1] * tx) * (1 - ty) + (p[y1 * size + x0] * (1 - tx) + p[y1 * size + x1] * tx) * ty
    }
  }
  const t = { width: size, height: size, data: h }
  demFine.set(key, t)
  if (demFine.size > 32) demFine.delete(demFine.keys().next().value)
  return t
}

function cachePut(key, v) {
  avyCache.set(key, v)
  if (avyCache.size > 64) avyCache.delete(avyCache.keys().next().value)
}

// A tile's own wait ends when MapLibre cancels it; the shared calculation goes on for the others
function raceAbort(job, abort) {
  if (!abort) return job
  return new Promise((resolve, reject) => {
    const stop = () => reject(new DOMException('aborted', 'AbortError'))
    if (abort.signal.aborted) return stop()
    abort.signal.addEventListener('abort', stop, { once: true })
    job.then(resolve, reject)
  })
}

function blockTerrain(getDemTile, z, x, y) {
  const key = `${z}/${x}/${y}`
  if (avyCache.has(key)) return avyCache.get(key) // done or under way (several tiles and layers share it)
  const job = computeTerrain(getDemTile, z, x, y)
  cachePut(key, job)
  job.catch(() => avyCache.delete(key)) // failed: try again next time
  return job
}

async function computeTerrain(getDemTile, z, x, y) {
  const tiles = await Promise.all([-1, 0, 1].flatMap((dy) => [-1, 0, 1].map((dx) =>
    getDemTile(z, x + dx, y + dy).catch(() => null))))
  const centre = tiles[4]
  if (!centre) return null
  const size = centre.width, S = 3 * size
  const raw = new Float32Array(S * S).fill(-1e4) // no data: paths stop there
  tiles.forEach((t, k) => {
    if (!t) return
    const ox = (k % 3) * size, oy = Math.floor(k / 3) * size
    for (let r = 0; r < size; r++) raw.set(t.data.subarray(r * size, (r + 1) * size), (oy + r) * S + ox)
  })
  const lat = rowLat(z, y, size / 2, size)
  const cell = (EARTH * Math.cos((lat * Math.PI) / 180)) / 2 ** z / size // metres per pixel
  return inAvyWorker(raw, size, cell)
}

// Two avalanche workers, created on first use; a job goes to the one with fewer waiting, answers matched by id
const AVY_WORKERS = 2
const avyWorkers = []
let avyJobs = 0
const avyPending = new Map()
function inAvyWorker(raw, size, cell) {
  if (!avyWorkers.length) {
    for (let k = 0; k < AVY_WORKERS; k++) {
      const w = new Worker(new URL('./avy.worker.js', import.meta.url), { type: 'module' })
      w.waiting = 0
      w.onmessage = (e) => { w.waiting--; avyPending.get(e.data.id)?.(e.data.T); avyPending.delete(e.data.id) }
      avyWorkers.push(w)
    }
  }
  const w = avyWorkers.reduce((a, b) => (b.waiting < a.waiting ? b : a))
  const id = ++avyJobs
  return new Promise((resolve) => {
    avyPending.set(id, resolve)
    w.waiting++
    w.postMessage({ id, raw, size, cell }, [raw.buffer])
  })
}

// The paint workers (author, 2026-12-31: "the map lagging on the new tiles"). A tile waits in a queue
// on this page and goes to a worker only when one is free, so tiles that scrolled away before their
// turn (MapLibre cancels them) are never painted. Without module workers or OffscreenCanvas in workers
// (older Safari), the tiles are painted on this page as before.
const PAINT_WORKERS = Math.min(3, Math.max(1, Math.round((navigator.hardwareConcurrency || 4) / 3)))
const workers = []
let paintJobs = 0
let noWorkers = typeof Worker === 'undefined' || typeof OffscreenCanvas === 'undefined'
const queue = []
function startWorkers() {
  if (workers.length || noWorkers) return
  try {
    for (let k = 0; k < PAINT_WORKERS; k++) {
      const w = new Worker(new URL('./paint.worker.js', import.meta.url), { type: 'module' })
      w.job = null
      w.onmessage = (e) => {
        const job = w.job
        w.job = null
        if (job && job.id === e.data.id) {
          if (e.data.error) job.resolve({ fallback: true })
          else job.resolve(e.data)
        }
        pump()
      }
      w.onerror = () => { // the worker could not start or crashed: paint on the page from now on
        noWorkers = true
        w.job?.resolve({ fallback: true })
        w.job = null
        for (const j of queue.splice(0)) j.resolve({ fallback: true })
      }
      w.postMessage({ state: st })
      workers.push(w)
    }
  } catch {
    noWorkers = true
  }
}
function pump() {
  for (const w of workers) {
    if (w.job || noWorkers) continue
    let job
    while ((job = queue.shift()) && job.abort?.signal.aborted) job.resolve({ aborted: true })
    if (!job) return
    w.job = job
    const { msg, transfer } = job.build()
    w.postMessage({ id: job.id, ...msg }, transfer)
  }
}
function inPaintWorker(build, abort) {
  startWorkers()
  if (noWorkers) return Promise.resolve({ fallback: true })
  return new Promise((resolve) => {
    queue.push({ id: ++paintJobs, build, abort, resolve })
    pump()
  })
}

/**
 * A small picture of the Relief map for the background picker: shaded relief from one elevation tile
 * on the Relief style's dark land colour, white above 1,600 m as a hint of the snow, the sea darker.
 * Returns a JPEG data URL.
 */
export function reliefThumbnail(tile, z, y, out = 128) {
  const { data: h, width: size } = tile
  const img = new ImageData(size, size)
  const ground = [44, 59, 72], snow = [236, 242, 247], sea = [11, 19, 27], shadow = [8, 12, 16]
  const az = (315 * Math.PI) / 180, zen = Math.PI / 4
  gradient(blurLight(h, size), size, z, y, (i, slope, aspect) => {
    if (h[i] <= 0) { set(img.data, i, sea); return }
    const s = (slope * Math.PI) / 180
    const lit = Math.cos(zen) * Math.cos(s) + Math.sin(zen) * Math.sin(s) * Math.cos(az - (aspect * Math.PI) / 180)
    const t = Math.max(0, Math.min(1, (Math.cos(zen) - lit) * 1.6)) // 0 = lit, 1 = deep shade
    const land = h[i] >= 1600 ? snow : ground
    set(img.data, i, [0, 1, 2].map((k) => Math.round(land[k] + (shadow[k] - land[k]) * t * 0.75)))
  })
  const full = new OffscreenCanvas(size, size)
  full.getContext('2d').putImageData(img, 0, 0)
  const c = document.createElement('canvas')
  c.width = c.height = out
  c.getContext('2d').drawImage(full, 0, 0, out, out)
  return c.toDataURL('image/jpeg', 0.85)
}
const blurLight = (h, size) => blur(h, size, 1)

/**
 * Register the `rk-terrain://kind/z/x/y?params` protocol. `getDemTile(z, x, y)` returns
 * { width, height, data: Float32Array } (the contour plugin's shared, cached elevation tiles).
 */
let emptyTile = null // transparent PNG for tiles with nothing painted (open sea, no snow, outside the ranges)
async function empty() {
  if (!emptyTile) {
    const c = new OffscreenCanvas(1, 1)
    c.getContext('2d') // a canvas needs a context before it can be encoded
    emptyTile = await (await c.convertToBlob({ type: 'image/png' })).arrayBuffer()
  }
  return { data: emptyTile.slice(0) }
}
const aborted = () => new DOMException('aborted', 'AbortError')

// On the page, when there are no workers: the old way, a PNG
async function paintHere(kind, h, size, z, x, y, query, T) {
  const px = paintTile(kind, h, size, z, x, y, query, T)
  if (!px) return empty()
  const img = new ImageData(px, size, size)
  if (typeof createImageBitmap === 'function') return { data: await createImageBitmap(img) }
  const canvas = new OffscreenCanvas(size, size)
  canvas.getContext('2d').putImageData(img, 0, 0)
  return { data: await (await canvas.convertToBlob({ type: 'image/png' })).arrayBuffer() }
}

export function registerTerrainProtocol(maplibregl, getDemTile) {
  maplibregl.addProtocol('rk-terrain', async (req, abort) => {
    const u = new URL(req.url.replace('rk-terrain://', 'http://x/'))
    const [kind, zs, xs, ys] = u.pathname.split('/').filter(Boolean)
    const z = Number(zs), x = Number(xs), y = Number(ys)
    const query = u.search.slice(1)
    if (kind === 'snow' && !st.snowGrid) return empty() // no snowline map (yet)
    if (kind === 'glow' && !(st.glowOn && st.glowRanges)) return empty() // no ranges (yet), or switched off
    if (kind === 'danger' && !dangerActive()) return empty() // signed out, or no forecast
    let terrain = null // avalanche terrain: the avalanche layer, and the danger shading's limits
    if (kind === 'avalanche' || (kind === 'danger' && z >= AVY_MIN_Z)) {
      terrain = await avyTerrain(getDemTile, z, x, y, abort)
      if (!terrain) return empty()
    }
    let tile
    try {
      tile = await demTile(getDemTile, z, x, y, abort)
    } catch (e) {
      if (abort.signal.aborted) throw e
      return empty() // Mapterhorn has no tile here (404 over open sea)
    }
    if (abort.signal.aborted) throw aborted()
    const size = tile.width
    // Copies go to the worker: the elevation tile and the terrain stay in their caches here
    const build = () => {
      const h = tile.data.slice()
      const T = terrain && { size: terrain.size, slope: terrain.slope.slice(), runSect: terrain.runSect.slice(), runTop: terrain.runTop.slice() }
      return { msg: { kind, h, size, z, x, y, query, T },
        transfer: [h.buffer, ...(T ? [T.slope.buffer, T.runSect.buffer, T.runTop.buffer] : [])] }
    }
    const r = await inPaintWorker(build, abort)
    if (r.aborted || abort.signal.aborted) { r.bmp?.close(); throw aborted() }
    if (r.fallback) return paintHere(kind, tile.data, size, z, x, y, query, terrain)
    if (r.empty) return empty()
    return { data: r.bmp }
  })
}

// Source and layer for one overlay. MapLibre zoom levels are one less than Leaflet's for the same view.
const OVERLAY_STYLE = {
  filter: { minzoom: 9, opacity: 0.6, resampling: 'linear' }, // smooth when zoomed past the elevation data
  slopes: { minzoom: 9, opacity: 0.5, resampling: 'linear' },
  avalanche: { minzoom: 11, maxzoom: PAINT_MAX_Z, opacity: 0.6, resampling: 'linear' }, // AVY_MIN_Z: coarser cells flatten the slopes
}

export function overlayUrl(kind, params = {}) {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v != null && v !== '')).toString()
  return `rk-terrain://${kind}/{z}/{x}/{y}${q ? `?${q}` : ''}`
}

export function addOverlay(map, kind, params, beforeId) {
  const st = OVERLAY_STYLE[kind]
  const id = `ov-${kind}`
  map.addSource(id, {
    type: 'raster', tiles: [overlayUrl(kind, params)], tileSize: 512,
    minzoom: st.minzoom, maxzoom: st.maxzoom ?? DEM_MAX_Z, attribution: DEM_ATTRIBUTION,
  })
  map.addLayer({
    id, type: 'raster', source: id, minzoom: st.minzoom,
    paint: { 'raster-opacity': st.opacity, 'raster-resampling': st.resampling ?? 'nearest', 'raster-fade-duration': 0 },
  }, beforeId)
}

export function removeOverlay(map, kind) {
  const id = `ov-${kind}`
  if (map.getLayer(id)) map.removeLayer(id)
  if (map.getSource(id)) map.removeSource(id)
}
