// Snow pits: the simple form mapped onto CAAML v6 snow-profile elements (O-18).
// Stored as JSON that mirrors CAAML v6 SnowProfile names, so it can be written out as CAAML XML
// (and read by AWSOME's Caamofile, D-37) without guessing.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

export const HARDNESS = ['F', '4F', '1F', 'P', 'K', 'I'] // hand hardness (FIERZ-2009)
export const MARKS = ['crust', 'ice', 'facets', 'wet'] // simple marks anyone recognises (O-07)
export const GRAINS = ['PP', 'DF', 'RG', 'FC', 'DH', 'SH', 'MF', 'IF', 'MFcr'] // main classes
export const WETNESS = ['D', 'M', 'W', 'V', 'S']

// Test result codes (standard notation)
export const ECT_CODES = ['ECTN', 'ECTP', 'ECTX', 'ECTV'] // no fracture, propagates, partial, very easy
export const CT_CODES = ['CTV', 'CTE', 'CTM', 'CTH', 'CTN']
export const RB_CODES = ['RB1', 'RB2', 'RB3', 'RB4', 'RB5', 'RB6', 'RB7']
export const PST_END = ['End', 'SF', 'Arr']
export const FRACTURE = ['SC', 'SP', 'RP', 'PC', 'BRK'] // fracture character

export function newLayer() {
  return { thickness: null, hardness: null, marks: [], grain: null, grainSize: null, wetness: null, density: null }
}

export function newTest(type) {
  return { type, code: null, taps: null, depth: null, fracture: null, cut: null, column: null }
}

// Standard notation, e.g. "ECTP 11 @40cm↓", "CTM 15 SP @35cm", "PST 30/100 End @45cm"
export function testLabel(t) {
  if (!t.code && t.type !== 'PST') return t.type
  const at = t.depth != null ? ` @${t.depth}cm↓` : ''
  if (t.type === 'PST') return `PST ${t.cut ?? '?'}/${t.column ?? '?'} ${t.code ?? ''}${at}`.trim()
  const taps = t.taps != null && !['ECTN', 'CTN', 'ECTV', 'CTV'].includes(t.code) ? ` ${t.taps}` : ''
  const fr = t.fracture ? ` ${t.fracture}` : ''
  return `${t.code}${taps}${fr}${at}`
}

// Layers are entered from the surface down; CAAML counts depthTop from the surface too.
export function toCaaml(pit, { observedAt, lat, lon, elevation, slope, aspect }) {
  let depth = 0
  const layers = pit.layers.filter((l) => l.thickness > 0).map((l) => {
    const layer = {
      depthTop: depth,
      thickness: l.thickness,
      hardness: l.hardness,
      grainFormPrimary: l.grain || markGrain(l),
      grainSize: l.grainSize != null ? { avg: l.grainSize } : undefined,
      wetness: l.wetness || (l.marks.includes('wet') ? 'W' : undefined),
      density: l.density ?? undefined,
      rucksackMarks: l.marks.length ? l.marks : undefined, // our simple marks, kept alongside
    }
    depth += l.thickness
    return layer
  })
  return {
    caamlVersion: '6.0.5',
    profileType: 'SnowProfile',
    timeRef: { recordTime: observedAt },
    locRef: { lat, lon, elevation, slopeAngle: slope, aspect },
    snowProfileResults: {
      measurementComponents: { uomLength: 'cm', uomTemp: 'degC', uomDensity: 'kgm-3' },
      profileDepth: pit.hs ?? depth,
      hS: pit.hs ?? undefined,
      stratProfile: { layers },
      tempProfile: pit.temps.length
        ? { obs: pit.temps.filter((x) => x.depth != null && x.t != null).map((x) => ({ depth: x.depth, snowTemp: x.t })) }
        : undefined,
      stbTests: pit.tests.filter((t) => t.code || t.type === 'PST').map((t) => ({
        type: { ECT: 'ExtColumnTest', CT: 'ComprTest', RB: 'RBlockTest', PST: 'PropSawTest' }[t.type],
        result: t.code,
        testScore: t.taps ?? undefined,
        fractureCharacter: t.fracture ?? undefined,
        cutLength: t.cut ?? undefined,
        columnLength: t.column ?? undefined,
        depthTop: t.depth ?? undefined,
        notation: testLabel(t),
      })),
    },
  }
}

// A simple mark implies a grain class only for ice; crust / facets stay as marks unless the
// observer chose a grain type in the detailed form.
function markGrain(l) {
  if (l.marks.includes('ice')) return 'IF'
  if (l.marks.includes('crust')) return 'MFcr'
  return undefined
}
