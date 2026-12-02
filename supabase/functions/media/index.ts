// Rucksack — media function (O-12): one-time upload and viewing links for Cloudflare R2.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
//
// Deployed by hand: Supabase → Edge Functions → Deploy a new function → name "media" → paste this
// file → in the function's settings turn "Verify JWT" OFF (the app's publishable key is not a JWT;
// this code checks the user's login itself).
// Secrets (Edge Functions → Secrets): R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET.
// Supabase provides SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY itself; if the project's legacy keys
// are turned off, add the secret key (sb_secret_…) as RUCKSACK_SECRET_KEY.
//
// Actions (POST JSON, the user's login token in Authorization: Bearer …):
//   sign    {observation_id, media_id, kind, mime, bytes}  → {url}  PUT link, 1 hour, own reports only
//   confirm {observation_id, media_id, kind, mime, duration_s} → {ok} checks the file arrived, records it
//   view    {observation_id} → {items:[{id, kind, mime, duration_s, url}]}  GET links, 1 hour
//           owner and reviewers: everything; anyone else: published reports only, and no videos when
//           the observer rounded their public position (videos keep the phone's location data)
//   sweep   {} → {deleted, waiting}  reviewers, or the weekly job with the x-cleanup-token header: removes files whose report no longer exists
//           (deleted reports and accounts, privacy policy) at once, and uploads never confirmed after a day

import { createClient } from "npm:@supabase/supabase-js@2"
import { AwsClient } from "npm:aws4fetch@1.0.20"

const LIMITS: Record<string, { bytes: number; mime: string }> = {
  photo: { bytes: 15 * 1024 * 1024, mime: "image/" },
  video: { bytes: 200 * 1024 * 1024, mime: "video/" }, // 90 s (O-12); phones record 1080p, ~1.5 MB/s
  audio: { bytes: 20 * 1024 * 1024, mime: "audio/" }, // 3 min
}
const MAX_ITEMS = 20 // observations.media_count limit
const LINK_S = 3600
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

const env = (k: string) => Deno.env.get(k) ?? ""
const bucket = env("R2_BUCKET")
const r2Base = `https://${env("R2_ACCOUNT_ID")}.r2.cloudflarestorage.com/${bucket}`
const r2 = new AwsClient({
  accessKeyId: env("R2_ACCESS_KEY_ID"),
  secretAccessKey: env("R2_SECRET_ACCESS_KEY"),
  service: "s3",
  region: "auto",
})
const admin = createClient(env("SUPABASE_URL"), env("RUCKSACK_SECRET_KEY") || env("SUPABASE_SERVICE_ROLE_KEY"), {
  auth: { persistSession: false },
})

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
}
const reply = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...CORS, "Content-Type": "application/json" } })
class Fail extends Error {
  constructor(public status: number, msg: string) { super(msg) }
}

const keyOf = (obsId: string, mediaId: string) => `obs/${obsId}/${mediaId}`

async function presign(key: string, method: "GET" | "PUT") {
  const url = new URL(`${r2Base}/${key}`)
  url.searchParams.set("X-Amz-Expires", String(LINK_S))
  const signed = await r2.sign(new Request(url, { method }), { aws: { signQuery: true } })
  return signed.url
}

async function userOf(req: Request) {
  const token = (req.headers.get("Authorization") ?? "").replace(/^Bearer\s+/i, "")
  if (!token || token.startsWith("sb_")) return null // no login, just the app's key
  const { data } = await admin.auth.getUser(token)
  return data.user ?? null
}

async function isReviewer(uid: string) {
  const { data } = await admin.from("reviewers").select("user_id").eq("user_id", uid).maybeSingle()
  return !!data
}

async function ownObservation(uid: string, obsId: string) {
  if (!UUID.test(obsId)) throw new Fail(400, "bad observation_id")
  const { data, error } = await admin.from("observations").select("id, observer_id").eq("id", obsId).maybeSingle()
  if (error) throw new Fail(500, `database: ${error.message}`)
  if (!data || data.observer_id !== uid) throw new Fail(403, "not your report")
}

function checkItem(b: Record<string, unknown>) {
  const lim = LIMITS[String(b.kind)]
  if (!lim) throw new Fail(400, "bad kind")
  if (!UUID.test(String(b.media_id))) throw new Fail(400, "bad media_id")
  if (!String(b.mime ?? "").startsWith(lim.mime)) throw new Fail(400, "file type doesn't match kind")
  return lim
}

