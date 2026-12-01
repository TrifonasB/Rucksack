// Terrain overlays computed in the browser from Copernicus GLO-30 elevation tiles (O-24):
// slope angle, aspect, and terrain above a chosen elevation. Elevation comes from Mapterhorn's
// public Terrarium tiles (512 px WebP); for Greece the source is Copernicus GLO-30 (30 m).
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import L from 'leaflet'

const DEM_URL = 'https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'
const DEM_MAX_Z = 12 // 512 px tiles at z12 ≈ 15–20 m pixels in Greece; GLO-30 has no more detail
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

const cache = new Map() // fetched DEM tiles: key -> Promise<Float32Array>

function demTile(z, x, y) {
  const key = `${z}/${x}/${y}`
  if (!cache.has(key)) {
    const p = fetch(DEM_URL.replace('{z}', z).replace('{x}', x).replace('{y}', y))
      .then((r) => { if (!r.ok) throw new Error(`DEM ${r.status}`); return r.blob() })
      .then((b) => createImageBitmap(b))
      .then((img) => {
        const c = new OffscreenCanvas(img.width, img.height)
        const ctx = c.getContext('2d', { willReadFrequently: true })
        ctx.drawImage(img, 0, 0)
        const px = ctx.getImageData(0, 0, img.width, img.height).data
        const n = img.width * img.height
        const h = new Float32Array(n)
        for (let i = 0; i < n; i++) h[i] = px[i * 4] * 256 + px[i * 4 + 1] + px[i * 4 + 2] / 256 - 32768
        return { h, size: img.width }
      })
    cache.set(key, p)
    if (cache.size > 300) cache.delete(cache.keys().next().value)
    p.catch(() => cache.delete(key))
  }
  return cache.get(key)
}

// Latitude of a pixel row in a web-mercator tile
function rowLat(z, y, row, size) {
  const n = Math.PI - (2 * Math.PI * (y + row / size)) / 2 ** z
  return (180 / Math.PI) * Math.atan(Math.sinh(n))
}

/**
 * A Leaflet layer whose 512 px tiles are painted from the DEM tile at the same position.
 * paint(h, size, z, y, out) fills `out` (RGBA) from heights `h`.
 */
function demLayer(paint, opts = {}) {
  const Layer = L.GridLayer.extend({
    createTile(coords, done) {
      const canvas = document.createElement('canvas')
      canvas.width = canvas.height = 512
      // A 512 px tile at map zoom z covers the same ground as a 512 px DEM tile at z - 1.
      let z = coords.z - 1
      let { x, y } = coords
      let scale = 1
      while (z > DEM_MAX_Z) { z -= 1; x = Math.floor(x / 2); y = Math.floor(y / 2); scale *= 2 }
      demTile(z, x, y).then(({ h, size }) => {
        const ctx = canvas.getContext('2d')
        const img = ctx.createImageData(size, size)
        paint(h, size, z, y, img.data)
        if (scale === 1) {
          ctx.putImageData(img, 0, 0)
        } else {
          // Over-zoomed: draw the matching part of the coarser tile, enlarged.
          const tmp = new OffscreenCanvas(size, size)
          tmp.getContext('2d').putImageData(img, 0, 0)
          const sub = size / scale
          const sx = (coords.x - x * scale) * sub
          const sy = (coords.y - y * scale) * sub
          ctx.imageSmoothingEnabled = false
          ctx.drawImage(tmp, sx, sy, sub, sub, 0, 0, 512, 512)
        }
        done(null, canvas)
      }).catch((e) => done(e, canvas))
      return canvas
    },
  })
  return new Layer({ tileSize: 512, minZoom: opts.minZoom ?? 9, maxZoom: 18, opacity: opts.opacity ?? 0.55,
    attribution: DEM_ATTRIBUTION, className: 'terrain-overlay', zIndex: 300 })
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

export function slopeLayer() {
  return demLayer((h, size, z, y, out) => {
    gradient(h, size, z, y, (i, slope) => {
      const k = SLOPE_CLASSES.find((s) => slope >= s.min && slope < s.max)
      if (!k) return
      out[i * 4] = k.color[0]; out[i * 4 + 1] = k.color[1]; out[i * 4 + 2] = k.color[2]; out[i * 4 + 3] = 255
    })
  }, { minZoom: 10, opacity: 0.55 })
}

export function aspectLayer() {
  return demLayer((h, size, z, y, out) => {
    gradient(h, size, z, y, (i, slope, aspect) => {
      if (slope < 10) return // flat ground has no meaningful aspect
      const k = ASPECTS[Math.round(aspect / 45) % 8]
      out[i * 4] = k.color[0]; out[i * 4 + 1] = k.color[1]; out[i * 4 + 2] = k.color[2]; out[i * 4 + 3] = 255
    })
  }, { minZoom: 10, opacity: 0.45 })
}

// Combined terrain filter (O-24): slopes at least `minSlope` facing one of `aspects`, at or above
// `minElev` (null = any). Set by hand now; later filled from the forecast ("where today's problems are").
export function filterLayer({ aspects, minSlope, minElev }) {
  const want = new Set(aspects)
  return demLayer((h, size, z, y, out) => {
    gradient(h, size, z, y, (i, slope, aspect, elev) => {
      if (slope < minSlope) return
      if (minElev != null && elev < minElev) return
      if (want.size && !want.has(ASPECTS[Math.round(aspect / 45) % 8].name)) return
      out[i * 4] = 230; out[i * 4 + 1] = 20; out[i * 4 + 2] = 60; out[i * 4 + 3] = 255
    })
  }, { minZoom: 10, opacity: 0.6 })
}

// Terrain above the chosen elevation, shaded blue (the bulletin's band boundary, O-24)
export function elevationLayer(threshold) {
  return demLayer((h, size, z, y, out) => {
    for (let i = 0; i < size * size; i++) {
      if (h[i] < threshold) continue
      out[i * 4] = 60; out[i * 4 + 1] = 140; out[i * 4 + 2] = 255; out[i * 4 + 3] = 255
    }
  }, { minZoom: 8, opacity: 0.4 })
}
