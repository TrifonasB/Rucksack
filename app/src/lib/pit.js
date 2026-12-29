// Snow pits: the simple form mapped onto CAAML v6 snow-profile elements (O-18).
// Stored as JSON that mirrors CAAML v6 SnowProfile names, so it can be written out as CAAML XML
// (and read by AWSOME's Caamofile, D-37) without guessing.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

export const HARDNESS = ['F', '4F', '1F', 'P', 'K', 'I'] // hand hardness (FIERZ-2009)
// The detailed form adds the in-between steps CAAML v6 allows (hardness "4F-1F" etc.)
export const HARDNESS_STEPS = ['F', 'F-4F', '4F', '4F-1F', '1F', '1F-P', 'P', 'P-K', 'K', 'K-I', 'I']
export const MARKS = ['crust', 'ice', 'facets', 'wet'] // simple marks anyone recognises (O-07)
export const GRAINS = ['PP', 'PPgp', 'DF', 'RG', 'FC', 'DH', 'SH', 'MF', 'MFcr', 'IF'] // main classes + graupel, crust
export const WETNESS = ['D', 'M', 'W', 'V', 'S']

// Test result codes (standard notation; Simenhois & Birkeland 2009, CAAML v6,
// docs/sources/report-form-benchmark.md section 5):
//   ECTV  fracture propagates across the column while isolating it (CAAML writes ECTPV)
//   ECTP  fracture starts on tap ## and crosses the column on ## or ##+1 (taps required)
//   ECTN  fracture starts on tap ## but does not cross the column (taps required)
//   ECTX  no fracture in 30 taps
export const ECT_CODES = ['ECTV', 'ECTP', 'ECTN', 'ECTX']
export const CT_CODES = ['CTV', 'CTE', 'CTM', 'CTH', 'CTN']
// Results that carry no tap count
export const NO_TAPS = ['ECTV', 'ECTX', 'CTV', 'CTN']
export const RB_CODES = ['RB1', 'RB2', 'RB3', 'RB4', 'RB5', 'RB6', 'RB7']
export const PST_END = ['End', 'SF', 'Arr']
export const FRACTURE = ['SC', 'SP', 'RP', 'PC', 'BRK'] // fracture character

export function newLayer() {
  return {
    thickness: null, hardness: null, marks: [], grain: null, grain2: null, grainSize: null, grainSizeMax: null,
    wetness: null, density: null,
  }
}

export function newTest(type) {
  return { type, code: null, taps: null, depth: null, fracture: null, cut: null, column: null, more: [] }
}

// One test column often fractures more than once (e.g. ECTN2@31, ECTN9@24, ECTN19@11). The first
// result sits on the test itself (older drafts have only that); further ones are in `more`.
export const NO_FAILURE = ['ECTX', 'CTN', 'RB7']
export function newFracture(t) {
  return { code: null, taps: null, depth: null, fracture: null, type: t.type }
}
export const canAddFracture = (t) => t.type !== 'PST' && !!t.code && !NO_FAILURE.includes(t.code)

// Every result of a test as a test of its own (as CAAML records them), with the test's number
// The form has no ECTV button: ECTP on tap 0 (propagated while the column was being isolated) is
// recorded as ECTV, the standard code (CAAML ECTPV).
const asEctv = (r) => (r.type === 'ECT' && r.code === 'ECTP' && r.taps === 0 ? { ...r, code: 'ECTV', taps: null } : r)
export function testResults(t) {
  if (!canAddFracture(t)) return [asEctv(t)] // a test that did not fracture has no further fractures
  return [t, ...(t.more || []).map((f) => ({ ...t, ...f, type: t.type, more: undefined }))].map(asEctv)
}

// Standard notation, e.g. "ECTP 11 @40cm↓", "CTM 15 SP @35cm", "PST 30/100 End @45cm"
export function testLabel(t) {
  if (!t.code && t.type !== 'PST') return t.type
  const at = t.depth != null ? ` @${t.depth}cm↓` : ''
  if (t.type === 'PST') return `PST ${t.cut ?? '?'}/${t.column ?? '?'} ${t.code ?? ''}${at}`.trim()
  const taps = t.taps != null && !NO_TAPS.includes(t.code) ? ` ${t.taps}` : ''
  const fr = t.fracture && t.type === 'CT' ? ` ${t.fracture}` : ''
  return `${t.code}${taps}${fr}${at}`
}

