# Rucksack — European phase: the wind-slab rule's threshold for the free-air wind.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "Wind-slab threshold for the free-air wind" (fixed 2026-12-31,
before any variant was scored). Weather only, no SNOWPACK.

  M4's logic with the free-air wind (ECMWF IFS 0.25°, 850-700 hPa at the band's height): snow, then
  >= H hours of wind >= T m/s after the first snow hour in the 72 h before 09:00 UTC, on slopes within
  67.5° of the downwind direction. 16 variants: T in 7.7 / 10 / 12.5 / 15, H in 3 / 6, snow >= 5 mm in
  the 72 h (as M4) or in the 7 days before.
  Criteria: 1. >= 50 % of wind-slab region-days; 2. <= 20 % of the other bulletin region-days;
  3. named aspects > other aspects on wind-slab days with aspects.

Usage:  .venv/Scripts/python trial/eu_wind_fit.py --season 2024 [--variant 10,3,72] [--out runs/eu/wind-fit.md]
"""

import argparse
import json
import math
import os
import sys
from datetime import datetime, timedelta

import asg_mechanisms as asg
import eu_score as es
from eu_round import EU, fetch, points, variants
from eu_sets import APENNINES
from eu_wind_check import free_at, free_data

THRESHOLDS, HOURS, SNOW_WINDOWS = (7.7, 10.0, 12.5, 15.0), (3, 6), (72, 168)
SNOW_MM, LEE_HALF = 5.0, 67.5


def fires(w10: dict, fws: list, fwd: list, when: datetime, t_ms: float, n_h: int, snow_h: int):
    """(fires anywhere, downwind direction) for one variant at one reading."""
    snow, first = 0.0, None
    for k in range(snow_h, 0, -1):
        i = w10["t"].get(when - timedelta(hours=k))
        if i is None or w10["ta"][i] is None:
            continue
        p = w10["p"][i] or 0.0
        if w10["ta"][i] < asg.RAIN_T and p > 0:
            snow += p
            if first is None and p >= asg.WET_MM:
                first = when - timedelta(hours=k)
    if snow < SNOW_MM or first is None:
        return False, None
    start = max(first, when - timedelta(hours=72))  # wind hours: in the 72 h, from the first snow hour
    n, u, v = 0, 0.0, 0.0
    k = when - timedelta(hours=72)
    while k < when:
        i = w10["t"].get(k)
        if k >= start and i is not None and fws[i] is not None and fwd[i] is not None and fws[i] >= t_ms:
            n += 1
            u += math.sin(math.radians(fwd[i]))
            v += math.cos(math.radians(fwd[i]))
        k += timedelta(hours=1)
    if n < n_h:
        return False, None
    return True, (math.degrees(math.atan2(u, v)) + 180.0) % 360.0


def in_lee(azi: float, lee: float) -> bool:
    return abs((azi - lee + 180.0) % 360.0 - 180.0) <= LEE_HALF


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2024)
    ap.add_argument("--variant", help="one variant only, 'T,H,snow hours' (the second look)")
    ap.add_argument("--only-apennines", action="store_true", help="the Apennine regions only (direction check)")
    ap.add_argument("--points", help="another points file in runs/eu/regions (holdout B regions)")
    ap.add_argument("--label", default="tuning")
    ap.add_argument("--out", default=os.path.join(EU, "wind-fit.md"))
    a = ap.parse_args()
    grid = [(t, h, s) for t in THRESHOLDS for h in HOURS for s in SNOW_WINDOWS]
    if a.variant:
        t, h, s = a.variant.split(",")
        grid = [(float(t), int(h), int(s))]
    season = a.season
    if a.points:
        os.environ["RUCKSACK_EU_POINTS"] = a.points
    with open(os.path.join(EU, "bulletins", f"labels-{season}.json"), encoding="utf-8") as f:
        labels = json.load(f)
    model = variants(season)[0][1]
    rows = []  # (country, region, named wind slab, named aspects or None, {variant: (fires, lee)})
    for p in points(season):
        if (p["id"] in APENNINES) != a.only_apennines:
            continue
        lab = es.label_for(labels, p["id"])
        if not lab:
            continue
        z = max(p["elevations"])
        w10 = asg.weather_index(fetch(p, season, model, z))
        fws, fwd = free_at(free_data(p, season), z, w10["t"])
        for day, entry in sorted(lab.items()):
            d = datetime.fromisoformat(day)
            if d.month not in (12, 1, 2, 3, 4):
                continue
            ws = [set(asp) for t, lo, up, asp, _per in entry["problems"] if t == "wind_slab" and es.in_band(z, lo, up)]
            named = bool(ws)
            asps = set().union(*ws) if ws else set()
            asps &= set(asg.AZIMUTHS)
            when = d + timedelta(hours=9)
            res = {g: fires(w10, fws, fwd, when, *g) for g in grid}
            rows.append((p["id"].split("-")[0].rstrip("0123456789"), p["id"], named, asps or None, res))
        print(f"{p['id']}: {sum(r[2] for r in rows if r[1] == p['id'])} wind-slab days", flush=True)
    countries = sorted({r[0] for r in rows})
    cover = {c: (sum(r[2] for r in rows if r[0] == c), sum(1 for r in rows if r[0] == c)) for c in countries}
    used = [c for c in countries if cover[c][0]]
    rows = [r for r in rows if r[0] in used]
    lines = [f"# Wind-slab threshold for the free-air wind, {season}-{(season + 1) % 100:02d} ({a.label})", "",
             f"Top band, Dec-Apr, {'Apennines only' if a.only_apennines else 'Apennines left out'}"
             + (f", points `{a.points}`" if a.points else "") + ". Wind: ECMWF IFS 0.25° free air at the band's height.", "",
             "**Wind-slab days by country** (bulletin names wind slab on the band / bulletin days): "
             + "; ".join(f"{c} {cover[c][0]} / {cover[c][1]}" for c in countries)
             + ". Left out (never named): " + (", ".join(c for c in countries if c not in used) or "none") + ".", "",
             "| Threshold (m/s) | Hours | Snow window | 1. Wind-slab days | 2. Other days | 3. Named / other aspects | Meets 1-3 |",
             "|---|---|---|---|---|---|---|"]
    best = None
    for g in grid:
        wsd = [r for r in rows if r[2]]
        oth = [r for r in rows if not r[2]]
        h1 = 100 * sum(r[4][g][0] for r in wsd) / max(1, len(wsd))
        h2 = 100 * sum(r[4][g][0] for r in oth) / max(1, len(oth))
        nm = ot = nn = on = 0
        for r in wsd:
            if r[3] is None:
                continue
            ok, lee = r[4][g]
            for asp, azi in asg.AZIMUTHS.items():
                hit = ok and in_lee(azi, lee)
                if asp in r[3]:
                    nn += 1
                    nm += hit
                else:
                    on += 1
                    ot += hit
        c3n, c3o = 100 * nm / max(1, nn), 100 * ot / max(1, on)
        ok = h1 >= 50 and h2 <= 20 and c3n > c3o
        if ok and (best is None or (h1, -h2, g[0]) > (best[1], -best[2], best[0][0])):
            best = (g, h1, h2)
        lines.append(f"| {g[0]:g} | {g[1]} | {'72 h' if g[2] == 72 else '7 days'} | {h1:.1f} % ({len(wsd)}) | "
                     f"{h2:.1f} % ({len(oth)}) | {c3n:.0f} vs {c3o:.0f} % | {'yes' if ok else 'no'} |")
    lines += ["", ("**Chosen:** " + f"{best[0][0]:g} m/s, {best[0][1]} h, snow in {'72 h' if best[0][2] == 72 else '7 days'} "
                   f"({best[1]:.1f} % of wind-slab days, {best[2]:.1f} % of other days).") if best and not a.variant
              else ("**No variant meets all three criteria; no threshold is proposed.**" if not a.variant else ""), ""]
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
