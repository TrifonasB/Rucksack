// Avalanche terrain from a 3×3 block of elevation tiles (overlays.js `avalanche`, and the danger
// shading's limits). Pure: run in a worker (avy.worker.js) so the map does not stall, ~0.6 s for a
// rugged tile. See overlays.js for what it draws and why.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

export const AVY_ALPHA = 24 // degrees: the reach angle ("Fahrböschung"; Lied & Bakkehøi 1980)
export const AVY_RELEASE = 30, AVY_POSSIBLE = 25 // degrees
export const RUN_MAX_M = 3000

// Box blur of the heights (separable, radius r, edges clamped)
export function blur(h, size, r) {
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

/** raw: the block's heights (3·size square, -1e4 where there is no tile); cell: metres per pixel.
 *  Returns the centre tile's { size, slope, runSect, runTop }. */
export function terrainFromBlock(raw, size, cell) {
  const S = 3 * size
  const H = blur(raw, S, 1)
  // Slope and aspect sector (Horn), on the whole block but its outer row
  const slope = new Float32Array(S * S)
  const sect = new Uint8Array(S * S)
  for (let r = 1; r < S - 1; r++) {
    for (let c = 1; c < S - 1; c++) {
      const i = r * S + c
      const a = H[i - S - 1], b = H[i - S], cc = H[i - S + 1], d = H[i - 1], f = H[i + 1], g = H[i + S - 1], hh = H[i + S], ii = H[i + S + 1]
      if (a < -1e3 || ii < -1e3 || cc < -1e3 || g < -1e3) continue
      const dx = ((cc + 2 * f + ii) - (a + 2 * d + g)) / (8 * cell), dy = ((a + 2 * b + cc) - (g + 2 * hh + ii)) / (8 * cell)
      slope[i] = (Math.atan(Math.hypot(dx, dy)) * 180) / Math.PI
      let asp = (Math.atan2(-dx, -dy) * 180) / Math.PI
      if (asp < 0) asp += 360
      sect[i] = 1 << (Math.round(asp / 90) % 4)
    }
  }
  // Runout paths, from release tops within reach of the centre tile
  const run = new Uint8Array(S * S) // aspect bits of the tops reaching it
  const runTop = new Float32Array(S * S)
  const tanA = Math.tan((AVY_ALPHA * Math.PI) / 180)
  const reach = Math.min(size, Math.ceil(RUN_MAX_M / cell))
  const N8 = [-S - 1, -S, -S + 1, -1, 1, S - 1, S, S + 1]
  const D8 = [Math.SQRT2, 1, Math.SQRT2, 1, 1, Math.SQRT2, 1, Math.SQRT2]
  const maxSteps = Math.ceil((RUN_MAX_M / cell) * 1.5)
  for (let r = Math.max(1, size - reach); r < Math.min(S - 1, 2 * size + reach); r++) {
    for (let c = Math.max(1, size - reach); c < Math.min(S - 1, 2 * size + reach); c++) {
      const s = r * S + c
      if (slope[s] < AVY_RELEASE) continue
      // a top: no higher neighbour is itself release ground
      let top = true
      for (const o of N8) if (H[s + o] > H[s] && slope[s + o] >= AVY_RELEASE) { top = false; break }
      if (!top) continue
      const h0 = H[s]
      let p = s, L = 0
      for (let k = 0; k < maxSteps; k++) {
        let q = -1, hq = H[p], dq = 1
        for (let j = 0; j < 8; j++) { const n = p + N8[j]; if (H[n] < hq) { hq = H[n]; q = n; dq = D8[j] } }
        if (q < 0) break // a hollow
        const pr = Math.floor(q / S), pc = q % S
        if (pr < 1 || pr >= S - 1 || pc < 1 || pc >= S - 1) break
        L += dq * cell
        p = q
        if ((h0 - H[p]) / L < tanA || L > RUN_MAX_M) break
        if (slope[p] < AVY_POSSIBLE) { run[p] |= sect[s]; if (h0 > runTop[p]) runTop[p] = h0 }
      }
    }
  }
  // The centre tile, the runout widened by two pixels (a path is one pixel; a deposit is wider)
  const T = { size, slope: new Float32Array(size * size), runSect: new Uint8Array(size * size), runTop: new Float32Array(size * size) }
  const near = []
  for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) if (Math.abs(dx) + Math.abs(dy) <= 3) near.push(dy * S + dx)
  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      const i = (r + size) * S + c + size, o = r * size + c
      if (raw[i] <= 0) continue
      T.slope[o] = slope[i]
      if (slope[i] >= AVY_POSSIBLE) continue
      for (const d of near) {
        const n = i + d
        if (!run[n]) continue
        T.runSect[o] |= run[n]
        if (runTop[n] > T.runTop[o]) T.runTop[o] = runTop[n]
      }
    }
  }
  return T
}
