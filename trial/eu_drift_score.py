# Rucksack — European phase: scoring the drift small run against its go rule.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "European drift round, small run first" (fixed 2026-12-31, before
any drift run), the "drift helps" part. On the small run's region-days (Dec-Apr, bulletin present):
  WSf  fresh drift: >= 10 cm more snow <= 3 days old than the same slope without drift (any slope,
       band, setup)
  WSo  drift still there: >= 20 cm more snow <= 14 days old (reported)
  M4   the free-air wind-slab rule: >= 5 mm of snow in the 72 h, then >= 3 h of free-air wind
       >= 7.7 m/s after the first snow hour, on slopes within 67.5 degrees of downwind
Go if (1) WSf's rate on wind-slab days / its rate on other snow days > M4's, and (2) on wind-slab days
with named aspects, WSf's named / other ratio >= M4's. A failed run counts only up to the day it broke
(its profile ends there, so later days have no drift value for its slopes).

Usage:  .venv/Scripts/python trial/eu_drift_score.py --season 2025 --regions SI-3 SI-6 ES-CT-PA ES-CT-RF
"""

import argparse
import json
import os
import sys
from datetime import datetime, timedelta

import asg_mechanisms as asg
import eu_drift as ed
import eu_round as er
from eu_score import in_band, label_for
from eu_wind_check import free_at, free_data
from eu_wind_fit import fires, in_lee

WIND = (7.7, 3, 72)


def load(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2025)
    ap.add_argument("--regions", nargs="+", required=True)
    ap.add_argument("--out", default=os.path.join(er.EU, "drift-small.md"))
    a = ap.parse_args()
    os.environ["RUCKSACK_EU_MODEL"] = ed.MODEL_DRIFT
    with open(os.path.join(er.EU, "bulletins", f"labels-{a.season}.json"), encoding="utf-8") as f:
        labels = json.load(f)
    rows = []  # per region-day: named, aspects, snow day, {rule: (fired, aspects fired)}
    for p in er.points(a.season):
        if p["id"] not in a.regions:
            continue
        lab = label_for(labels, p["id"])
        free = free_data(p, a.season)
        setups = []
        for name, model, *_r in ed.setups(a.season):
            base = os.path.join(ed.MODEL_DRIFT, f"{p['id']}-{a.season}", name, "output")
            wx = {}
            for z in p["elevations"]:
                w10 = asg.weather_index(er.fetch(p, a.season, model, z))
                wx[z] = (w10, *free_at(free, z, w10["t"]))
            setups.append((load(os.path.join(base, "signals.json")), load(os.path.join(base, "drift.json")), wx))
        top = max(p["elevations"])
        for day, entry in sorted(lab.items()):
            d0 = datetime.fromisoformat(day)
            if d0.month not in (12, 1, 2, 3, 4):
                continue
            ws = [set(asp) for t, lo, up, asp, _p in entry["problems"]
                  if t == "wind_slab" and any(in_band(z, lo, up) for z in p["elevations"])]
            asps = (set().union(*ws) & set(asg.AZIMUTHS)) if ws else set()
            when = d0 + timedelta(hours=9)
            snow = asg.weather_signals(setups[0][2][top][0], when)["snow_mm"] >= asg.SNOW_MM
            fired = {"WSf": set(), "WSo": set(), "M4": set()}
            seen = False
            for sig, drift, wx in setups:
                for sid, z, aspect, azi in er.stations(p):
                    dv = drift.get(sid, {}).get(day)
                    s = sig.get(sid, {}).get(day) or {}
                    if dv is None:
                        continue  # no drift value: the run broke earlier, or no profile
                    seen = True
                    for k in ("WSf", "WSo"):
                        if dv.get(k):
                            fired[k].add(aspect)
                    if s.get("snow"):
                        ok, lee = fires(*wx[z], when, *WIND)
                        if ok and in_lee(azi, lee):
                            fired["M4"].add(aspect)
            if seen:
                rows.append((p["id"], bool(ws), asps or None, snow, fired))
    lines = ["# Drift small run: does drift help? (2025-26)", "",
             f"Regions: {', '.join(a.regions)}; region-days with drift data: {len(rows)}.", "",
             "| Rule | Wind-slab days | Other snow days | Ratio | Named vs other aspects | Aspect ratio |", "|---|---|---|---|---|---|"]
    res = {}
    for k in ("WSf", "WSo", "M4"):
        w = [r for r in rows if r[1]]
        o = [r for r in rows if not r[1] and r[3]]
        rw = 100 * sum(bool(r[4][k]) for r in w) / max(1, len(w))
        ro = 100 * sum(bool(r[4][k]) for r in o) / max(1, len(o))
        nm = nn = om = on = 0
        for r in w:
            if not r[2]:
                continue
            for asp in asg.AZIMUTHS:
                hit = asp in r[4][k]
                if asp in r[2]:
                    nn, nm = nn + 1, nm + hit
                else:
                    on, om = on + 1, om + hit
        pn, po = 100 * nm / max(1, nn), 100 * om / max(1, on)
        ratio, aratio = rw / ro if ro else float("inf"), pn / po if po else float("inf")
        res[k] = (ratio, aratio)
        lines.append(f"| {k} | {rw:.1f} % ({len(w)}) | {ro:.1f} % ({len(o)}) | {ratio:.2f} | {pn:.1f} vs {po:.1f} % | {aratio:.2f} |")
    c1, c2 = res["WSf"][0] > res["M4"][0], res["WSf"][1] >= res["M4"][1]
    lines += ["", f"(1) WSf day ratio {res['WSf'][0]:.2f} > M4's {res['M4'][0]:.2f}: {'yes' if c1 else 'no'}. "
              f"(2) WSf aspect ratio {res['WSf'][1]:.2f} >= M4's {res['M4'][1]:.2f}: {'yes' if c2 else 'no'}. "
              f"**Drift helps: {'yes' if c1 and c2 else 'no'}.**", ""]
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
