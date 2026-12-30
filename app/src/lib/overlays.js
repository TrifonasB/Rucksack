// The terrain filter (O-24), computed in the browser from Copernicus GLO-30 elevation tiles: slopes of
// at least a chosen angle, facing chosen aspects, above a chosen elevation. It replaced separate slope,
// aspect and elevation layers on 2026-12-02 (see git history for those). Elevation comes from
// Mapterhorn's public Terrarium tiles (512 px WebP); for Greece the source is Copernicus GLO-30 (30 m).
// The filter is a MapLibre raster source whose tiles are painted on request through the
// `rk-terrain://` protocol, from the same cached elevation tiles the relief and contours use.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

import { AVY_POSSIBLE, AVY_RELEASE, blur } from './avyterrain.js'

export const DEM_URL = 'https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'
export const DEM_MAX_Z = 12 // 512 px tiles at z12 ≈ 15–20 m pixels in Greece; GLO-30 has no more detail
const EARTH = 40075016.686

// Short form on the map; the full Copernicus acknowledgement is on the Credits page (#/credits)
export const DEM_ATTRIBUTION = 'Terrain: <a href="https://mapterhorn.com/attribution">Mapterhorn</a> · <a href="#/credits">Copernicus</a>'

// Aspect colours: the filter paints matching slopes in their aspect's colour (the dial is the legend)
export const ASPECTS = [
  { name: 'N', color: [40, 90, 230] },
  { name: 'NE', color: [0, 170, 210] },
  { name: 'E', color: [40, 180, 90] },
  { name: 'SE', color: [150, 200, 40] },
  { name: 'S', color: [240, 200, 0] },
  { name: 'SW', color: [250, 140, 0] },
  { name: 'W', color: [225, 50, 50] },
  { name: 'NW', color: [180, 70, 200] },
]
export const FLAT_RGB = [60, 170, 130] // gentle ground (the "Flat" slope option): one calm colour, aspect ignored
export const FLAT_MAX = 15 // degrees: gentle ground for the "Flat" option (author's choice, 2026-12-02; was 25)
const NO_ASPECT_BELOW = 5 // degrees: on near-flat ground the aspect is just noise

// Latitude of a pixel row in a web-mercator tile
function rowLat(z, y, row, size) {
  const n = Math.PI - (2 * Math.PI * (y + row / size)) / 2 ** z
  return (180 / Math.PI) * Math.atan(Math.sinh(n))
}

// Slope and aspect from a 3×3 neighbourhood (Horn's method), edges clamped to the tile.
function gradient(h, size, z, y, cb) {
  for (let r = 0; r < size; r++) {
    const lat = rowLat(z, y, r + 0.5, size)
    const cell = (EARTH * Math.cos((lat * Math.PI) / 180)) / 2 ** z / size // metres per pixel
    const r0 = Math.max(r - 1, 0) * size
    const r1 = r * size
    const r2 = Math.min(r + 1, size - 1) * size
    for (let c = 0; c < size; c++) {
      const c0 = Math.max(c - 1, 0)
      const c2 = Math.min(c + 1, size - 1)
      const a = h[r0 + c0], b = h[r0 + c], cc = h[r0 + c2]
      const d = h[r1 + c0], f = h[r1 + c2]
      const g = h[r2 + c0], hh = h[r2 + c], i = h[r2 + c2]
      const dzdx = ((cc + 2 * f + i) - (a + 2 * d + g)) / (8 * cell) // rise towards east
      const dzdy = ((a + 2 * b + cc) - (g + 2 * hh + i)) / (8 * cell) // rise towards north
      const slope = (Math.atan(Math.hypot(dzdx, dzdy)) * 180) / Math.PI
      let aspect = (Math.atan2(-dzdx, -dzdy) * 180) / Math.PI // direction the slope faces
      if (aspect < 0) aspect += 360
      cb(r1 + c, slope, aspect, h[r1 + c])
    }
  }
}

function set(out, i, rgb, alpha = 255) {
  out[i * 4] = rgb[0]; out[i * 4 + 1] = rgb[1]; out[i * 4 + 2] = rgb[2]; out[i * 4 + 3] = alpha
}

// blur (avyterrain.js): the 30 m model is noisy; without a light box blur the aspect flips back and
// forth along the filter's edges and it looks speckled.