// Layers are entered from the surface down; CAAML counts depthTop from the surface too.
export function toCaaml(pit, { observedAt, lat, lon, elevation, slope, aspect, siteName }) {
  let depth = 0
  const layers = pit.layers.filter((l) => l.thickness > 0).map((l) => {
    const layer = {
      depthTop: depth,
      thickness: l.thickness,
      hardness: l.hardness,
      grainFormPrimary: l.grain || markGrain(l),
      grainFormSecondary: (l.grain && l.grain2 && l.grain2 !== l.grain && l.grain2) || undefined,
      grainSize: l.grainSize != null || l.grainSizeMax != null
        ? { avg: l.grainSize ?? l.grainSizeMax, avgMax: l.grainSizeMax ?? undefined } : undefined,
      wetness: l.wetness || (l.marks.includes('wet') ? 'W' : undefined),
      density: l.density ?? undefined,
      rucksackMarks: l.marks.length ? l.marks : undefined, // our simple marks, kept alongside
    }
    depth += l.thickness
    return layer
  })
  // Temperatures: all in pit.temps, each at its depth (entered inside the layers in expert mode).
  // A draft from the first column may still hold one per layer top (tempTop); a reading in
  // pit.temps at the same depth wins.
  const temps = new Map()
  let top = 0
  for (const l of pit.layers) {
    if (l.thickness > 0 && l.tempTop != null) temps.set(top, l.tempTop)
    top += l.thickness > 0 ? l.thickness : 0
  }
  for (const x of pit.temps || []) if (x.depth != null && x.t != null) temps.set(x.depth, x.t)
  const tempObs = [...temps].sort((a, b) => a[0] - b[0]).map(([d, v]) => ({ depth: d, snowTemp: v }))
  // HS is the total snow depth, measured (not over 2 m: not measured). The pit's depth is the sum of
  // the layers described (O-43); a pit with no layers yet reaches the snow depth.
  const hs = pit.deep ? undefined : (pit.hs ?? undefined)
  return {
    caamlVersion: '6.0.3', // the published XSD; XML export in caaml.js
    profileType: 'SnowProfile',
    timeRef: { recordTime: observedAt },
    // The report's place name (O-43); pit.siteName in drafts from before
    locRef: { name: (siteName ?? pit.siteName)?.trim() || undefined, lat, lon, elevation, slopeAngle: slope, aspect },
    snowProfileResults: {
      measurementComponents: { uomLength: 'cm', uomTemp: 'degC', uomDensity: 'kgm-3' },
      profileDepth: depth || hs,
      hS: hs,
      rucksackDeepSnow: pit.deep || undefined, // HS over 2 m, not measured
      stratProfile: { layers },
      tempProfile: tempObs.length ? { obs: tempObs } : undefined,
      stbTests: pit.tests.flatMap((t, i) => testResults(t).map((r) => ({ ...r, set: i + 1 })))
        .filter((t) => t.code || t.type === 'PST').map((t) => ({
        type: { ECT: 'ExtColumnTest', CT: 'ComprTest', RB: 'RBlockTest', PST: 'PropSawTest' }[t.type],
        set: t.set, // which test column: results of one column share it
        ...caamlScore(t),
        // Asked for CT only (2026-12-29): ECT's propagation result already says what matters, so an
        // older draft's ECT fracture character is not sent
        fractureCharacter: (t.type === 'CT' && t.fracture) || undefined,
        cutLength: t.cut ?? undefined,
        columnLength: t.column ?? undefined,
        depthTop: t.depth ?? undefined,
        code: t.code ?? undefined, // the code as entered, with taps kept apart
        taps: t.taps ?? undefined,
        notation: testLabel(t),
      })),
    },
  }
}

// Stored tests grouped by test column, numbered 1, 2, … in order, e.g. for "1. ECT: ECTN2@31, ECTN9@24".
// Tests stored before multi-fracture tests (no `set`) each count as a column of their own.
export function testSets(stbTests) {
  const groups = []
  const byKey = new Map()
  ;(stbTests || []).forEach((x, i) => {
    const key = x.set != null ? `s${x.set}` : `i${i}`
    if (!byKey.has(key)) {
      const type = { ExtColumnTest: 'ECT', ComprTest: 'CT', RBlockTest: 'RB', PropSawTest: 'PST' }[x.type] || ''
      const g = { n: groups.length + 1, type, results: [] }
      byKey.set(key, g)
      groups.push(g)
    }
    byKey.get(key).results.push(x)
  })
  return groups
}

