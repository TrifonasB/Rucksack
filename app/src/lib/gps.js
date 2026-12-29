// The report's GPS position (O-21), on its own so it does not depend on the map being shown (the
// time-and-place box opens closed). A quick rough fix first (network or cached, accepted only if
// nothing better came), then high-accuracy fixes, each kept if it is more accurate than the last.
// Stops at ±15 m, after 90 s, or when the observer sets the position on the map.
// state: idle | waiting | fix | denied | error
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { ref } from 'vue'

// When the app opens: if the browser has not asked about location yet, ask now, so the question
// comes up once at the start and not in the middle of a report. A browser asks only once: after
// "block" (or with location off for the browser in the phone's settings) the page gets a refusal at
// once and cannot ask again; then only the settings can change it (see gpsHelp in the report).
export async function askLocationOnce() {
  if (!('geolocation' in navigator)) return
  try {
    const p = await navigator.permissions?.query({ name: 'geolocation' })
    if (p && p.state !== 'prompt') return
  } catch { /* no Permissions API (older Safari): ask anyway, a granted or blocked browser shows nothing */ }
  navigator.geolocation.getCurrentPosition(() => {}, () => {}, { enableHighAccuracy: false, maximumAge: 600000, timeout: 20000 })
}

// Calls back when location becomes allowed (the observer changed the setting while the report is open)
export async function onLocationAllowed(cb) {
  try {
    const p = await navigator.permissions?.query({ name: 'geolocation' })
    if (p) p.onchange = () => { if (p.state === 'granted') cb() }
  } catch { /* no Permissions API: the "try again" button does it */ }
}

// Which steps to show for allowing location again
export const phoneKind = () => (/iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
  ? 'ios' : /Android/.test(navigator.userAgent) ? 'android' : 'other')

export function gpsTracker(draft, onFix) {
  const state = ref('idle')
  // Why it failed, as the phone says it: the browser's permission state and the error code and
  // message, shown in the report so a blocked site can be told from a blocked browser
  const why = ref('')
  let watchId = null
  let timer = null

  function fix(p) {
    const { latitude: lat, longitude: lon, accuracy } = p.coords
    const cur = draft.location
    if (cur && cur.source !== 'gps') return // set on the map meanwhile: the observer's choice stands
    if (!cur || accuracy < (cur.accuracy ?? Infinity)) {
      draft.location = { lat, lon, accuracy: Math.round(accuracy), source: 'gps' }
      onFix?.()
    }
    state.value = 'fix'
    if (accuracy <= 15) stop()
  }
  async function fail(e) {
    if (state.value === 'fix') return
    state.value = e?.code === 1 ? 'denied' : 'error'
    let perm = '?'
    try { perm = (await navigator.permissions?.query({ name: 'geolocation' }))?.state ?? '?' } catch { /* no Permissions API */ }
    why.value = `permission: ${perm} · error ${e?.code ?? '?'}${e?.message ? `: ${e.message}` : ''}`
  }

  function start() {
    stop()
    if (!('geolocation' in navigator)) { state.value = 'error'; why.value = 'no geolocation in this browser'; return }
    state.value = 'waiting'
    why.value = ''
    navigator.geolocation.getCurrentPosition(fix, () => {}, { enableHighAccuracy: false, maximumAge: 120000, timeout: 15000 })
    watchId = navigator.geolocation.watchPosition(fix, fail, { enableHighAccuracy: true, maximumAge: 0, timeout: 30000 })
    timer = setTimeout(() => { stop(); if (state.value === 'waiting') state.value = 'error' }, 90000)
  }
  function stop() {
    clearTimeout(timer)
    if (watchId != null) { navigator.geolocation.clearWatch(watchId); watchId = null }
  }
  return { state, why, start, stop }
}