// Slope classes (step 5 in docs/sources/map-3d.md): the usual 5° bands from 30°, as on avalanche
// maps; below 30° nothing is painted. The sheet shows these as its legend.
export const SLOPE_CLASSES = [
  { from: 30, to: 35, color: [240, 215, 40] },
  { from: 35, to: 40, color: [245, 140, 30] },
  { from: 40, to: 45, color: [220, 40, 40] },
  { from: 45, to: 91, color: [140, 60, 170] },
]

// The day's snowline map (snowlines.grid, migration 0015): int16 metres on a lon/lat grid, row 0 north
let snowGrid = null
export function setSnowGrid(g) {
  const bytes = Uint8Array.from(atob(g.data), (ch) => ch.charCodeAt(0))
  snowGrid = { ...g, m: new Int16Array(bytes.buffer) } // little-endian, as every browser
}
// The line at a point: bilinear between the grid's cell centres
function lineAt(g, lon, lat) {
  const gx = Math.min(Math.max((lon - g.west) / g.step - 0.5, 0), g.nx - 1)
  const gy = Math.min(Math.max((g.north - lat) / g.step - 0.5, 0), g.ny - 1)
  const x0 = Math.floor(gx), y0 = Math.floor(gy)
  const x1 = Math.min(x0 + 1, g.nx - 1), y1 = Math.min(y0 + 1, g.ny - 1)
  const tx = gx - x0, ty = gy - y0, m = g.m
  const top = m[y0 * g.nx + x0] * (1 - tx) + m[y0 * g.nx + x1] * tx
  const bot = m[y1 * g.nx + x0] * (1 - tx) + m[y1 * g.nx + x1] * tx
  return top * (1 - ty) + bot * ty
}
const SNOW_EDGE = 40 // metres each side of the line over which the snow fades in
const SNOW_LOW = [200, 216, 230], SNOW_HIGH = [246, 249, 252] // a little blue at the line, white higher up

// The ranges' glow (author, 2026-12-30: no border, the terrain glow): a warm tint inside each range
// that rises with the ground, faint low down and full from GLOW_FULL, fading out softly at the range's
// edge; the snow is painted over it, and the map fades it out as you zoom in (mapbase.js). Set by the
// main map (setGlowRanges); off with the highlight switch.
let glowRanges = null
let glowOn = true
const GLOW_RGB = [214, 128, 72]
const GLOW_FROM = 800, GLOW_FULL = 1300 // metres
const GLOW_LOW = 0.2, GLOW_HIGH = 0.75 // opacity at the range's low ground and from GLOW_FULL up
export function setGlowRanges(features) {
  glowRanges = features.map((f) => {
    const g = f.geometry
    const rings = (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).map((p) => p[0])
    const pts = rings.flat()
    return { rings, bbox: [Math.min(...pts.map((q) => q[0])), Math.min(...pts.map((q) => q[1])),
      Math.max(...pts.map((q) => q[0])), Math.max(...pts.map((q) => q[1]))] }
  })
}
export function setGlowOn(on) { glowOn = on }

