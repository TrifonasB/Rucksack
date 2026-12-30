// The mountain weather (migration 0018, model_weather): a range's hourly model weather at each model
// height, 14 days back to the end of the forecast, and the field rules (fieldRules.js) applied to it.
// The numbers are the model's own where it has them (trial/asg_mechanisms.py), so the page and the
// forecast read the weather the same way. Facts, not a danger verdict.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

export const PAST_DAYS = 10 // shown (author, 2026-12-30: "the past 10 days at least"); the row keeps 14
export const SNOW_CM = 30 // new-snow rule: about 30 cm raises the danger (ASG; the model's HN_CM)
export const SNOW12_CM = 50 // more than 50 cm within 12 hours is a serious sign (ASG; HN12_CM)
// Wind that can move snow: 7.7 m/s (the model's WIND_MS, Li & Pomeroy 1997). The row's wind is the free
// wind at the height (wind_src), what ridges and open slopes get, since 2026-12-30: the 10 m wind over
// the models' smoothed ground read a fifth of it and never reached this
export const DRIFT_KMH = 28
export const DRIFT_HOURS = 3 // hours of it after a snowfall that load the slopes downwind (WIND_HOURS)
export const DRIFT_SNOW_CM = 10 // the wind rule: even 10 cm of snow can build deep drifts
export const LOAD_DAYS = 3 // "during the snowfall or 1–3 days after"
export const WARM_RISE = 5 // °C over 3 days to a high above 0 °C: "a sharp rise" (the rule names no number)
const GAP_H = 3 // a snowfall goes on through dry spells this short
const MIN_FALL_CM = 1 // smaller ones are not listed

const athens = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Athens', year: 'numeric', month: '2-digit', day: '2-digit' })
export const athensDay = (d) => athens.format(d)

/** The row's hours at one height: [{ at: Date, ta, p, s, w, d, c, ahead }]; ahead: after the run. */
export function hoursOf(row, height) {
  const h = row?.heights?.[String(height)]
  if (!h) return []
  const t0 = new Date(row.start).getTime(), now = new Date(row.issued_at).getTime()
  return h.t.map((ta, i) => ({ at: new Date(t0 + i * 3600e3), ta, p: h.p[i], s: h.s[i] || 0, w: h.w[i], d: h.d[i], c: h.c[i],
    ahead: t0 + i * 3600e3 > now }))
}

// Where the wind came from, weighted by its speed (a mean of angles, so N stays N)
function windFrom(hours) {
  let u = 0, v = 0
  for (const x of hours) {
    if (x.w == null || x.d == null) continue
    u += x.w * Math.sin((x.d * Math.PI) / 180); v += x.w * Math.cos((x.d * Math.PI) / 180)
  }
  if (!u && !v) return null
  return (((Math.atan2(u, v) * 180) / Math.PI) + 360) % 360
}
const POINTS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
/** 0..359° -> N, NE, ... */
export const compass = (deg) => (deg == null ? null : POINTS[Math.round(deg / 45) % 8])
/** The slopes the wind loads: those facing away from it (downwind) */
export const lee = (deg) => (deg == null ? null : compass((deg + 180) % 360))

const sum = (a, f) => a.reduce((n, x) => n + (f(x) || 0), 0)
const max = (a, f) => a.reduce((n, x) => (f(x) != null && f(x) > n ? f(x) : n), -Infinity)
const min = (a, f) => a.reduce((n, x) => (f(x) != null && f(x) < n ? f(x) : n), Infinity)
const isSnow = (x) => x.s > 0.05
const isRain = (x) => x.p >= 0.1 && !x.s && x.ta > 1

/** One summary per Greek day, oldest first. */
export function daysOf(hours) {
  const by = new Map()
  for (const x of hours) {
    const k = athensDay(x.at)
    if (!by.has(k)) by.set(k, [])
    by.get(k).push(x)
  }
  return [...by.entries()].map(([day, hs]) => ({
    day, hours: hs,
    snow: sum(hs, (x) => x.s), snowH: hs.filter(isSnow).length,
    rain: sum(hs.filter(isRain), (x) => x.p), rainH: hs.filter(isRain).length,
    tMin: min(hs, (x) => x.ta), tMax: max(hs, (x) => x.ta),
    wind: Math.round(sum(hs, (x) => x.w) / hs.length), windMax: max(hs, (x) => x.w),
    windFrom: windFrom(hs.filter((x) => x.w >= DRIFT_KMH)) ?? windFrom(hs),
    driftH: hs.filter((x) => x.w >= DRIFT_KMH).length,
    cloud: Math.round(sum(hs, (x) => x.c) / hs.length),
    ahead: hs.some((x) => x.ahead), past: hs.some((x) => !x.ahead),
  }))
}

