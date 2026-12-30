// What a snow profile says beyond its raw layers, for the printed report (O-38):
// the structural instability count ("yellow flags", "lemons") at each layer boundary, and the
// snow water equivalent. Works on the stored layer JSON (pit.js toCaaml): top-down, depthTop from
// the surface, hardness as hand-hardness text, grain size { avg, avgMax } in mm.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

// IACS grain classes: colour (Fierz et al. 2009) and symbol (closest Unicode to the IACS glyph)
export const GRAIN = {
  PP: { c: '#00ff00', s: '+' }, PPgp: { c: '#808080', s: '⋇' }, DF: { c: '#228b22', s: '⟋' }, RG: { c: '#ffb6c1', s: '●' },
  FC: { c: '#add8e6', s: '□' }, DH: { c: '#0000ff', s: '∧' }, SH: { c: '#ff00ff', s: '∨' }, MF: { c: '#ff0000', s: '○' },
  MFcr: { c: '#ff0000', s: '⊖' }, IF: { c: '#00ffff', s: '▬' }, MM: { c: '#ffd700', s: '⊚' },
}
// Layers without a grain type: the simple marks (O-07) stand in for one
const MARK_GRAIN = { ice: 'IF', crust: 'MFcr', facets: 'FC' }
export const grainOf = (l) => l.grainFormPrimary || (l.rucksackMarks || []).map((m) => MARK_GRAIN[m]).find(Boolean) || null
// The class a subclass code belongs to (FCxr → FC), or null for an unknown code
export const grainBase = (g) => (g && !GRAIN[g] ? (GRAIN[g.slice(0, 2)] ? g.slice(0, 2) : null) : g)

// Hand hardness index F=1 … I=6 (Schweizer & Jamieson 2007, section 3). In-between steps such as
// "4F-1F" score half way (2.5). A trailing + or − moves a third of a step: the paper allows
// intermediate values but does not fix this one; a third is our choice.
const HARD = { F: 1, '4F': 2, '1F': 3, P: 4, K: 5, I: 6 }
export function hardnessIndex(h) {
  if (!h) return null
  const s = String(h).trim()
  const mod = /[+]$/.test(s) ? 1 / 3 : /[^-]-$/.test(s) ? -1 / 3 : 0
  const parts = s.replace(/[+-]$/, '').split('-').map((p) => HARD[p]).filter((v) => v != null)
  if (!parts.length) return null
  return parts.reduce((a, b) => a + b, 0) / parts.length + mod
}

const PERSISTENT = /^(FC|DH|SH)/ // surface hoar, depth hoar, faceted crystals and their subclasses

// Critical ranges, Schweizer & Jamieson 2007, Cold Regions Sci. Technol. 47, 50–59, Table 3
// (the six layer variables; the rutschblock score, the seventh, is not part of a profile's layers).
export const FLAG_RULES = [
  ['dE', (x) => x.dE >= 0.75], // difference in grain size across the interface (mm)
  ['E', (x) => x.E >= 1.25], // failure layer grain size (mm)
  ['dR', (x) => x.dR >= 1.7], // difference in hardness index
  ['R', (x) => x.R <= 1.3], // failure layer hardness index
  ['persistent', (x) => x.persistent], // failure layer grain type, primary or secondary
  ['depth', (x) => x.depth >= 18 && x.depth <= 94], // failure layer depth (cm)
]
// Unweighted sum of the six: 5–6 mostly unstable structure, 4 transitional (ibid., section 4.1)
export const flagLevel = (n) => (n >= 5 ? 'critical' : n === 4 ? 'transitional' : 'ok')

// Crusts (MFcr, IF) without a grain size count as 1 mm (Jamieson & Schweizer 2005)
const size = (l) => l.grainSize?.avg ?? (/^(MFcr|IF)/.test(l.grainFormPrimary || '') ? 1 : null)

// One result per boundary between two layers. The failure layer is the softer of the two; with equal
// hardness the one with larger grains; otherwise the lower one (ibid., section 3). A boundary is
// scored only when both layers have hardness and grain size and the failure layer a grain type, so
// quick-form pits (hardness only) get no count rather than a misleadingly low one.
export function yellowFlags(layers) {
  const ls = [...layers].sort((a, b) => (a.depthTop ?? 0) - (b.depthTop ?? 0))
  const out = []
  for (let i = 0; i + 1 < ls.length; i++) {
    const up = ls[i], lo = ls[i + 1]
    const Ru = hardnessIndex(up.hardness), Rl = hardnessIndex(lo.hardness)
    const Eu = size(up), El = size(lo)
    if (Ru == null || Rl == null || Eu == null || El == null) continue
    const fl = Ru < Rl ? up : Rl < Ru ? lo : Eu > El ? up : lo
    if (!fl.grainFormPrimary) continue
    const x = {
      dE: Math.abs(Eu - El),
      E: size(fl),
      dR: Math.abs(Ru - Rl),
      R: hardnessIndex(fl.hardness),
      persistent: [fl.grainFormPrimary, fl.grainFormSecondary].some((g) => g && PERSISTENT.test(g)),
      depth: lo.depthTop ?? 0,
    }
    const flags = FLAG_RULES.filter(([, test]) => test(x)).map(([k]) => k)
    out.push({ depth: x.depth, failure: fl, upper: up, lower: lo, flags, count: flags.length })
  }
  return out
}

// The highest count among the boundaries where this layer is the failure layer
export function flagsByLayer(layers) {
  const m = new Map()
  for (const b of yellowFlags(layers)) {
    if (!m.has(b.failure) || m.get(b.failure).count < b.count) m.set(b.failure, b)
  }
  return m
}

// Snow water equivalent (mm = kg/m²) and mean density, only when every layer has a density
export function waterEquivalent(layers) {
  if (!layers.length || layers.some((l) => l.density == null || !l.thickness)) return null
  const swe = layers.reduce((s, l) => s + l.density * l.thickness / 100, 0)
  const h = layers.reduce((s, l) => s + l.thickness, 0)
  return { swe: Math.round(swe), density: Math.round(swe / (h / 100)) }
}