// Web-mercator pixel position of a lon/lat in tile (z, x, y)
const mercX = (lon, z, x, size) => (((lon + 180) / 360) * 2 ** z - x) * size
const mercY = (lat, z, y, size) => {
  const r = (lat * Math.PI) / 180
  return (((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * 2 ** z - y) * size
}
// The ranges over a tile as a soft mask (0..255 per pixel), or null when none touches it. Drawn on a
// larger canvas and cropped, so the blur does not stop at the tile's edge.
function rangeMask(z, x, y, size) {
  if (!glowOn || !glowRanges) return null
  const n = 2 ** z
  const west = (x / n) * 360 - 180, east = ((x + 1) / n) * 360 - 180
  const north = rowLat(z, y, 0, size), south = rowLat(z, y, size, size)
  const pad = (east - west) * 0.1
  const hit = glowRanges.filter((r) => r.bbox[0] < east + pad && r.bbox[2] > west - pad && r.bbox[1] < north + pad && r.bbox[3] > south - pad)
  if (!hit.length) return null
  const blur = Math.min(24, Math.max(2, 2 ** (z - 7))) // about 1 km of fade, at most 24 px
  const m = Math.ceil(blur * 2)
  const c = new OffscreenCanvas(size + 2 * m, size + 2 * m)
  const g = c.getContext('2d')
  g.filter = `blur(${blur}px)`
  g.fillStyle = '#fff'
  g.beginPath()
  for (const r of hit) {
    for (const ring of r.rings) {
      ring.forEach(([lon, lat], k) => {
        const px = mercX(lon, z, x, size) + m, py = mercY(lat, z, y, size) + m
        if (k) g.lineTo(px, py); else g.moveTo(px, py)
      })
      g.closePath()
    }
  }
  g.fill()
  const a = g.getImageData(m, m, size, size).data
  const out = new Uint8Array(size * size)
  for (let i = 0; i < out.length; i++) out[i] = a[i * 4 + 3]
  return out
}

// The danger forecast under test, ground by ground (author, 2026-12-30: "different estimates per aspect
// and elevation"; "the danger stays on the snow, the snow shows under it"): each pixel of a range takes
// its band's level (the band its height falls in: two or three per range) in the EAWS colour, on the aspects
// where that band's problems are and nowhere else. No stripes for low confidence (author, 2026-12-30:
// "drop hatching"; every forecast is low confidence for now, and the range sheet says so once).
// Only on the snow when a snowline map is loaded (no snow, no avalanche danger). Translucent, over the
// snow. Set by the main map (setDangerRanges) for signed-in testers.
let dangerRanges = null
const DANGER_RGB = { 1: [204, 255, 102], 2: [255, 255, 0], 3: [255, 153, 0], 4: [255, 0, 0], 5: [139, 0, 0] } // danger.js DANGER_COLORS
const DANGER_ON = 0.55 // opacity on release slopes of 30° and more, on a problem aspect
const DANGER_POSSIBLE = 0.35, DANGER_RUNOUT = 0.3 // 25–30° slopes, and the runout below
const DANGER_COARSE_MIN = 15 // degrees, zoomed out (below AVY_MIN_Z): coarse cells read steep ground gentler
const DANGER_BELOW_LINE = 100 // metres below the snowline the danger still shows (patchy snow at the line)
const SECTOR = ['N', 'E', 'S', 'W'] // 90° sectors around each aspect
/** ranges: [{ geometry, bands }] with bands from danger.js forecastBands (highest first), or null. */
export function setDangerRanges(ranges) {
  dangerRanges = ranges && ranges.map(({ geometry: g, bands }) => {
    const rings = (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).map((p) => p[0])
    const pts = rings.flat()
    return { rings,
      bands: bands.map(({ from, b }) => ({ from: from ?? -Infinity, danger: b.danger,
        aspects: new Set((b.problems || []).flatMap((q) => q.aspects || [])) })),
      bbox: [Math.min(...pts.map((q) => q[0])), Math.min(...pts.map((q) => q[1])),
        Math.max(...pts.map((q) => q[0])), Math.max(...pts.map((q) => q[1]))] }
  })
}
export const dangerActive = () => !!dangerRanges?.length

// Each range drawn in its own colour (red = index + 1), so a pixel knows its range; alpha is the cover
function rangeIndexMask(list, z, x, y, size) {
  const c = new OffscreenCanvas(size, size)
  const g = c.getContext('2d')
  list.forEach((r, k) => {
    g.fillStyle = `rgb(${k + 1},0,0)`
    g.beginPath()
    for (const ring of r.rings) {
      ring.forEach(([lon, lat], j) => {
        const px = mercX(lon, z, x, size), py = mercY(lat, z, y, size)
        if (j) g.lineTo(px, py); else g.moveTo(px, py)
      })
      g.closePath()
    }
    g.fill()
  })
  return g.getImageData(0, 0, size, size).data
}

// Where two bands meet (author, 2026-12-30: "blend the different shades of danger"), the colour passes
// from one to the other over BLEND_M either side of the edge: two levels' colours mix, and a band whose
// aspect is not flagged fades out instead of stopping at a line. bands: highest first; z: the height that
// picks the band; alphaOf(band): its opacity here (0: not painted).
const BLEND_M = 75
function blendBands(out, i, bands, z, cover, alphaOf) {
  const k = bands.findIndex((q) => z >= q.from)
  if (k < 0) return
  let parts = [[bands[k], 1]]
  const up = k > 0 ? bands[k - 1].from - z : Infinity // below the edge with the band above
  const down = z - bands[k].from // above the edge with the band below
  if (up < BLEND_M) parts = [[bands[k - 1], 0.5 - up / (2 * BLEND_M)], [bands[k], 0.5 + up / (2 * BLEND_M)]]
  else if (k + 1 < bands.length && down < BLEND_M) parts = [[bands[k], 0.5 + down / (2 * BLEND_M)], [bands[k + 1], 0.5 - down / (2 * BLEND_M)]]
  let a = 0, rr = 0, gg = 0, bb = 0
  for (const [b, w] of parts) {
    const aw = alphaOf(b) * w
    if (!aw) continue
    const c = DANGER_RGB[b.danger]
    a += aw; rr += c[0] * aw; gg += c[1] * aw; bb += c[2] * aw
  }
  if (a > 0) set(out, i, [rr / a, gg / a, bb / a], Math.round(a * cover))
}

// Painters: (heights, size, z, y, params, out RGBA, x)
const PAINTERS = {
  // Limited to avalanche terrain (author, 2026-12-30: "also limit the danger zones"): release slopes on
  // the band's problem aspects (full from 30°, lighter 25–30°), and the runout below release tops that
  // are on a flagged aspect within their own band (lighter). Not the rest of the ground.
  danger(h, size, z, y, p, out, x, T) {
    if (!dangerRanges) return
    const n = 2 ** z
    const west = (x / n) * 360 - 180, east = ((x + 1) / n) * 360 - 180
    const north = rowLat(z, y, 0, size), south = rowLat(z, y, size, size)
    const hit = dangerRanges.filter((r) => r.bbox[0] < east && r.bbox[2] > west && r.bbox[1] < north && r.bbox[3] > south)
    if (!hit.length) return
    const idx = rangeIndexMask(hit, z, x, y, size)
    const g = snowGrid
    const lons = new Float64Array(size)
    for (let c = 0; c < size; c++) lons[c] = ((x + (c + 0.5) / size) / n) * 360 - 180
    // Zoomed out the cells are coarse and the aspect flips from pixel to pixel: smoother, and no gentle ground
    gradient(blur(h, size, T ? 1 : 2), size, z, y, (i, slope, aspect) => {
      const cover = idx[i * 4 + 3]
      if (!cover || h[i] <= 0) return
      const r = hit[idx[i * 4] - 1]
      if (!r) return
      const row = Math.floor(i / size), col = i % size
      const line = g ? lineAt(g, lons[col], rowLat(z, y, row + 0.5, size)) - DANGER_BELOW_LINE : -Infinity
      const sector = SECTOR[Math.round(aspect / 90) % 4]
      if (!T) {
        // Zoomed out (cells too coarse for the slopes): the band's problem aspects, as before
        if (h[i] < line || slope < DANGER_COARSE_MIN) return
        blendBands(out, i, r.bands, h[i], cover, (b) => (b.aspects.has(sector) ? DANGER_ON : 0))
        return
      }
      const ts = T.slope[i]
      if (ts >= AVY_POSSIBLE) {
        // Release ground: its own band, on the band's problem aspects only, on the snow
        if (h[i] < line || slope < NO_ASPECT_BELOW) return
        const a = ts >= AVY_RELEASE ? DANGER_ON : DANGER_POSSIBLE
        blendBands(out, i, r.bands, h[i], cover, (b) => (b.aspects.has(sector) ? a : 0))
      } else if (T.runSect[i]) {
        // Runout: the band of its highest release top, if one of the tops' aspects is flagged there
        if (T.runTop[i] < line) return
        blendBands(out, i, r.bands, T.runTop[i], cover,
          (b) => ([0, 1, 2, 3].some((k) => (T.runSect[i] & (1 << k)) && b.aspects.has(SECTOR[k])) ? DANGER_RUNOUT : 0))
      }
    })
  },
  // The ranges' glow (its own layer, so the map can fade it as you zoom in, under the snow)
  glow(h, size, z, y, p, out, x) {
    const mask = rangeMask(z, x, y, size)
    if (!mask) return
    for (let i = 0; i < size * size; i++) {
      if (!mask[i] || h[i] <= 0) continue
      const t = Math.min(1, Math.max(0, (h[i] - GLOW_FROM) / (GLOW_FULL - GLOW_FROM)))
      set(out, i, GLOW_RGB, Math.round(mask[i] * (GLOW_LOW + (GLOW_HIGH - GLOW_LOW) * t)))
    }
  },
  // White above the snowline (fading in across the line, whitest 600 m above it; nothing where the grid
  // says no snow). Heights unsmoothed: the edges follow the ground.
  snow(h, size, z, y, p, out, x) {
    const g = snowGrid
    if (!g) return
    const lons = new Float64Array(size)
    for (let c = 0; c < size; c++) lons[c] = ((x + (c + 0.5) / size) / 2 ** z) * 360 - 180
    for (let r = 0; r < size; r++) {
      const lat = rowLat(z, y, r + 0.5, size)
      for (let c = 0; c < size; c++) {
        const i = r * size + c
        if (h[i] <= 0) continue
        const line = lineAt(g, lons[c], lat)
        const d = h[i] - line
        if (line >= g.no_snow - 400 || d < -SNOW_EDGE) continue
        const a = Math.min(1, (d + SNOW_EDGE) / (2 * SNOW_EDGE)) * 0.94
        const t = Math.min(1, Math.max(0, d / 600))
        set(out, i, [0, 1, 2].map((k) => Math.round(SNOW_LOW[k] + (SNOW_HIGH[k] - SNOW_LOW[k]) * t)), Math.round(a * 255))
      }
    }
  },
  // Slope angle in classes, whatever the aspect; from the same lightly smoothed heights as the filter
  slopes(h, size, z, y, p, out) {
    gradient(blur(h, size, 1), size, z, y, (i, slope) => {
      if (slope < SLOPE_CLASSES[0].from || h[i] <= 0) return
      const c = SLOPE_CLASSES.find((k) => slope < k.to) ?? SLOPE_CLASSES[SLOPE_CLASSES.length - 1]
      set(out, i, c.color)
    })
  },
  // Slopes between `s` and `S` degrees, facing one of `a` (empty = any), between elevations `e` and `x`
  // (each optional), painted in their aspect's colour. `m=flat`: gentle ground in one colour, aspect
  // ignored. Slope and aspect come from lightly smoothed heights (less speckle); the elevation test
  // uses the real heights. Set by hand now; later filled from the forecast ("where today's problems are").
  filter(h, size, z, y, p, out) {
    const want = new Set((p.get('a') || '').split(',').filter(Boolean))
    const minSlope = Number(p.get('s') || 0)
    const maxSlope = p.get('S') ? Number(p.get('S')) : 91
    const minElev = p.get('e') ? Number(p.get('e')) : null
    const maxElev = p.get('x') ? Number(p.get('x')) : null
    const flat = p.get('m') === 'flat'
    gradient(blur(h, size, 1), size, z, y, (i, slope, aspect) => {
      if (slope < minSlope || slope >= maxSlope) return
      if (minElev != null && h[i] < minElev) return
      if (maxElev != null && h[i] > maxElev) return
      if (h[i] <= 0) return // sea
      if (flat) { set(out, i, FLAT_RGB); return }
      if (slope < NO_ASPECT_BELOW) return
      const a = ASPECTS[Math.round(aspect / 45) % 8]
      if (want.size && !want.has(a.name)) return
      set(out, i, a.color)
    })
  },
}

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
export const AVY_COLORS = { release: [214, 48, 49], possible: [240, 140, 120], runout: [70, 140, 230] }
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
  // the part of the parent tile under this one, each cell repeated f times
  const { size } = T, part = size / f, ox = (x % f) * part, oy = (y % f) * part
  const C = { size, slope: new Float32Array(size * size), runSect: new Uint8Array(size * size), runTop: new Float32Array(size * size) }
  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      const s = (oy + Math.floor(r / f)) * size + ox + Math.floor(c / f), o = r * size + c
      C.slope[o] = T.slope[s]; C.runSect[o] = T.runSect[s]; C.runTop[o] = T.runTop[s]
    }
  }
  cachePut(key, C)
  return C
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
  return inWorker(raw, size, cell)
}

