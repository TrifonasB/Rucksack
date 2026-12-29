// The report's GPS position (O-21), on its own so it does not depend on the map being shown (the
// time-and-place box opens closed). A quick rough fix first (network or cached, accepted only if
// nothing better came), then high-accuracy fixes, each kept if it is more accurate than the last.
// Stops at ±15 m, after 90 s, or when the observer sets the position on the map.
// state: idle | waiting | fix | denied | error
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { ref } from 'vue'

export function gpsTracker(draft, onFix) {
  const state = ref('idle')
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
  function fail(e) {
    if (state.value === 'fix') return
    state.value = e?.code === 1 ? 'denied' : 'error'
  }

  function start() {
    stop()
    if (!('geolocation' in navigator)) { state.value = 'error'; return }
    state.value = 'waiting'
    navigator.geolocation.getCurrentPosition(fix, () => {}, { enableHighAccuracy: false, maximumAge: 120000, timeout: 15000 })
    watchId = navigator.geolocation.watchPosition(fix, fail, { enableHighAccuracy: true, maximumAge: 0, timeout: 30000 })
    timer = setTimeout(() => { stop(); if (state.value === 'waiting') state.value = 'error' }, 90000)
  }
  function stop() {
    clearTimeout(timer)
    if (watchId != null) { navigator.geolocation.clearWatch(watchId); watchId = null }
  }
  return { state, start, stop }
}
