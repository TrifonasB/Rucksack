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
    surface: [],
    windTransport: null,
    notes: '',
    siteName: null, // the place name, for both reports (O-43)
    blur: false,
    auto: {}, // { elevation_m, slope_deg, aspect_deg } computed from the DEM (O-15)
    override: {}, // values the observer corrected
    status: 'draft', // 'draft' | 'submitted'
    submittedAt: null,
  }
}

export async function saveDraft(d) {
  // Store a plain copy (Vue proxies can't be cloned into IndexedDB).
  await set(d.id, JSON.parse(JSON.stringify(d)), draftStore)
}

export async function loadDraft(id) {
  return (await get(id, draftStore)) || null
}

export async function listDrafts() {
  const ids = await keys(draftStore)
  const all = await Promise.all(ids.map((id) => get(id, draftStore)))
  return all.filter(Boolean).sort((a, b) => b.createdAt.localeCompare(a.createdAt))
}

export async function deleteDraft(d) {
  await Promise.all(d.media.map((m) => del(m.id, blobStore)))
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