// Two workers, created on first use; a job goes to the one with fewer waiting, answers matched by id
const WORKERS = 2
const workers = []
let jobs = 0
const pending = new Map()
function inWorker(raw, size, cell) {
  if (!workers.length) {
    for (let k = 0; k < WORKERS; k++) {
      const w = new Worker(new URL('./avy.worker.js', import.meta.url), { type: 'module' })
      w.waiting = 0
      w.onmessage = (e) => { w.waiting--; pending.get(e.data.id)?.(e.data.T); pending.delete(e.data.id) }
      workers.push(w)
    }
  }
  const w = workers.reduce((a, b) => (b.waiting < a.waiting ? b : a))
  const id = ++jobs
  return new Promise((resolve) => {
    pending.set(id, resolve)
    w.waiting++
    w.postMessage({ id, raw, size, cell }, [raw.buffer])
  })
}

// On the snow (author, 2026-12-30: "keep the avalanche terrain in the snow line"), when a snowline map is
// loaded: release ground above the line (less DANGER_BELOW_LINE, as the danger shading), and the runout
// below release tops that are, since a snow slope can run out onto bare ground.
function paintAvalanche(T, h, z, x, y) {
  const { size } = T
  const out = new Uint8ClampedArray(size * size * 4)
  const g = snowGrid, n = 2 ** z
  const lons = new Float64Array(size)
  for (let c = 0; c < size; c++) lons[c] = ((x + (c + 0.5) / size) / n) * 360 - 180
  for (let r = 0; r < size; r++) {
    const lat = rowLat(z, y, r + 0.5, size)
    for (let c = 0; c < size; c++) {
      const o = r * size + c
      const sl = T.slope[o]
      if (sl < AVY_POSSIBLE && !T.runSect[o]) continue
      const line = g ? lineAt(g, lons[c], lat) - DANGER_BELOW_LINE : -Infinity
      if (sl >= AVY_POSSIBLE) {
        if (h[o] < line) continue
        set(out, o, sl >= AVY_RELEASE ? AVY_COLORS.release : AVY_COLORS.possible, sl >= AVY_RELEASE ? 210 : 130)
      } else if (T.runTop[o] >= line) set(out, o, AVY_COLORS.runout, 170)
    }
  }
  return out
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
  gradient(blur(h, size, 1), size, z, y, (i, slope, aspect) => {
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

/**
 * Register the `rk-terrain://kind/z/x/y?params` protocol. `getDemTile(z, x, y)` returns
 * { width, height, data: Float32Array } (the contour plugin's shared, cached elevation tiles).
 */
let emptyTile = null // transparent PNG for tiles with no elevation data (open sea)
async function empty() {
  if (!emptyTile) {
    const c = new OffscreenCanvas(1, 1)
    c.getContext('2d') // a canvas needs a context before it can be encoded
    emptyTile = await (await c.convertToBlob({ type: 'image/png' })).arrayBuffer()
  }
  return { data: emptyTile.slice(0) }
}

export function registerTerrainProtocol(maplibregl, getDemTile) {
  maplibregl.addProtocol('rk-terrain', async (req, abort) => {
    const u = new URL(req.url.replace('rk-terrain://', 'http://x/'))
    const [kind, z, x, y] = u.pathname.split('/').filter(Boolean)
    if (kind === 'snow' && !snowGrid) return empty() // no snowline map (yet)
    if (kind === 'glow' && !(glowOn && glowRanges)) return empty() // no ranges (yet), or switched off
    if (kind === 'danger' && !dangerActive()) return empty() // signed out, or no forecast
    let terrain = null // avalanche terrain: the avalanche layer, and the danger shading's limits
    if (kind === 'avalanche' || (kind === 'danger' && Number(z) >= AVY_MIN_Z)) {
      terrain = await avyTerrain(getDemTile, Number(z), Number(x), Number(y), abort)
      if (!terrain) return empty()
    }
    let tile
    try {
      tile = await getDemTile(Number(z), Number(x), Number(y), abort)
    } catch (e) {
      if (abort.signal.aborted) throw e
      return empty() // Mapterhorn has no tile here (404 over open sea)
    }
    const size = tile.width
    if (kind === 'avalanche') {
      const canvas = new OffscreenCanvas(size, size)
      const px = paintAvalanche(terrain, tile.data, Number(z), Number(x), Number(y))
      canvas.getContext('2d').putImageData(new ImageData(px, size, size), 0, 0)
      return { data: await (await canvas.convertToBlob({ type: 'image/png' })).arrayBuffer() }
    }
    const img = new ImageData(size, size)
    PAINTERS[kind](tile.data, size, Number(z), Number(y), u.searchParams, img.data, Number(x), terrain)
    const canvas = new OffscreenCanvas(size, size)
    canvas.getContext('2d').putImageData(img, 0, 0)
    const blob = await canvas.convertToBlob({ type: 'image/png' })
    return { data: await blob.arrayBuffer() }
  })
}

// Source and layer for one overlay. MapLibre zoom levels are one less than Leaflet's for the same view.
const OVERLAY_STYLE = {
  filter: { minzoom: 9, opacity: 0.6, resampling: 'linear' }, // smooth when zoomed past the elevation data
  slopes: { minzoom: 9, opacity: 0.5, resampling: 'linear' },
  avalanche: { minzoom: 11, opacity: 0.6, resampling: 'linear' }, // AVY_MIN_Z: coarser cells flatten the slopes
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
    minzoom: st.minzoom, maxzoom: DEM_MAX_Z, attribution: DEM_ATTRIBUTION,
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