async function sign(uid: string, b: Record<string, unknown>) {
  await ownObservation(uid, String(b.observation_id))
  const lim = checkItem(b)
  if (Number(b.bytes) > lim.bytes) throw new Fail(413, `too large (max ${lim.bytes / 1048576} MB)`)
  const { count } = await admin.from("media").select("id", { count: "exact", head: true })
    .eq("observation_id", b.observation_id)
  if ((count ?? 0) >= MAX_ITEMS) throw new Fail(409, "too many files")
  return { url: await presign(keyOf(String(b.observation_id), String(b.media_id)), "PUT") }
}

async function confirm(uid: string, b: Record<string, unknown>) {
  await ownObservation(uid, String(b.observation_id))
  const lim = checkItem(b)
  const key = keyOf(String(b.observation_id), String(b.media_id))
  const head = await r2.fetch(`${r2Base}/${key}`, { method: "HEAD" })
  if (!head.ok) throw new Fail(404, "file not uploaded")
  const bytes = Number(head.headers.get("content-length") ?? 0)
  if (bytes > lim.bytes) {
    await r2.fetch(`${r2Base}/${key}`, { method: "DELETE" })
    throw new Fail(413, "too large")
  }
  const dur = Number(b.duration_s)
  const { error } = await admin.from("media").upsert({
    observation_id: b.observation_id, kind: b.kind, object_key: key, mime: String(b.mime).slice(0, 100),
    bytes, duration_s: Number.isFinite(dur) && dur > 0 ? dur : null,
  }, { onConflict: "object_key", ignoreDuplicates: true })
  if (error) throw new Fail(500, error.message)
  return { ok: true }
}

async function view(uid: string | null, b: Record<string, unknown>) {
  const obsId = String(b.observation_id)
  if (!UUID.test(obsId)) throw new Fail(400, "bad observation_id")
  const { data: obs, error: e0 } = await admin.from("observations").select("observer_id, status, blur_location")
    .eq("id", obsId).maybeSingle()
  if (e0) throw new Fail(500, `database: ${e0.message}`)
  if (!obs) throw new Fail(404, "no such report")
  const full = !!uid && (obs.observer_id === uid || await isReviewer(uid))
  if (!full && obs.status !== "published") throw new Fail(403, "not published")
  const { data: rows, error } = await admin.from("media").select("id, kind, mime, duration_s, object_key, created_at")
    .eq("observation_id", obsId).order("created_at")
  if (error) throw new Fail(500, error.message)
  const visible = (rows ?? []).filter((m) => full || !(m.kind === "video" && obs.blur_location))
  const items = await Promise.all(visible.map(async (m) => ({
    id: m.id, kind: m.kind, mime: m.mime, duration_s: m.duration_s, url: await presign(m.object_key, "GET"),
  })))
  return { items, hidden: (rows ?? []).length - visible.length }
}

// The weekly GitHub job (usage-watch.yml) calls sweep with a shared clean-up token instead of a login,
// in its own header (Supabase's gateway may rewrite Authorization and apikey for new-style keys).
// The token is the CLEANUP_TOKEN secret, here and in GitHub; at least 32 characters.
function isSystem(req: Request) {
  const k = env("CLEANUP_TOKEN")
  const token = req.headers.get("x-cleanup-token") ?? ""
  if (k.length < 32) return false
  if (!k || token.length !== k.length) return false
  let diff = 0
  for (let i = 0; i < k.length; i++) diff |= k.charCodeAt(i) ^ token.charCodeAt(i)
  return diff === 0
}