/** The snowfalls: snowing hours, through dry gaps of up to GAP_H hours, of MIN_FALL_CM or more. */
export function snowfalls(hours) {
  const out = []
  let cur = null, dry = 0
  hours.forEach((x, i) => {
    if (isSnow(x)) {
      if (!cur) cur = { from: i, to: i }
      cur.to = i; dry = 0
    } else if (cur && ++dry > GAP_H) { out.push(cur); cur = null }
  })
  if (cur) out.push(cur)
  return out.map(({ from, to }) => {
    const hs = hours.slice(from, to + 1)
    const snowing = hs.filter(isSnow)
    // the most in any 12 hours, for the 50 cm rule
    let most12 = 0
    for (let i = 0; i < hs.length; i++) most12 = Math.max(most12, sum(hs.slice(i, i + 12), (x) => x.s))
    // the wind during it and the LOAD_DAYS after it
    const after = hours.slice(to + 1, to + 1 + LOAD_DAYS * 24)
    const drift = [...hs, ...after].filter((x) => x.w >= DRIFT_KMH)
    return {
      start: hs[0].at, end: new Date(hs[hs.length - 1].at.getTime() + 3600e3),
      hours: snowing.length, cm: sum(hs, (x) => x.s), most12,
      tMin: min(hs, (x) => x.ta), tMax: max(hs, (x) => x.ta),
      wind: Math.round(sum(hs, (x) => x.w) / hs.length), windMax: max(hs, (x) => x.w),
      windFrom: windFrom(hs.filter((x) => x.w >= DRIFT_KMH)) ?? windFrom(hs),
      driftH: drift.length, driftFrom: windFrom(drift),
      ahead: hs.some((x) => x.ahead), past: hs.some((x) => !x.ahead),
    }
  }).filter((f) => f.cm >= MIN_FALL_CM)
}

/**
 * The field rules applied to the weather at one height: [{ id, state, facts }], state 'reached' (the
 * rule's own number is met in the model weather), 'near' (part of it) or 'no'; facts: values for the
 * page's sentences. Only past hours, up to the run: what happened, not what may.
 */
export function applyRules(hours) {
  const past = hours.filter((x) => !x.ahead)
  if (!past.length) return []
  const end = past[past.length - 1].at.getTime()
  const since = (h) => past.filter((x) => x.at.getTime() > end - h * 3600e3)
  const falls = snowfalls(past)
  const last = falls[falls.length - 1] || null
  const out = []

  // New snow: 30 cm; more than 50 cm within 12 hours
  const d1 = sum(since(24), (x) => x.s), d3 = sum(since(72), (x) => x.s)
  let most12 = 0
  const h3 = since(72)
  for (let i = 0; i < h3.length; i++) most12 = Math.max(most12, sum(h3.slice(i, i + 12), (x) => x.s))
  out.push({ id: 'new-snow', state: most12 > SNOW12_CM || d3 >= SNOW_CM ? 'reached' : d3 >= SNOW_CM / 2 ? 'near' : 'no',
    facts: { d1, d3, most12, serious: most12 > SNOW12_CM, last } })

  // Wind: wind that can move snow during the last snowfall or the 3 days after, with at least 10 cm
  const recent = last && end - last.end.getTime() <= LOAD_DAYS * 24 * 3600e3
  const loaded = recent && last.cm >= DRIFT_SNOW_CM && last.driftH >= DRIFT_HOURS
  out.push({ id: 'wind', state: loaded ? 'reached' : recent && last.driftH >= DRIFT_HOURS ? 'near' : 'no',
    facts: { snowCm: recent ? last.cm : 0, driftH: recent ? last.driftH : 0, from: recent ? compass(last.driftFrom) : null,
      lee: recent ? lee(last.driftFrom) : null, windMax: recent ? last.windMax : null } })

  // Warming and rain: rain after a snowfall, or the daily high rising above 0 °C after it
  const days = daysOf(past)
  const afterSnow = last ? past.filter((x) => x.at >= last.end) : []
  const rainAfter = afterSnow.filter(isRain)
  const highs = days.slice(-4).map((d) => d.tMax)
  const rise = highs.length > 1 ? highs[highs.length - 1] - Math.min(...highs.slice(0, -1)) : 0
  const thawAfter = afterSnow.some((x) => x.ta > 0)
  // "a sharp rise": the rule names no number; 5 °C in 3 days to above freezing is used, and shown
  const sharp = rise >= WARM_RISE && highs[highs.length - 1] > 0
  out.push({ id: 'warming', state: last && (rainAfter.length || (thawAfter && sharp)) ? 'reached' : thawAfter || sharp ? 'near' : 'no',
    facts: { rainH: rainAfter.length, rain: sum(rainAfter, (x) => x.p), rise, high: highs[highs.length - 1], from: highs[0], thaw: thawAfter } })

  // Snow on an ice crust (field experience): a thaw or rain, a frost after it, then new snow on top
  // (the surface before the snowfall: the hours since the snowfall before it)
  let crust = null
  falls.forEach((f, k) => {
    const prevEnd = k ? falls[k - 1].end : past[0].at
    const before = past.filter((x) => x.at >= prevEnd && x.at < f.start)
    const wetIdx = before.map((x, i) => (isRain(x) || x.ta > 1 ? i : -1)).filter((i) => i >= 0).pop()
    if (wetIdx == null) return
    const frost = before.slice(wetIdx + 1).some((x) => x.ta < -1)
    if (frost && f.cm >= 5) crust = { wet: before[wetIdx].at, fall: f, cmSince: sum(past.filter((x) => x.at >= f.end), (x) => x.s) }
  })
  out.push({ id: 'crust', state: crust ? 'reached' : 'no', facts: crust || {} })

  // Ice and falls (field experience): thaw or rain, then frost, and no new snow over it since
  const lastWet = past.map((x, i) => (isRain(x) || x.ta > 1 ? i : -1)).filter((i) => i >= 0).pop()
  const ice = lastWet != null && past.slice(lastWet + 1).some((x) => x.ta < -1) && sum(past.slice(lastWet + 1), (x) => x.s) < 5
  out.push({ id: 'ice', state: ice ? 'reached' : 'no', facts: ice ? { wet: past[lastWet].at } : {} })

  // How long the danger lasts: new snow and drifts usually 1–3 days
  const daysSince = last ? (end - last.end.getTime()) / 864e5 : null
  out.push({ id: 'durations', state: daysSince != null && daysSince <= LOAD_DAYS ? 'reached' : 'no',
    facts: { daysSince, lastCm: last?.cm ?? 0 } })
  return out
}

