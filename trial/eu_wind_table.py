# Rucksack — European phase: the 10 m wind against the free-air wind, side by side, by country.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Descriptive (asked by the app session for the user, 2026-12-31; no choice is made from it). M4 at
today's setting (7.7 m/s, 3 h, snow in the 72 h before 09:00 UTC), once with each wind: the models'
10 m wind (ECMWF IFS 9 km) and the free-air wind (ECMWF IFS 0.25°, 850-700 hPa at the band's height).
Countries whose bulletins name wind slab: Spain, Slovenia, Italy (regions whose bulletins never name
it in the season are left out). Regions: the tuning regions, the Apennines and the 11 unseen regions
(both holdouts are scored and closed, so they serve as more data here).

  1. share of wind-slab region-days the rule fires on (top band, any aspect);
  2. share of the other snow days (>= 5 mm of snow in the 72 h) it fires on;
  3. on wind-slab days with named aspects: firing on the named aspects against the others;
  4. the level with wind slab in it (eu_level_wind.py): 10 m = plain gr-v1 (the 10 m table, 10 m M4),
     free air = variant (a) (the table rebuilt with the free-air M4); tables built on 2024-25, tuning
     regions; judged on 2025-26: % of level-3+ days missed / % of level 1-2 over-warned / % exact.

Usage:  .venv/Scripts/python trial/eu_wind_table.py [--out runs/eu/wind-table.md]
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta

import asg_mechanisms as asg
import eu_level_wind as lw
import eu_score as es
from eu_round import EU, fetch, points, variants
from eu_sets import APENNINES
from eu_wind_check import free_at, free_data
from eu_wind_fit import fires, in_lee

WIND = (7.7, 3, 72)
COUNTRIES = ("ES", "SI", "IT")
SETS = {  # season -> [(model dir, keep, points file)]
    2024: [(None, lambda r: True, None)],
    2025: [(os.path.join(EU, "model-perslope"), lambda r: True, None),
           (os.path.join(EU, "model-holdout"), lambda r: True, "points-2025-holdout.json")],
}


def country(rid: str) -> str:
    return rid.split("-")[0].rstrip("0123456789")


def rule_rows(season: int, points_file: str | None) -> list:
    """(country, region, named, named aspects, {wind: (fires, lee)}, snow day) per region-day."""
    if points_file:
        os.environ["RUCKSACK_EU_POINTS"] = points_file
    else:
        os.environ.pop("RUCKSACK_EU_POINTS", None)
    with open(os.path.join(EU, "bulletins", f"labels-{season}.json"), encoding="utf-8") as f:
        labels = json.load(f)
    model = variants(season)[0][1]
    out = []
    for p in points(season):
        c = country(p["id"])
        if c not in COUNTRIES:
            continue
        lab = es.label_for(labels, p["id"])
        if not lab:
            continue
        z = max(p["elevations"])
        w10 = asg.weather_index(fetch(p, season, model, z))
        fws, fwd = free_at(free_data(p, season), z, w10["t"])
        winds = {"10 m": (w10["ws"], w10["wd"]), "free air": (fws, fwd)}
        for day, entry in sorted(lab.items()):
            d = datetime.fromisoformat(day)
            if d.month not in (12, 1, 2, 3, 4):
                continue
            ws = [set(asp) for t, lo, up, asp, _per in entry["problems"] if t == "wind_slab" and es.in_band(z, lo, up)]
            asps = (set().union(*ws) & set(asg.AZIMUTHS)) if ws else set()
            when = d + timedelta(hours=9)
            snow = asg.weather_signals(w10, when)["snow_mm"] >= asg.SNOW_MM
            res = {k: fires(w10, s, dr, when, *WIND) for k, (s, dr) in winds.items()}
            out.append((c, p["id"], bool(ws), asps or None, res, snow))
    named_regions = {r[1] for r in out if r[2]}
    return [r for r in out if r[1] in named_regions]


def rates(rows: list, wind: str) -> tuple[str, str, str]:
    ws = [r for r in rows if r[2]]
    ot = [r for r in rows if not r[2] and r[5]]
    f1 = 100 * sum(r[4][wind][0] for r in ws) / max(1, len(ws))
    f2 = 100 * sum(r[4][wind][0] for r in ot) / max(1, len(ot))
    nm = nn = om = on = 0
    for r in ws:
        if r[3] is None:
            continue
        ok, lee = r[4][wind]
        for asp, azi in asg.AZIMUTHS.items():
            hit = ok and in_lee(azi, lee)
            if asp in r[3]:
                nn, nm = nn + 1, nm + hit
            else:
                on, om = on + 1, om + hit
    a3 = f"{100 * nm / nn:.0f} vs {100 * om / on:.0f} %" if nn else "no aspects"
    return f"{f1:.0f} % ({len(ws)})", f"{f2:.0f} % ({len(ot)})", a3


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(EU, "wind-table.md"))
    a = ap.parse_args()
    rule = {s: [r for _m, _k, pf in SETS[s] for r in rule_rows(s, pf)] for s in SETS}
    # level tables: built on 2024-25, tuning regions (as eu_level_wind.py)
    build = list(lw.region_days(2024, None))
    t10, tfree = lw.build([(lv, k["old"]) for lv, k in build]), lw.build([(lv, k["a"]) for lv, k in build])
    named = {r[1] for r in rule[2025] if r[2]}
    judge = [x for m, k, pf in SETS[2025] for x in lw.region_days(2025, m, keep=lambda r: True, points_file=pf)
             if x[1]["_id"] in named]
    os.environ.pop("RUCKSACK_EU_POINTS", None)
    lines = ["# 10 m wind against free-air wind, side by side (descriptive)", "",
             "M4 at today's setting: 7.7 m/s, 3 h, snow in the 72 h before 09:00 UTC; top band, Dec-Apr. "
             "Regions whose bulletins name wind slab in the season (tuning regions, Apennines, unseen regions). "
             "Columns 1-3: region-days (n). Column 4 (2025-26 only): tables built on 2024-25, tuning regions; "
             "10 m = plain gr-v1, free air = variant (a).", "",
             "| Season | Country | Wind | 1. Wind-slab days | 2. Other snow days | 3. Named vs other aspects | "
             "4. Level: missed / over-warned / exact |", "|---|---|---|---|---|---|---|"]
    for season in (2024, 2025):
        for c in COUNTRIES + ("all",):
            rows = [r for r in rule[season] if c == "all" or r[0] == c]
            if not rows:
                continue
            for wind, table, key in (("10 m", t10, "old"), ("free air", tfree, "a")):
                r1, r2, r3 = rates(rows, wind)
                lv = "-"
                if season == 2025:
                    js = [(lvl, lw.estimate(table, k[key])) for lvl, k in judge if c == "all" or country(k["_id"]) == c]
                    if js:
                        m = lw.measure(js)
                        lv = f"{m['missed']:.1f} / {m['over']:.1f} / {m['exact']:.1f} % (level 3+: {m['n3']})"
                lines.append(f"| {season}-{(season + 1) % 100:02d} | {c} | {wind} | {r1} | {r2} | {r3} | {lv} |")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