async function sweep(uid: string | null, system: boolean) {
  if (!system && !(uid && await isReviewer(uid))) throw new Fail(403, "reviewers only")
  const { data: rows, error } = await admin.from("media").select("object_key")
  if (error) throw new Fail(500, `database: ${error.message}`)
  const known = new Set((rows ?? []).map((r) => r.object_key))
  const dayAgo = Date.now() - 86400000
  // Files not recorded in the database: of a deleted report → remove now (privacy policy);
  // of an existing report → an upload that never finished, removed after a day.
  const orphans: { key: string; obs: string; mod: number }[] = []
  let token = ""
  do {
    const u = new URL(r2Base)
    u.searchParams.set("list-type", "2")
    u.searchParams.set("prefix", "obs/")
    if (token) u.searchParams.set("continuation-token", token)
    const xml = await (await r2.fetch(u)).text()
    for (const m of xml.matchAll(/<Contents>([\s\S]*?)<\/Contents>/g)) {
      const key = m[1].match(/<Key>(.*?)<\/Key>/)?.[1] ?? ""
      const mod = Date.parse(m[1].match(/<LastModified>(.*?)<\/LastModified>/)?.[1] ?? "")
      if (key && !known.has(key)) orphans.push({ key, obs: key.split("/")[1], mod })
    }
    token = /<IsTruncated>true<\/IsTruncated>/.test(xml) ? (xml.match(/<NextContinuationToken>(.*?)<\/NextContinuationToken>/)?.[1] ?? "") : ""
  } while (token)
  const ids = [...new Set(orphans.map((o) => o.obs))].filter((id) => UUID.test(id))
  const { data: alive, error: e2 } = ids.length
    ? await admin.from("observations").select("id").in("id", ids)
    : { data: [], error: null }
  if (e2) throw new Fail(500, `database: ${e2.message}`)
  const exists = new Set((alive ?? []).map((r) => r.id))
  let deleted = 0
  for (const o of orphans) {
    if (!exists.has(o.obs) || o.mod < dayAgo) {
      await r2.fetch(`${r2Base}/${o.key}`, { method: "DELETE" })
      deleted++
    }
  }
  return { deleted, waiting: orphans.length - deleted }
}

// Health check, safe to call by anyone: which code runs, which kind of key it has (never the key),
// whether the database and the bucket answer.
const VERSION = "2026-12-02.7"
async function ping() {
  const k = env("RUCKSACK_SECRET_KEY") || env("SUPABASE_SERVICE_ROLE_KEY")
  const keyKind = !k ? "none" : k.startsWith("sb_secret_") ? "secret key" : k.startsWith("sb_publishable_") ? "PUBLISHABLE key (wrong one)" : k.startsWith("eyJ") ? "legacy JWT key" : "unknown"
  const db = await admin.from("observations").select("id", { count: "exact", head: true })
  // R2 answers errors as XML with a <Code> and <Message>; neither contains the keys.
  const r2head = await r2.fetch(`${r2Base}?list-type=2&max-keys=1`).then(async (r) => {
    if (r.ok) return 200
    const x = await r.text()
    return `${r.status} ${x.match(/<Code>(.*?)<\/Code>/)?.[1] ?? ""}: ${x.match(/<Message>(.*?)<\/Message>/)?.[1] ?? ""}`
  }).catch((e) => String(e))
  return {
    version: VERSION, keyFrom: env("RUCKSACK_SECRET_KEY") ? "RUCKSACK_SECRET_KEY" : "SUPABASE_SERVICE_ROLE_KEY", keyKind,
    database: db.error ? `error: ${db.error.message}` : `ok, ${db.count} reports visible`,
    bucket: r2head === 200 ? "ok" : `status ${r2head}`,
    r2Missing: ["R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET"].filter((n) => !env(n)).join(", ") || "none",
    cleanupToken: env("CLEANUP_TOKEN").length >= 32 ? "set" : `missing or too short (${env("CLEANUP_TOKEN").length} chars)`,
    // Shapes only, never values: account ID is 32 hex characters, access key ID 32, secret 64
    r2Shapes: {
      accountId: /^[0-9a-f]{32}$/.test(env("R2_ACCOUNT_ID")) ? "ok" : `unexpected (${env("R2_ACCOUNT_ID").length} chars)`,
      accessKeyId: `${env("R2_ACCESS_KEY_ID").length} chars`, secretKey: `${env("R2_SECRET_ACCESS_KEY").length} chars`,
      bucket: env("R2_BUCKET") === "rucksack-media" ? "ok" : `unexpected (${env("R2_BUCKET").length} chars)`,
    },
  }
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS })
  if (req.method !== "POST") return reply({ error: "POST only" }, 405)
  try {
    const b = await req.json().catch(() => ({})) as Record<string, unknown>
    if (b.action === "ping") return reply(await ping())
    if (b.action === "sweep" && isSystem(req)) return reply(await sweep(null, true))
    const user = await userOf(req)
    if (b.action === "view") return reply(await view(user?.id ?? null, b))
    if (!user) throw new Fail(401, "sign in first")
    if (b.action === "sign") return reply(await sign(user.id, b))
    if (b.action === "confirm") return reply(await confirm(user.id, b))
    if (b.action === "sweep") return reply(await sweep(user.id, false))
    throw new Fail(400, "unknown action")
  } catch (e) {
    const status = e instanceof Fail ? e.status : 500
    return reply({ error: e instanceof Error ? e.message : String(e) }, status)
  }
})