/** Beaufort force of a wind in km/h (WMO scale, upper bounds). */
const BFT = [1, 5, 11, 19, 28, 38, 49, 61, 74, 88, 102, 117]
export const beaufort = (kmh) => (kmh == null ? null : (BFT.findIndex((b) => kmh <= b) + 1 || 13) - 1)

// ---------------------------------------------------------------- the season (migration 0019)
// Author, 2026-12-30: "are 10 days enough?" — not for weak layers and buried crusts, which last weeks.
// The season day by day (UTC days) and the weather events in it that can leave a layer in the snow,
// each followed to the snowfall that buried it. The thresholds are picks, named on the page:
export const EVENT_SNOW_CM = 10 // a snowfall worth listing: the wind rule's 10 cm
export const ON_GROUND_CM = 10 // snow fallen in the season before it: something for the event to act on
export const RAIN_MM = 2 // a day of rain on the snow
export const FREEZE_C = -2 // the low that freezes a wet surface into a crust
export const THAW_C = 2 // a high that wets the surface
// Near-surface facets: cold, clear, dry days (strong cooling at the surface, a steep temperature
// gradient in the top centimetres; Birkeland 1998). The numbers are picks, not from a source:
export const FACET_DAYS = 3, FACET_LO = -5, FACET_CLOUD = 40
export const HOAR_KMH = 15 // and calm: surface hoar can grow on clear, calm nights
export const STORM_KMH = 50 // strong wind, Beaufort 7 and above, in the free air at that height

/** The season at one height: [{ day: 'YYYY-MM-DD', s, r, lo, hi, w, wx, d, c, past }]. */
export function seasonOf(row, height) {
  const h = row?.season?.[String(height)]
  if (!h?.start) return []
  const t0 = Date.parse(`${h.start}T00:00:00Z`), runDay = row.issued_at.slice(0, 10)
  return h.s.map((s, i) => {
    const day = new Date(t0 + i * 864e5).toISOString().slice(0, 10)
    return { day, s, r: h.r[i], lo: h.lo[i], hi: h.hi[i], w: h.w[i], wx: h.wx[i], d: h.d[i], c: h.c[i], past: day <= runDay }
  })
}

// Runs of consecutive days that pass a test: [[first index, last index], ...]
function runs(days, test) {
  const out = []
  days.forEach((d, i) => {
    if (!test(d, i)) return
    const last = out[out.length - 1]
    if (last && last[1] === i - 1) last[1] = i
    else out.push([i, i])
  })
  return out
}

