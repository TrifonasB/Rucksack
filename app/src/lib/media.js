// Media upload and viewing through the "media" server function and Cloudflare R2 (O-12).
// Files go straight from the phone to R2 with a one-time link; the database only records them.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { supabase } from './supabase.js'
import { mediaBlob, saveDraft } from './drafts.js'

async function call(body) {
  const { data, error } = await supabase.functions.invoke('media', { body })
  if (error) {
    let msg = error.message
    try { msg = (await error.context.json()).error || msg } catch { /* not JSON */ }
    throw new Error(msg)
  }
  return data
}

function put(url, blob, onProgress) {
  return new Promise((resolve, reject) => {
    const x = new XMLHttpRequest()
    x.open('PUT', url)
    if (blob.type) x.setRequestHeader('Content-Type', blob.type)
    x.upload.onprogress = (e) => e.lengthComputable && onProgress(e.loaded)
    x.onload = () => (x.status >= 200 && x.status < 300 ? resolve() : reject(new Error(`upload ${x.status}`)))
    x.onerror = () => reject(new Error('network'))
    x.send(blob)
  })
}

export const pendingMedia = (d) => (d.media || []).filter((m) => !m.uploaded)

// Uploads every file of a sent report that isn't up yet. Safe to call again after a failure:
// finished files are skipped. onProgress(fraction 0..1) covers all pending bytes.
export async function uploadMedia(d, onProgress = () => {}) {
  const todo = pendingMedia(d)
  const total = todo.reduce((s, m) => s + (m.bytes || 1), 0) || 1
  let done = 0
  for (const m of todo) {
    const blob = await mediaBlob(m.id)
    if (!blob) { m.uploaded = 'lost'; continue } // removed from the phone's storage
    const base = { observation_id: d.serverId, media_id: m.id, kind: m.kind, mime: blob.type || m.mime }
    const { url } = await call({ action: 'sign', ...base, bytes: blob.size })
    await put(url, blob, (n) => onProgress((done + n) / total))
    await call({ action: 'confirm', ...base, duration_s: m.duration ?? null })
    done += m.bytes || 1
    m.uploaded = true
    await saveDraft(d)
    onProgress(done / total)
  }
}

// Viewing links (valid 1 hour) for a report's files the current user may see.
export function mediaLinks(observationId) {
  return call({ action: 'view', observation_id: observationId })
}
