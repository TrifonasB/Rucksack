// The terrain filter (O-24), computed in the browser from Copernicus GLO-30 elevation tiles: slopes of
// at least a chosen angle, facing chosen aspects, above a chosen elevation. It replaced separate slope,
// aspect and elevation layers on 2026-12-02 (see git history for those). Elevation comes from
// Mapterhorn's public Terrarium tiles (512 px WebP); for Greece the source is Copernicus GLO-30 (30 m).
// The filter is a MapLibre raster source whose tiles are painted on request through the
// `rk-terrain://` protocol, from the same cached elevation tiles the relief and contours use.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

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

// Box blur of the heights (separable, radius r, edges clamped). The 30 m model is noisy; without
// this the aspect flips back and forth along the filter's edges and it looks speckled.
function blur(h, size, r) {
  const tmp = new Float32Array(h.length)
  const out = new Float32Array(h.length)
  const n = 2 * r + 1
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let s = 0
      for (let k = -r; k <= r; k++) s += h[y * size + Math.min(Math.max(x + k, 0), size - 1)]
      tmp[y * size + x] = s / n
    }
  }
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let s = 0
      for (let k = -r; k <= r; k++) s += tmp[Math.min(Math.max(y + k, 0), size - 1) * size + x]
      out[y * size + x] = s / n
    }
  }
  return out
}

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
// edge; the snow is painted over it. Set by the main map (setGlowRanges); off with the highlight switch.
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
export const terrainPaintActive = () => !!snowGrid || (glowOn && !!glowRanges)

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
// its band's level (above or below the forecast's split height) in the EAWS colour, stronger on the
// aspects where that band's problems are, light elsewhere, white stripes when the level's confidence
// is low. Only on the snow when a snowline map is loaded (no snow, no avalanche danger). Translucent,
// over the snow. Set by the main map (setDangerRanges) for signed-in testers.
let dangerRanges = null
const DANGER_RGB = { 1: [204, 255, 102], 2: [255, 255, 0], 3: [255, 153, 0], 4: [255, 0, 0], 5: [139, 0, 0] } // danger.js DANGER_COLORS
const DANGER_ON = 0.55, DANGER_OFF = 0.22 // opacity on a problem aspect, and on the band's other ground
const DANGER_BELOW_LINE = 100 // metres below the snowline the danger still shows (patchy snow at the line)
const SECTOR = ['N', 'E', 'S', 'W'] // 90° sectors around each aspect
/** ranges: [{ geometry, bands }] (a forecasts row's bands), or null for none. */
export function setDangerRanges(ranges) {
  dangerRanges = ranges && ranges.map(({ geometry: g, bands }) => {
    const rings = (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).map((p) => p[0])
    const pts = rings.flat()
    const band = (b) => b?.danger && { danger: b.danger, low: b.confidence === 'low',
      aspects: new Set((b.problems || []).flatMap((q) => q.aspects || [])) }
    return { rings, split: bands.split_m ?? 1800, low: band(bands.low), high: band(bands.high),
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

// Painters: (heights, size, z, y, params, out RGBA, x)
const PAINTERS = {
  danger(h, size, z, y, p, out, x) {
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
    const stripe = Math.max(3, size / 64) // stripe width in pixels (low confidence)
    gradient(blur(h, size, 1), size, z, y, (i, slope, aspect) => {
      const cover = idx[i * 4 + 3]
      if (!cover || h[i] <= 0) return
      const r = hit[idx[i * 4] - 1]
      if (!r) return
      const b = h[i] >= r.split ? r.high : r.low
      if (!b) return
      const row = Math.floor(i / size), col = i % size
      if (g && h[i] < lineAt(g, lons[col], rowLat(z, y, row + 0.5, size)) - DANGER_BELOW_LINE) return
      const onProblem = slope >= NO_ASPECT_BELOW && b.aspects.has(SECTOR[Math.round(aspect / 90) % 4])
      let a = onProblem ? DANGER_ON : DANGER_OFF
      let rgb = DANGER_RGB[b.danger]
      if (b.low && Math.floor((x * size + col + y * size + row) / stripe) % 3 === 0) { rgb = [255, 255, 255]; a = Math.max(a, 0.45) }
      set(out, i, rgb, Math.round(a * cover))
    })
  },
  // The ranges' glow, then white above the snowline over it (fading in across the line, whitest 600 m
  // above it; nothing where the grid says no snow). Heights unsmoothed: the edges follow the ground.
  snow(h, size, z, y, p, out, x) {
    const g = snowGrid
    const mask = rangeMask(z, x, y, size)
    if (!g && !mask) return
    const lons = new Float64Array(size)
    for (let c = 0; c < size; c++) lons[c] = ((x + (c + 0.5) / size) / 2 ** z) * 360 - 180
    for (let r = 0; r < size; r++) {
      const lat = rowLat(z, y, r + 0.5, size)
      for (let c = 0; c < size; c++) {
        const i = r * size + c
        if (h[i] <= 0) continue
        // The glow (alpha 0..1)
        let ga = 0
        if (mask && mask[i]) {
          const t = Math.min(1, Math.max(0, (h[i] - GLOW_FROM) / (GLOW_FULL - GLOW_FROM)))
          ga = (mask[i] / 255) * (GLOW_LOW + (GLOW_HIGH - GLOW_LOW) * t)
        }
        // The snow (alpha 0..1)
        let sa = 0, srgb = SNOW_HIGH
        if (g) {
          const line = lineAt(g, lons[c], lat)
          const d = h[i] - line
          if (line < g.no_snow - 400 && d >= -SNOW_EDGE) {
            sa = Math.min(1, (d + SNOW_EDGE) / (2 * SNOW_EDGE)) * 0.94
            const t = Math.min(1, Math.max(0, d / 600))
            srgb = [0, 1, 2].map((k) => SNOW_LOW[k] + (SNOW_HIGH[k] - SNOW_LOW[k]) * t)
          }
        }
        if (!ga && !sa) continue
        // Snow over glow
        const a = sa + ga * (1 - sa)
        set(out, i, [0, 1, 2].map((k) => Math.round((srgb[k] * sa + GLOW_RGB[k] * ga * (1 - sa)) / a)), Math.round(a * 255))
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
    if (kind === 'snow' && !terrainPaintActive()) return empty() // no snowline map and no glow (yet)
    if (kind === 'danger' && !dangerActive()) return empty() // signed out, or no forecast
    let tile
    try {
      tile = await getDemTile(Number(z), Number(x), Number(y), abort)
    } catch (e) {
      if (abort.signal.aborted) throw e
      return empty() // Mapterhorn has no tile here (404 over open sea)
    }
    const size = tile.width
    const img = new ImageData(size, size)
    PAINTERS[kind](tile.data, size, Number(z), Number(y), u.searchParams, img.data, Number(x))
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