// Compact notation of one result as on Lawis / avalanche.report sheets: "ECTN9@24", "CTM15 SP@35"
export function shortNotation(x) {
  return (x.notation || '').replace(/ @(\d+)cm↓/, '@$1').replace(/^(?!PST)([A-Z]+) (\d+)/, '$1$2')
}

// The CAAML v6 result of one test (CAAMLv6_SnowProfileIACS.xsd): a single testScore string or
// integer, or noFailure for a test that did not fracture (ECTX, CTN, RB7). ECTP / ECTN need their
// tap count; without it the score is left out rather than guessed.
export function caamlScore(t) {
  switch (t.type) {
    case 'ECT':
      if (t.code === 'ECTX') return { noFailure: true }
      if (t.code === 'ECTV') return { testScore: 'ECTPV' }
      return t.taps != null ? { testScore: `${t.code}${t.taps}` } : {}
    case 'CT':
      if (t.code === 'CTN') return { noFailure: true }
      if (t.code === 'CTV') return { testScore: 'CTV' }
      return { testScore: t.taps ?? t.code } // taps if known, else the class (CTE/CTM/CTH)
    case 'RB':
      return t.code === 'RB7' ? { noFailure: true } : { testScore: t.code }
    case 'PST':
      return t.code ? { fracturePropagation: t.code } : {}
    default:
      return {}
  }
}

// The hand hardness each grain type can have, as steps of HARDNESS_STEPS (0 = F … 10 = I). The
// hardness leads: the slider is never held back, and the grain types and marks a hardness rules out
// cannot be picked; one already picked is taken off when the hardness moves out of its range. So a
// layer cannot be 4F ice or I new snow. Wide on purpose: they rule out the impossible, not the
// unusual (wet grains and depth hoar span most of the scale).
//   new snow, graupel and decomposing F–P; surface hoar F–1F; rounds, facets, depth hoar F–K;
//   melt forms any; a melt-freeze crust 1F–I; ice P–I (a thin rain or sun crust can break); machine-made any.
// No standard gives these; they are set from Geldsetzer & Jamieson 2000 (over 5000 layers: new snow
// F− to P, facets to K−, crusts 1F to K+) and Fierz et al. 2009 (docs/sources/instability-thresholds.md).
export const GRAIN_HARDNESS = {
  PP: [0, 6], PPgp: [0, 6], DF: [0, 6], RG: [0, 8], FC: [0, 8], DH: [0, 8], SH: [0, 4],
  MF: [0, 10], MFcr: [4, 10], IF: [6, 10], MM: [0, 10],
}
// The simple marks the same way (wet has no range: wet snow can be any hardness)
const MARK_HARDNESS = { ice: [6, 10], crust: [4, 10], facets: [0, 8] }

// Whether a grain type or mark can go with a hardness (an unset hardness allows all)
const within = (r, h) => { const i = HARDNESS_STEPS.indexOf(h); return !r || i < 0 || (i >= r[0] && i <= r[1]) }
export const grainFits = (g, h) => within(GRAIN_HARDNESS[g], h)
export const markFits = (m, h) => within(MARK_HARDNESS[m], h)
// After the hardness changed: takes off the grain types and marks it rules out
export function fitTypes(l) {
  if (l.grain && !grainFits(l.grain, l.hardness)) { l.grain = null; l.grain2 = null }
  if (l.grain2 && !grainFits(l.grain2, l.hardness)) l.grain2 = null
  if (l.marks?.some((m) => !markFits(m, l.hardness))) l.marks = l.marks.filter((m) => markFits(m, l.hardness))
}

// Ice and crusts are hard: an ice layer is usually K–I, a melt-freeze crust 1F–K (a wet, rotting
// crust can soften). Kept for reports from before the form matched types to the hardness
// (GRAIN_HARDNESS): the report check still notes a soft one.
export function hardnessHint(l, hardIndex) {
  const hi = hardIndex(l.hardness)
  if (hi == null) return null
  const ice = l.grain === 'IF' || (!l.grain && (l.marks || []).includes('ice'))
  const crust = l.grain === 'MFcr' || (!l.grain && (l.marks || []).includes('crust'))
  if (ice && hi < 5) return 'hh_ice'
  if (crust && hi < 3) return 'hh_crust'
  return null
}

// A simple mark implies a grain class only for ice; crust / facets stay as marks unless the
// observer chose a grain type in the detailed form.
function markGrain(l) {
  if (l.marks.includes('ice')) return 'IF'
  if (l.marks.includes('crust')) return 'MFcr'
  return undefined
}
