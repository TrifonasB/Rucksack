// Drafts live on the phone until they are sent (O-03, O-12).
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { get, set, del, keys, createStore } from 'idb-keyval'
import { reportModeFor } from './mode.js'

const draftStore = createStore('rucksack-drafts', 'drafts')
const blobStore = createStore('rucksack-media', 'blobs')

export function newDraft() {
  const now = new Date().toISOString()
  return {
    id: crypto.randomUUID(),
    createdAt: now,
    observedAt: now,
    location: null, // { lat, lon, accuracy, source: 'gps' | 'map' }
    report: 'conditions', // 'conditions' | 'pit' (O-21)
    detailed: reportModeFor('conditions') === 'expert', // simple or expert mode (O-22), as last chosen for Observations (O-43)
    weather: {}, // { sky, precip, precipIntensity, wind, windDir, airTemp }
    avalanches: [], // [{ count, size, type, moisture, trigger, remote, aspects, elevation, when, people }] (lib/report.js)
    noAvalanches: null, // true = looked and saw none (O-33)
    assessment: {}, // expert opinion { danger, problems, stability }, verified observers only (O-34)
    penetration: {}, // { foot_cm, ski_cm }
    // hs: the total snow depth; deep: over 2 m, not measured (O-41). The pit's depth is the layers' sum (O-43).
    pit: { hs: null, deep: false, layers: [], tests: [], temps: [] },
    media: [], // [{ id, kind: 'photo'|'video'|'audio', mime, bytes, name }]
    signs: [], // 'none' alone = looked and saw none (O-33)
    newSnowCm: null,
    snowlineM: null, // where the snow on the ground starts, metres (migration 0020)
    surface: [],
    windTransport: null,
    notes: '',
    siteName: null, // the place name, for both reports (O-43)
    blur: false,
    auto: {}, // { elevation_m, slope_deg, aspect_deg } computed from the DEM (O-15)
    override: {}, // values the observer corrected
    status: 'draft', // 'draft' | 'submitted'
    submittedAt: null,
    // Kept by "Save for later" or "Send" (author, 2026-12-31: "just browsing the app shouldn't create
    // drafts"). Until then the report is still saved as you go, so a closed app loses nothing, but it
    // stays out of the drafts list unless something was entered (hasContent).
    kept: false,
  }
}

const filled = (o) => Object.entries(o || {}).some(([k, v]) => k !== 'fromForecast' && v != null && v !== '' && !(Array.isArray(v) && !v.length))
/** Whether the observer entered anything: what the app fills in itself (the GPS position, the terrain,
 *  the forecast's weather, the report type and mode) does not count. */
export function hasContent(d) {
  const w = d.weather || {}
  const own = Object.entries(w).some(([k, v]) => k !== 'fromForecast' && v != null && v !== '' && !(w.fromForecast || []).includes(k))
  const p = d.pit || {}
  return own || d.avalanches?.length > 0 || d.noAvalanches != null || filled(d.assessment) || filled(d.penetration)
    || p.hs != null || p.deep || p.layers?.length > 0 || p.tests?.length > 0 || p.temps?.length > 0
    || d.media?.length > 0 || d.signs?.length > 0 || d.newSnowCm != null || d.snowlineM != null || d.surface?.length > 0
    || d.windTransport != null || !!d.notes?.trim() || !!d.siteName || filled(d.override)
    || d.location?.source === 'map'
}

export async function saveDraft(d) {
  // Store a plain copy (Vue proxies can't be cloned into IndexedDB).
  await set(d.id, JSON.parse(JSON.stringify(d)), draftStore)
}

export async function loadDraft(id) {
  return (await get(id, draftStore)) || null
}

// The drafts list: kept reports, and unsaved ones with something entered (the app was closed before
// "Save for later"). Reports opened and left empty are removed here, also those from before `kept`
// (every tap on New report made one).
export async function listDrafts() {
  const ids = await keys(draftStore)
  const all = (await Promise.all(ids.map((id) => get(id, draftStore)))).filter(Boolean)
  const empty = all.filter((d) => d.status !== 'submitted' && d.kept !== true && !hasContent(d))
  await Promise.all(empty.map(deleteDraft))
  return all.filter((d) => !empty.includes(d)).sort((a, b) => b.createdAt.localeCompare(a.createdAt))
}

export async function deleteDraft(d) {
  await Promise.all((d.media || []).map((m) => del(m.id, blobStore)))
  await del(d.id, draftStore)
}

export async function addMedia(d, kind, blob, name, duration = null) {
  const id = crypto.randomUUID()
  await set(id, blob, blobStore)
  d.media.push({ id, kind, mime: blob.type, bytes: blob.size, name: name || kind, duration })
  await saveDraft(d)
}

export async function removeMedia(d, mediaId) {
  await del(mediaId, blobStore)
  d.media = d.media.filter((m) => m.id !== mediaId)
  await saveDraft(d)
}

export function mediaBlob(mediaId) {
  return get(mediaId, blobStore)
}
