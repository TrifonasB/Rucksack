# Rucksack — test 7: wind slab (M4) with ridge-level wind sources.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Test 7 (method fixed 2026-12-03 in docs/model-testing.md, "Test 7 method", before any results).

Re-evaluates the M4 wind-slab rule of trial/asg_mechanisms.py with four wind sources:
  W0  10 m wind, own model (test 6 baseline), 7.7 m/s
  W1  10 m gusts, own model, 11.5 m/s
  W2  ICON-EU free-air wind at the slope's elevation (850-700 hPa, linear in height), 7.7 m/s  <- candidate
  W3  ICON-EU 700 hPa wind, 7.7 m/s
Snow amounts come from each setup's own model; slope-days with snow come from test 6's signals.json.
Only weather is used, so no SNOWPACK rerun is needed.

Usage:  .venv/Scripts/python trial/wind_slab.py [--out runs/asg/wind_slab.md]
"""

import argparse
import itertools
import json
import math
import os
import statistics
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

from asg_mechanisms import (ALL, BULLETINS, ELEVATIONS, LEE_HALF, MOUNTAINS, RAIN_T, RUN_DIR, SEASONS, SNOW_MM,
                            VARIANTS, WET_MM, WIND_HOURS, aspect_of, fetch, load_signals, season_of)
from vardousia_trial import API

UPPER = ("wind_speed_850hPa,wind_direction_850hPa,wind_speed_700hPa,wind_direction_700hPa,"
         "geopotential_height_850hPa,geopotential_height_700hPa")
SOURCES = {"W0": 7.7, "W1": 11.5, "W2": 7.7, "W3": 7.7}
SWEEP = (5.0, 7.7, 10.0, 12.5, 15.0)
AZI = {"N": 0.0, "NE": 45.0, "E": 90.0, "SE": 135.0, "S": 180.0, "SW": 225.0, "W": 270.0, "NW": 315.0}


def fetch_extra(mountain: str, season: int, model: str, hourly: str, tag: str) -> dict:
    """Like asg_mechanisms.fetch, for variables that don't depend on the point's elevation."""
    _p, lat, lon = MOUNTAINS[mountain]
    cache = os.path.join(RUN_DIR, "cache")
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, f"{mountain}_{season}_{model}_{tag}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    params = {"latitude": lat, "longitude": lon, "start_date": f"{season}-10-01", "end_date": f"{season + 1}-04-30",
              "hourly": hourly, "models": model, "timezone": "UTC", "wind_speed_unit": "ms"}
    for attempt in range(3):
        try:
            with urllib.request.urlopen(API + "?" + urllib.parse.urlencode(params), timeout=180) as resp:
                data = json.load(resp)
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(10)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, path)
    time.sleep(1)
    return data


def series(data: dict, key: str) -> dict:
    h = data["hourly"]
    return {datetime.fromisoformat(t): v for t, v in zip(h["time"], h[key])}


def free_air(up: dict, z: float) -> tuple[dict, dict]:
    """Wind speed and direction at height z, linear in height between 850 and 700 hPa (700 hPa above)."""
    s8, d8, s7, d7 = (series(up, k) for k in ("wind_speed_850hPa", "wind_direction_850hPa",
                                              "wind_speed_700hPa", "wind_direction_700hPa"))
    z8, z7 = series(up, "geopotential_height_850hPa"), series(up, "geopotential_height_700hPa")
    ws, wd = {}, {}
    for t in s7:
        if None in (s8.get(t), d8.get(t), s7.get(t), d7.get(t), z8.get(t), z7.get(t)):
            ws[t] = wd[t] = None
            continue
        f = min(1.0, max(0.0, (z - z8[t]) / (z7[t] - z8[t])))
        # interpolate the wind vector, so directions either side of north average correctly
        u = (1 - f) * s8[t] * math.sin(math.radians(d8[t])) + f * s7[t] * math.sin(math.radians(d7[t]))
        v = (1 - f) * s8[t] * math.cos(math.radians(d8[t])) + f * s7[t] * math.cos(math.radians(d7[t]))
        ws[t] = math.hypot(u, v)
        wd[t] = math.degrees(math.atan2(u, v)) % 360.0
    return ws, wd


def window(ta: dict, p: dict, ws: dict, wd: dict, when: datetime, thr: float) -> dict:
    """The M4 weather rule over the 72 h before `when`, with a given wind series and threshold."""
    hours = [when - timedelta(hours=k) for k in range(72, 0, -1)]
    snow, first = 0.0, None
    for t in hours:
        if ta.get(t) is None:
            continue
        pp = p.get(t) or 0.0
        if ta[t] < RAIN_T and pp > 0:
            snow += pp
            if first is None and pp >= WET_MM:
                first = t
    n, u, v, top = 0, 0.0, 0.0, 0.0
    if first is not None:
        for t in hours:
            if t < first or ws.get(t) is None:
                continue
            top = max(top, ws[t])
            if ws[t] >= thr and wd.get(t) is not None:
                n += 1
                u += math.sin(math.radians(wd[t]))
                v += math.cos(math.radians(wd[t]))
    lee = (math.degrees(math.atan2(u, v)) + 180.0) % 360.0 if n else None
    return {"snow": snow, "hours": n, "lee": lee, "top": top}


def fires(w: dict, azi: float) -> bool:
    return (w["snow"] >= SNOW_MM and w["hours"] >= WIND_HOURS and w["lee"] is not None
            and abs((azi - w["lee"] + 180.0) % 360.0 - 180.0) <= LEE_HALF)


def winds(mountain: str, season: int, model: str, z: int) -> dict:
    base = fetch(mountain, season, model, z)["hourly"]
    t = [datetime.fromisoformat(x) for x in base["time"]]
    ta, p = dict(zip(t, base["temperature_2m"])), dict(zip(t, base["precipitation"]))
    w0 = (dict(zip(t, base["wind_speed_10m"])), dict(zip(t, base["wind_direction_10m"])))
    gust = fetch_extra(mountain, season, model, "wind_gusts_10m", "gusts")
    w1 = (series(gust, "wind_gusts_10m"), w0[1])  # gusts have no direction: use the 10 m mean direction
    up = fetch_extra(mountain, season, "icon_eu", UPPER, "upper")
    w2 = free_air(up, float(z))
    w3 = (series(up, "wind_speed_700hPa"), series(up, "wind_direction_700hPa"))
    return {"ta": ta, "p": p, "W0": w0, "W1": w1, "W2": w2, "W3": w3}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(RUN_DIR, "wind_slab.md"))
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    sig = load_signals()
    m4_days = {day for _b, day, _m, exp in BULLETINS if "M4" in exp}

    # per (case, variant, slope, day): window results per source, and the W2 sweep
    rows = []  # (season, day, mountain, variant, sid, z, aspect, {src: window}, {thr: fired})
    for mountain, season, (name, model, *_r) in itertools.product(MOUNTAINS, SEASONS, VARIANTS):
        per_slope = sig.get((f"{mountain}-{season}", name))
        if not per_slope:
            continue
        wx = {z: winds(mountain, season, model, z) for z in ELEVATIONS}
        print(f"{mountain}-{season} {name}", flush=True)
        for sid, per_day in per_slope.items():
            z = int(sid[3:7])
            aspect = aspect_of(sid)
            w = wx[z]
            for day, s in per_day.items():
                if not s.get("snow"):
                    continue
                d = date.fromisoformat(day)
                when = datetime(d.year, d.month, d.day, 9)
                res = {src: window(w["ta"], w["p"], *w[src], when, thr) for src, thr in SOURCES.items()}
                sweep = {thr: fires(window(w["ta"], w["p"], *w["W2"], when, thr), AZI[aspect]) for thr in SWEEP}
                rows.append((season, day, mountain, name, sid, z, aspect, res, sweep))

    out = ["# Test 7: wind slab (M4) with ridge-level wind", "",
           "Method: docs/model-testing.md, \"Test 7 method\" (fixed before these results).", ""]

    # ---- Part A: wind on bulletin days vs all snow days (2,300 m, one row per mountain-model-day)
    out += ["## Part A: highest wind after the first snow hour (m/s), 2,300 m", "",
            "Per mountain and model (ECMWF, ICON-EU) on each wind-slab bulletin day; slopes share the weather, "
            "so one value per mountain and model.", "",
            "| Bulletin day | Mountains | Snow mm (median) | " + " | ".join(f"{s} max (median) | {s} h ≥ thr (median)" for s in SOURCES) + " |",
            "|---|---|---|" + "---|---|" * len(SOURCES)]
    seen = {}
    for season, day, mountain, name, sid, z, aspect, res, _sw in rows:
        if z != 2300 or "tirol" in name:
            continue
        seen.setdefault((day, mountain, name), res)
    for bid, day, mountains, exp in BULLETINS:
        if "M4" not in exp:
            continue
        cells = [v for (d, m, _n), v in seen.items() if d == day and m in mountains]
        if not cells:
            out.append(f"| {day} | {len(mountains)} | no data |" + " |" * (2 * len(SOURCES)))
            continue
        med = lambda xs: statistics.median(xs) if xs else float("nan")
        line = f"| {day} | {len(mountains)} | {med([c['W0']['snow'] for c in cells]):.0f} |"
        for src in SOURCES:
            line += f" {med([c[src]['top'] for c in cells]):.1f} | {med([c[src]['hours'] for c in cells]):.0f} |"
        out.append(line)
    snowy = [v for (d, _m, _n), v in seen.items() if v["W0"]["snow"] >= SNOW_MM
             and date.fromisoformat(d).month not in (10, 11)]
    bull = [v for (d, _m, _n), v in seen.items() if d in m4_days and v["W0"]["snow"] >= SNOW_MM]
    out += ["", "Distribution of the highest wind after the first snow hour on days with ≥ 5 mm of snow "
            "(1 Dec – 30 Apr, all seasons) vs on the wind-slab bulletin days:", "",
            "| Source | All snow days: median / 75th / 90th pct (n) | Bulletin days: median / 75th / 90th pct (n) |",
            "|---|---|---|"]
    for src in SOURCES:
        def pc(vals):
            if len(vals) < 4:
                return f"– (n={len(vals)})"
            q = statistics.quantiles(vals, n=20)
            return f"{statistics.median(vals):.1f} / {q[14]:.1f} / {q[17]:.1f} (n={len(vals)})"
        out.append(f"| {src} | {pc([v[src]['top'] for v in snowy])} | {pc([v[src]['top'] for v in bull])} |")

    # ---- Part B: bulletin match and fire rate
    def score(get):
        named = [0, 0]
        other = [0, 0]
        for _b, day, mountains, exp in BULLETINS:
            if "M4" not in exp:
                continue
            aspects = exp["M4"]
            for season, d, m, _n, _sid, _z, aspect, res, sw in rows:
                if d != day or m not in mountains:
                    continue
                f = get(res, sw, aspect)
                bucket = named if aspects is ALL or aspect in aspects else other
                bucket[0] += f
                bucket[1] += 1
        allr = [0, 0]
        named_only = [0, 0]  # bulletins with named aspects only, for criterion 3
        other_only = other
        for _b, day, mountains, exp in BULLETINS:
            if "M4" not in exp or exp["M4"] is ALL:
                continue
            for season, d, m, _n, _sid, _z, aspect, res, sw in rows:
                if d == day and m in mountains and aspect in exp["M4"]:
                    named_only[0] += get(res, sw, aspect)
                    named_only[1] += 1
        for season, d, m, _n, _sid, _z, aspect, res, sw in rows:
            if date.fromisoformat(d).month in (10, 11):
                continue
            allr[0] += get(res, sw, aspect)
            allr[1] += 1
        return named, named_only, other_only, allr

    pct = lambda ab: 100 * ab[0] / ab[1] if ab[1] else float("nan")
    out += ["", "## Part B: pass criteria", "",
            "1: share firing on M4 bulletin days (named aspects, or overall where ASG named none), pooled, ≥ 50 %. "
            "2: fire rate on all slope-days with snow, 1 Dec – 30 Apr, ≤ 20 %. "
            "3: on bulletins with named aspects, named share > other share.", "",
            "| Source | Threshold | 1. Bulletin days | 2. Fire rate | 3. Named vs other aspects | Pass |",
            "|---|---|---|---|---|---|"]
    for src, thr in SOURCES.items():
        n, no, ot, al = score(lambda res, sw, a, s=src: fires(res[s], AZI[a]))
        ok = pct(n) >= 50 and pct(al) <= 20 and pct(no) > pct(ot)
        out.append(f"| {src} | {thr} m/s | {pct(n):.0f} % ({n[0]}/{n[1]}) | {pct(al):.1f} % ({al[1]} slope-days) "
                   f"| {pct(no):.0f} % vs {pct(ot):.0f} % | {'yes' if ok else 'no'} |")
    out += ["", "W2 threshold sweep (descriptive only, not a pass/fail):", "",
            "| W2 threshold | Bulletin days | Fire rate | Named vs other |", "|---|---|---|---|"]
    for thr in SWEEP:
        n, no, ot, al = score(lambda res, sw, a, t=thr: sw[t])
        out.append(f"| {thr} m/s | {pct(n):.0f} % | {pct(al):.1f} % | {pct(no):.0f} % vs {pct(ot):.0f} % |")

    out += ["", "## Per bulletin (W2, 7.7 m/s): share firing, named aspects | others", ""]
    for bid, day, mountains, exp in BULLETINS:
        if "M4" not in exp:
            continue
        a = exp["M4"]
        h = [0, 0]
        o = [0, 0]
        by_var = {}
        for season, d, m, nm, _sid, _z, aspect, res, sw in rows:
            if d != day or m not in mountains:
                continue
            f = fires(res["W2"], AZI[aspect])
            if a is ALL or aspect in a:
                h[0] += f
                h[1] += 1
                bv = by_var.setdefault(nm.split("_p")[0], [0, 0])
                bv[0] += f
                bv[1] += 1
            else:
                o[0] += f
                o[1] += 1
        named = "overall" if a is ALL else "/".join(a)
        other = "" if a is ALL else f" | others {pct(o):.0f} % ({o[0]}/{o[1]})"
        pv = ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in by_var.items())
        out.append(f"- {bid} ({named}): {pct(h):.0f} % ({h[0]}/{h[1]}){other}  [{pv}]")

    tmp = args.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    os.replace(tmp, args.out)
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
