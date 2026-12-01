// Terrain overlays computed in the browser from Copernicus GLO-30 elevation tiles (O-24):
// slope angle, aspect, and terrain above a chosen elevation. Elevation comes from Mapterhorn's
// public Terrarium tiles (512 px WebP); for Greece the source is Copernicus GLO-30 (30 m).
// Each overlay is a MapLibre raster source whose tiles are painted on request through the
// `rk-terrain://` protocol, from the same cached elevation tiles the relief and contours use.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

export const DEM_URL = 'https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'
export const DEM_MAX_Z = 12 // 512 px tiles at z12 ≈ 15–20 m pixels in Greece; GLO-30 has no more detail
const EARTH = 40075016.686

export const DEM_ATTRIBUTION = 'Terrain: <a href="https://mapterhorn.com/attribution">Mapterhorn</a> · Copernicus GLO-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA'

// Slope classes (T-05: 27–30° amber; EAWS: steep from about 30°, very steep from about 40°)
export const SLOPE_CLASSES = [
  { min: 27, max: 30, color: [255, 224, 102], label: '27–30°' },
  { min: 30, max: 35, color: [255, 176, 0], label: '30–35°' },
  { min: 35, max: 40, color: [255, 106, 0], label: '35–40°' },
  { min: 40, max: 45, color: [224, 0, 42], label: '40–45°' },
  { min: 45, max: 91, color: [122, 31, 162], label: '> 45°' },
]

export const ASPECTS = [
  { name: 'N', color: [40, 90, 230] },
  { name: 'NE', color: [0, 190, 220] },
  { name: 'E', color: [40, 200, 90] },
  { name: 'SE', color: [170, 220, 40] },
  { name: 'S', color: [255, 220, 0] },
  { name: 'SW', color: [255, 140, 0] },
  { name: 'W', color: [230, 40, 40] },
  { name: 'NW', color: [200, 60, 200] },
]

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
// this the aspect flips back and forth along class edges and the overlay looks speckled.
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

const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]
const ASPECT_BLEND = 0.18 // share of each 45° class, at each edge, blended with the neighbour (≈8°)
const FLAT_FROM = 8, FLAT_TO = 12 // slope (°) over which flat ground fades in

// Painters: (heights, size, z, y, params, out RGBA)
const PAINTERS = {
  slope(h, size, z, y, _p, out) {
    gradient(h, size, z, y, (i, slope) => {
      const k = SLOPE_CLASSES.find((s) => slope >= s.min && slope < s.max)
      if (k) set(out, i, k.color)
    })
  },
  // Smoothed: heights blurred a little, colours blended across each class edge, and flat ground
  // (no meaningful aspect) fading in between FLAT_FROM and FLAT_TO degrees.
  aspect(h, size, z, y, _p, out) {
    gradient(blur(h, size, 2), size, z, y, (i, slope, aspect) => {
      if (slope < FLAT_FROM) return
      const p = aspect / 45
      const k = Math.round(p)
      const d = p - k // −0.5 … 0.5 within the class
      let rgb = ASPECTS[k % 8].color
      const edge = 0.5 - ASPECT_BLEND
      if (Math.abs(d) > edge) {
        const nb = ASPECTS[(k + Math.sign(d) + 8) % 8].color
        rgb = lerp(rgb, nb, (Math.abs(d) - edge) / (2 * ASPECT_BLEND)) // reaches 50/50 at the edge
      }
      const a = Math.min(1, (slope - FLAT_FROM) / (FLAT_TO - FLAT_FROM))
      set(out, i, rgb, Math.round(255 * a))
    })
  },
  // Terrain above the chosen elevation (the bulletin's band boundary)
  elev(h, size, _z, _y, p, out) {
    const min = Number(p.get('min'))
    for (let i = 0; i < size * size; i++) if (h[i] >= min) set(out, i, [60, 140, 255])
  },
  // Combined terrain filter: slopes at least `s` facing one of `a`, at or above `e` (optional).
  // Set by hand now; later filled from the forecast ("where today's problems are").
  filter(h, size, z, y, p, out) {
    const want = new Set((p.get('a') || '').split(',').filter(Boolean))
    const minSlope = Number(p.get('s'))
    const minElev = p.get('e') ? Number(p.get('e')) : null
    gradient(h, size, z, y, (i, slope, aspect, elev) => {
      if (slope < minSlope) return
      if (minElev != null && elev < minElev) return
      if (want.size && !want.has(ASPECTS[Math.round(aspect / 45) % 8].name)) return
      set(out, i, [230, 20, 60])
    })
  },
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
    let tile
    try {
      tile = await getDemTile(Number(z), Number(x), Number(y), abort)
    } catch (e) {
      if (abort.signal.aborted) throw e
      return empty() // Mapterhorn has no tile here (404 over open sea)
    }
    const size = tile.width
    const img = new ImageData(size, size)
    PAINTERS[kind](tile.data, size, Number(z), Number(y), u.searchParams, img.data)
    const canvas = new OffscreenCanvas(size, size)
    canvas.getContext('2d').putImageData(img, 0, 0)
    const blob = await canvas.convertToBlob({ type: 'image/png' })
    return { data: await blob.arrayBuffer() }
  })
}

// Source and layer for one overlay. MapLibre zoom levels are one less than Leaflet's for the same view.
const OVERLAY_STYLE = {
  slope: { minzoom: 9, opacity: 0.55 },
  aspect: { minzoom: 9, opacity: 0.45, resampling: 'linear' }, // smooth when zoomed past the elevation data
  elev: { minzoom: 7, opacity: 0.4 },
  filter: { minzoom: 9, opacity: 0.6 },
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
