// Signs of instability from the stability tests (docs/sources/instability-thresholds.md, "Proposed
// rules for the app"). Each fracture gets a level, and the drawings mark it at its depth, with no
// text (the published report marks, it does not declare):
//   2  a sign: ECTV; ECTP ≤ 22 taps; CT sudden (SC, SP) at ≤ 20 taps; PST End with the cut under half
//      the column; RB1–RB3
//   1  a weaker sign: ECTP 23–30; ECTN ≤ 10; CT sudden at 21–30 taps; CT ≤ 20 taps with no fracture
//      character; PST End with the cut at half the column or more (or lengths not given)
//   0  no sign: ECTN > 10; CT RP, PC or BRK; PST SF or Arr, or a column too short; RB4–RB6;
//      an ECT fracture less than 10 cm deep (Techel et al. 2020 put these in the "good" class)
// Sources: Techel et al. 2020 and Winkler & Schweizer 2008 (ECT); van Herwijnen & Jamieson 2004 and
// Winkler & Schweizer 2008 (CT); Gauthier 2007 via Ross & Jamieson 2012 (PST); Schweizer & Jamieson
// 2007, 2010 (RB). Tests that did not fracture (ECTX, CTN, RB7) have no depth and no mark.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

const TYPES = { ExtColumnTest: 'ECT', ComprTest: 'CT', RBlockTest: 'RB', PropSawTest: 'PST' }
const CT_TAPS = { CTV: 0, CTE: 10, CTM: 20, CTH: 30 } // the highest tap count of each class

// One fracture, as the form stores it (pit.tests and their `more`) or as the report stores it (CAAML stbTests)
export function testSign(x) {
  const type = TYPES[x.type] || x.type
  const code = x.code
  const taps = x.taps ?? null
  const depth = x.depth ?? x.depthTop ?? null
  if (!code) return 0
  switch (type) {
    case 'ECT':
      if (depth != null && depth < 10) return 0
      if (code === 'ECTV') return 2
      if (code === 'ECTP') return taps == null || taps <= 22 ? 2 : 1
      if (code === 'ECTN') return taps != null && taps <= 10 ? 1 : 0
      return 0
    case 'CT': {
      if (code === 'CTN') return 0
      const n = taps ?? CT_TAPS[code]
      if (n == null) return 0
      const fr = x.fracture ?? x.fractureCharacter
      if (fr === 'SC' || fr === 'SP') return n <= 20 ? 2 : 1
      if (!fr && n <= 20) return 1
      return 0
    }
    case 'RB':
      return ['RB1', 'RB2', 'RB3'].includes(code) ? 2 : 0
    case 'PST': {
      if (code !== 'End') return 0
      const cut = x.cut ?? x.cutLength, col = x.column ?? x.columnLength
      if (cut == null || !col) return 1
      if (col < Math.max(100, depth ?? 0)) return 0 // column too short for this depth: not a valid result
      return cut / col < 0.5 ? 2 : 1
    }
    default:
      return 0
  }
}

// The strongest sign at each fracture depth: Map depth → level
export function signsByDepth(results) {
  const out = new Map()
  for (const x of results) {
    const d = x.depth ?? x.depthTop
    if (d == null) continue
    out.set(d, Math.max(out.get(d) ?? 0, testSign(x)))
  }
  return out
}
