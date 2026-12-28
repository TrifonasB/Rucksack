// The report mode the observer works in: 'simple' (the essentials: hardness and tests for a pit) or
// 'expert' (the full scientific record: grain types, sizes, densities, temperatures, weather and
// the rest). The observer picks it in the report form; the app remembers the last choice on this
// phone and opens every new report in it. Each draft keeps its own mode (draft.detailed).
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { ref } from 'vue'

const KEY = 'rucksack-report-mode'

function stored() {
  try { return localStorage.getItem(KEY) === 'expert' ? 'expert' : 'simple' } catch { return 'simple' }
}

export const reportMode = ref(stored())

export function setReportMode(m) {
  reportMode.value = m === 'expert' ? 'expert' : 'simple'
  try { localStorage.setItem(KEY, reportMode.value) } catch { /* private mode: remembered for this visit only */ }
}