/**
 * The season's events, newest first: { kind, from, to, facts, buried }.
 * - 'snow': snowing days (1 cm or more) in a row, EVENT_SNOW_CM or more in all;
 * - 'storm': wind of STORM_KMH or more with EVENT_SNOW_CM of fresh snow to move (during it or the
 *   LOAD_DAYS before): wind slabs on the slopes downwind;
 * - 'crust': between two snowfalls, days of rain on the snow or thaws, then a frost: one crust (or a
 *   few close together) under the next snowfall;
 * - 'facets': FACET_DAYS or more cold, clear, dry days in a row; surface hoar too where calm.
 * Only once ON_GROUND_CM has fallen in the season (the model's snow as it fell; whether it still lay
 * there is the expected snowpack's to say). buried: the snowfall that covered a crust or facets,
 * { from, to, cm, since } (since: all the new snow on it to the run, before settling).
 */
export function seasonEvents(days) {
  const past = days.filter((d) => d.past)
  const before = past.map((_d, i) => sum(past.slice(0, i), (x) => x.s)) // snow fallen in the season before
  const out = []
  const span = ([a, b]) => past.slice(a, b + 1)
  const falls = runs(past, (d) => d.s >= 1).filter((r) => sum(span(r), (x) => x.s) >= EVENT_SNOW_CM)
  for (const r of falls) {
    const ds = span(r), top = ds.reduce((m, x) => ((x.wx ?? 0) > (m.wx ?? 0) ? x : m), ds[0])
    out.push({ kind: 'snow', r, facts: { cm: sum(ds, (x) => x.s), days: ds.length, windMax: top.wx, bft: beaufort(top.wx),
      from: compass(top.d), lee: lee(top.d) } })
  }
  for (const r of runs(past, (d) => d.wx >= STORM_KMH)) {
    const fresh = sum(past.slice(Math.max(0, r[0] - LOAD_DAYS), r[1] + 1), (x) => x.s)
    if (fresh < EVENT_SNOW_CM) continue
    const ds = span(r), top = ds.reduce((m, x) => (x.wx > m.wx ? x : m), ds[0])
    out.push({ kind: 'storm', r, facts: { windMax: top.wx, bft: beaufort(top.wx), from: compass(top.d), lee: lee(top.d), fresh } })
  }
  // the dry spells between snowfalls (and after the last one), where a surface can turn into a layer
  const gaps = falls.map((r, k) => [r[1] + 1, (falls[k + 1]?.[0] ?? past.length) - 1]).filter(([a, b]) => a <= b)
  if (falls.length && falls[0][0] > 0) gaps.unshift([0, falls[0][0] - 1])
  const coverOf = (b) => {
    const k = falls.findIndex((r) => r[0] > b)
    return k < 0 ? null : { from: past[falls[k][0]].day, to: past[falls[k][1]].day, cm: sum(span(falls[k]), (x) => x.s),
      since: sum(past.slice(b + 1), (x) => x.s) }
  }
  for (const [a, b] of gaps) {
    const idx = []
    for (let i = a; i <= b; i++) if (before[i] >= ON_GROUND_CM) idx.push(i)
    if (!idx.length) continue
    const frostAfter = (i) => past.slice(i, i + 3).some((x) => x.lo != null && x.lo <= FREEZE_C)
    const wet = idx.filter((i) => (past[i].r >= RAIN_MM || past[i].hi >= THAW_C) && frostAfter(i))
    if (wet.length) {
      const rain = wet.filter((i) => past[i].r >= RAIN_MM)
      out.push({ kind: 'crust', r: [wet[0], wet[wet.length - 1]], facts: { rainDays: rain.length, mm: sum(rain.map((i) => past[i]), (x) => x.r),
        thawDays: wet.length - rain.length, high: Math.max(...wet.map((i) => past[i].hi)) }, buried: coverOf(b) })
    }
    const cold = runs(idx.map((i) => past[i]), (d) => d.s < 1 && d.c != null && d.c <= FACET_CLOUD && d.lo != null && d.lo <= FACET_LO)
    for (const [x, y] of cold) {
      if (y - x + 1 < FACET_DAYS) continue
      const ds = idx.slice(x, y + 1).map((i) => past[i])
      out.push({ kind: 'facets', r: [idx[x], idx[y]], facts: { days: ds.length, low: Math.min(...ds.map((d) => d.lo)),
        calm: ds.filter((d) => d.w != null && d.w <= HOAR_KMH).length }, buried: coverOf(b) })
    }
  }
  return out.map((e) => ({ ...e, from: past[e.r[0]].day, to: past[e.r[1]].day }))
    .sort((a, b) => (a.to < b.to ? 1 : a.to > b.to ? -1 : a.kind === 'snow' ? 1 : -1))
}
