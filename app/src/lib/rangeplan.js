// The range plan on the expected snowpack (author, 2026-12-30: "a 2d n facing outline of the range and
// give pins to the modelled areas"): the range's outline, north up, on its relief, with the ground each
// of the model points stands for. The model has no real slopes: each point is a 30° slope of one
// aspect at one height, on the summit's weather. So a point's ground is the range's ground of that
// aspect in that point's band (from halfway to the point below; the lowest from 400 m below its
// point), and its pin sits where most of that ground is close to the point's height.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { bandAt, slopeBands } from './danger.js'
import { getDemTile } from './mapbase.js'

const SIZE = 512 // elevation tile size
const MAX_PX = 720 // the plan's longer side, at most
const EARTH = 40075016.686
const LOW_BELOW = 400 // the low band starts this far below the low point
const NEAR = 150 // metres from a point's height that count as "its" ground for the pin
const CELL = 12 // pixels per cell when looking for the pin
const MIN_SLOPE = 10 // degrees: flatter ground has no meaningful aspect
export const PLAN_ASPECTS = ['N', 'E', 'S', 'W']

const worldX = (lon, z) => ((lon + 180) / 360) * 2 ** z * SIZE
const worldY = (lat, z) => {
  const s = Math.sin((lat * Math.PI) / 180)
  return (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * 2 ** z * SIZE
}
const latOf = (py, z) => (180 / Math.PI) * Math.atan(Math.sinh(Math.PI - (2 * Math.PI * py) / (2 ** z * SIZE)))

/**
 * Build a range's plan. feature: the range (GeoJSON); points: [{ band, aspect, height_m }] (a
 * model_profiles row's slopes, 2 or 3 heights). Returns { width, height, relief: ImageData, cls: Uint8Array (0 none, else
 * 1 + index in points), outline: [[x, y]...][], pins: [{ band, aspect, x, y }] } in plan pixels.
 */
export async function buildPlan(feature, points) {
  const g = feature.geometry
  const rings = (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).map((p) => p[0])
  const pts = rings.flat()
  const w = Math.min(...pts.map((p) => p[0])), e = Math.max(...pts.map((p) => p[0]))
  const s = Math.min(...pts.map((p) => p[1])), n = Math.max(...pts.map((p) => p[1]))
  // The largest zoom at which the plan fits, with a margin of 6% around the range
  let z = 12
  while (z > 6 && Math.max(worldX(e, z) - worldX(w, z), worldY(s, z) - worldY(n, z)) * 1.12 > MAX_PX) z--
  const mx = (worldX(e, z) - worldX(w, z)) * 0.06, my = (worldY(s, z) - worldY(n, z)) * 0.06
  const x0 = Math.floor(worldX(w, z) - mx), y0 = Math.floor(worldY(n, z) - my)
  const width = Math.ceil(worldX(e, z) + mx) - x0, height = Math.ceil(worldY(s, z) + my) - y0

  // The heights, from the tiles under the plan
  const h = new Float32Array(width * height)
  const tiles = []
  for (let ty = Math.floor(y0 / SIZE); ty <= Math.floor((y0 + height - 1) / SIZE); ty++) {
    for (let tx = Math.floor(x0 / SIZE); tx <= Math.floor((x0 + width - 1) / SIZE); tx++) tiles.push([tx, ty])
  }
  await Promise.all(tiles.map(async ([tx, ty]) => {
    const t = await getDemTile(z, tx, ty).catch(() => null)
    if (!t) return
    const k = t.width / SIZE // a lower-zoom fallback tile is still 512 wide over the same ground
    for (let r = 0; r < SIZE; r++) {
      const py = ty * SIZE + r - y0
      if (py < 0 || py >= height) continue
      for (let c = 0; c < SIZE; c++) {
        const px = tx * SIZE + c - x0
        if (px < 0 || px >= width) continue
        h[py * width + px] = t.data[Math.floor(r * k) * t.width + Math.floor(c * k)]
      }
    }
  }))

  // Inside the range: the outline drawn on a canvas
  const outline = rings.map((ring) => ring.map(([lon, lat]) => [worldX(lon, z) - x0, worldY(lat, z) - y0]))
  const mc = new OffscreenCanvas(width, height)
  const mg = mc.getContext('2d')
  mg.beginPath()
  for (const ring of outline) { ring.forEach(([x, y], j) => (j ? mg.lineTo(x, y) : mg.moveTo(x, y))); mg.closePath() }
  mg.fill()
  const inside = mg.getImageData(0, 0, width, height).data

  // Relief (dark, as the Relief map) and each pixel's model point
  const relief = new ImageData(width, height)
  const cls = new Uint8Array(width * height)
  const near = points.map(() => new Uint16Array(Math.ceil(width / CELL) * Math.ceil(height / CELL)))
  const all = points.map(() => new Uint16Array(near[0].length))
  const ncx = Math.ceil(width / CELL)
  const bands = slopeBands(points) // highest first, each from halfway to the point below
  const floor = (bands.at(-1)?.height ?? 0) - LOW_BELOW
  const az = (315 * Math.PI) / 180, zen = Math.PI / 4
  for (let r = 0; r < height; r++) {
    const cell = (EARTH * Math.cos((latOf(y0 + r + 0.5, z) * Math.PI) / 180)) / 2 ** z / SIZE
    const r0 = Math.max(r - 1, 0) * width, r1 = r * width, r2 = Math.min(r + 1, height - 1) * width
    for (let c = 0; c < width; c++) {
      const i = r1 + c
      const c0 = Math.max(c - 1, 0), c2 = Math.min(c + 1, width - 1)
      const dzdx = ((h[r0 + c2] + 2 * h[r1 + c2] + h[r2 + c2]) - (h[r0 + c0] + 2 * h[r1 + c0] + h[r2 + c0])) / (8 * cell)
      const dzdy = ((h[r0 + c0] + 2 * h[r0 + c] + h[r0 + c2]) - (h[r2 + c0] + 2 * h[r2 + c] + h[r2 + c2])) / (8 * cell)
      const slope = Math.atan(Math.hypot(dzdx, dzdy))
      let aspect = (Math.atan2(-dzdx, -dzdy) * 180) / Math.PI
      if (aspect < 0) aspect += 360
      const lit = Math.cos(zen) * Math.cos(slope) + Math.sin(zen) * Math.sin(slope) * Math.cos(az - (aspect * Math.PI) / 180)
      const t = Math.max(0, Math.min(1, (Math.cos(zen) - lit) * 1.6))
      const inR = inside[i * 4 + 3] > 127
      const base = h[i] <= 0 ? [11, 19, 27] : inR ? [70, 86, 100] : [36, 48, 59]
      const v = [0, 1, 2].map((k) => Math.round(base[k] * (1 - t * 0.7) + (inR ? 40 : 10) * (1 - t)))
      relief.data.set([v[0], v[1], v[2], 255], i * 4)
      if (!inR || h[i] <= 0 || (slope * 180) / Math.PI < MIN_SLOPE) continue
      if (h[i] < floor) continue
      const band = bandAt(bands, h[i])?.k
      if (!band) continue
      const sector = PLAN_ASPECTS[Math.round(aspect / 90) % 4]
      const k = points.findIndex((p) => p.band === band && p.aspect === sector)
      if (k < 0) continue
      cls[i] = k + 1
      const ci = Math.floor(r / CELL) * ncx + Math.floor(c / CELL)
      all[k][ci]++
      if (Math.abs(h[i] - points[k].height_m) <= NEAR) near[k][ci]++
    }
  }

  // Each point's pin: the cell with most of its ground near its height (else most of its ground)
  const pins = points.map((p, k) => {
    const pick = (a) => a.reduce((best, v, ci) => (v > a[best] ? ci : best), 0)
    let ci = pick(near[k])
    if (!near[k][ci]) ci = pick(all[k])
    if (!all[k][ci]) return null
    return { band: p.band, aspect: p.aspect, x: ((ci % ncx) + 0.5) * CELL, y: (Math.floor(ci / ncx) + 0.5) * CELL }
  }).filter(Boolean)
  return { width, height, relief, cls, outline, pins }
}
