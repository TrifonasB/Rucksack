// The report mode the observer works in: 'simple' (the essentials) or 'expert' (the full record).
// Remembered on this phone separately for each report (O-43): Observations and Snow profile each
// open in the mode last chosen for them, so a switch in one leaves the other as it was. A draft
// keeps its own mode (draft.detailed) and takes the remembered one of a tab when switched to it.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { ref } from 'vue'

const OLD_KEY = 'rucksack-report-mode' // one mode for both, before O-43: the start for each
const key = (kind) => `rucksack-report-mode-${kind === 'pit' ? 'pit' : 'conditions'}`

function stored(kind) {
  try {
    const v = localStorage.getItem(key(kind)) ?? localStorage.getItem(OLD_KEY)
    return v === 'expert' ? 'expert' : 'simple'
  } catch { return 'simple' }
}

const modes = ref({ conditions: stored('conditions'), pit: stored('pit') })

export const reportModeFor = (kind) => modes.value[kind === 'pit' ? 'pit' : 'conditions']

export function setReportMode(kind, m) {
  const k = kind === 'pit' ? 'pit' : 'conditions'
  modes.value = { ...modes.value, [k]: m === 'expert' ? 'expert' : 'simple' }
  try { localStorage.setItem(key(k), modes.value[k]) } catch { /* private mode: remembered for this visit only */ }
}
