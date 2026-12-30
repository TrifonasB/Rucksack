# Rucksack — European phase: the 10 m model wind against the free-air wind at slope height.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Descriptive only (no pass criteria), prompted by the user (2026-12-30): the European runs use the
models' 10 m wind (SNOWPACK forcing, M4 wind slab, E3), while the free-air wind at the same height is
forecast much stronger. On a sample of tuning regions (Apennines left out), at each region's top band:
  - the wind in the 72 h before 09:00 UTC on snow days (>= 5 mm of snow in those 72 h, Dec-Apr):
    median, 90th percentile, share of hours >= 7.7 m/s, for the 10 m wind (ECMWF IFS 9 km, as run)
    and the free-air wind (ECMWF IFS 0.25°, linear in height between 850 and 700 hPa, as gr_forecast);
  - M4 (>= 5 mm of snow, then >= 3 h of wind >= 7.7 m/s; any aspect) with each wind: its daily rate on
    region-days whose bulletin names wind slab, and on the others.
Also probes whether the 0.25° pressure levels exist for the season at all.

Usage:  .venv/Scripts/python trial/eu_wind_check.py [--season 2021 2024] [--out runs/eu/wind-check.md]
"""

import argparse
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

import numpy as np

import asg_mechanisms as asg
import eu_score as es
from eu_round import EU, fetch, points, variants
from eu_sets import APENNINES

FREE_MODEL, LEVELS = "ecmwf_ifs025", (850, 700)
FREE_HOURLY = ",".join(f"{v}_{lv}hPa" for lv in LEVELS for v in ("wind_speed", "wind_direction", "geopotential_height"))
PER_COUNTRY = 2


def free_data(p: dict, season: int) -> dict:
    path = os.path.join(EU, "cache", f"{p['id']}_{season}_{FREE_MODEL}_free.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    start, end = asg.span(season)
    q = {"latitude": p["lat"], "longitude": p["lon"], "start_date": start, "end_date": end,
         "hourly": FREE_HOURLY, "models": FREE_MODEL, "timezone": "UTC", "wind_speed_unit": "ms"}
    with urllib.request.urlopen(asg.API + "?" + urllib.parse.urlencode(q), timeout=180) as r:
        data = json.load(r)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    time.sleep(1)
    return data


def free_at(data: dict, z: int, times: dict) -> tuple[list, list]:
    """Speed (m/s) and direction at height z, aligned with the 10 m weather's hours."""
    h = data["hourly"]
    ws, wd = [None] * len(times), [None] * len(times)
    for j, t in enumerate(h["time"]):
        i = times.get(datetime.fromisoformat(t))
        lv = [(h[f"geopotential_height_{x}hPa"][j], h[f"wind_speed_{x}hPa"][j], h[f"wind_direction_{x}hPa"][j]) for x in LEVELS]
        if i is None or any(v is None for row in lv for v in row):
            continue
        (z1, s1, d1), (z2, s2, d2) = lv
        f = min(1.0, max(0.0, (z - z1) / (z2 - z1))) if z2 != z1 else 0.0
        u = (1 - f) * s1 * math.sin(math.radians(d1)) + f * s2 * math.sin(math.radians(d2))
        v = (1 - f) * s1 * math.cos(math.radians(d1)) + f * s2 * math.cos(math.radians(d2))
        ws[i], wd[i] = (1 - f) * s1 + f * s2, math.degrees(math.atan2(u, v)) % 360
    return ws, wd


def sample(season: int) -> list[dict]:
    seen, out = {}, []
    for p in points(season):
        if p["id"] in APENNINES:
            continue
        c = p["id"].split("-")[0]
        if seen.get(c, 0) < PER_COUNTRY:
            seen[c] = seen.get(c, 0) + 1
            out.append(p)
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, nargs="+", default=[2021, 2024])
    ap.add_argument("--out", default=os.path.join(EU, "wind-check.md"))
    a = ap.parse_args()
    lines = ["# 10 m wind against free-air wind, European tuning regions (descriptive)", "",
             "Top band of each region; snow days = >= 5 mm of snow in the 72 h before 09:00 UTC, Dec-Apr. "
             "Wind = hourly, those 72 h. 10 m: ECMWF IFS 9 km, as the runs use it. Free air: ECMWF IFS 0.25°, "
             "850-700 hPa at the band's height. M4 = >= 3 h >= 7.7 m/s after the first snow hour (any aspect); "
             "WS days = the bulletin names wind slab.", "",
             "| Season | Region | Band | Snow days | Free-air data | Median 10 m / free (m/s) | 90th pct 10 m / free | "
             "Hours >= 7.7 m/s 10 m / free | M4 on WS days 10 m / free | M4 on other days 10 m / free |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    pool = {"s10": [], "sf": [], "ws": [[0, 0, 0], [0, 0, 0]]}  # ws: [WS days n, fired 10 m, fired free], other days
    for season in a.season:
        with open(os.path.join(EU, "bulletins", f"labels-{season}.json"), encoding="utf-8") as f:
            labels = json.load(f)
        model = variants(season)[0][1]
        for p in sample(season):
            z = max(p["elevations"])
            w10 = asg.weather_index(fetch(p, season, model, z))
            fws, fwd = free_at(free_data(p, season), z, w10["t"])
            have = sum(v is not None for v in fws) / max(1, len(fws))
            wf = dict(w10, ws=fws, wd=fwd)
            lab = es.label_for(labels, p["id"])
            s10, sf, ws = [], [], [[0, 0, 0], [0, 0, 0]]
            start, end = asg.span(season)
            d = datetime.fromisoformat(start) + timedelta(days=2)
            while d.date().isoformat() <= end:
                if d.month in (12, 1, 2, 3, 4):
                    when = d + timedelta(hours=9)
                    x10 = asg.weather_signals(w10, when)
                    if x10["snow_mm"] >= asg.SNOW_MM:
                        hrs = [w10["t"].get(when - timedelta(hours=k)) for k in range(72, 0, -1)]
                        hrs = [i for i in hrs if i is not None]
                        s10 += [w10["ws"][i] for i in hrs if w10["ws"][i] is not None]
                        sf += [fws[i] for i in hrs if fws[i] is not None]
                        entry = lab.get(d.date().isoformat())
                        if entry:
                            named = any(t == "wind_slab" for t, *_r in entry["problems"])
                            xf = asg.weather_signals(wf, when) if have else {"transport_hours": 0}
                            row = ws[0 if named else 1]
                            row[0] += 1
                            row[1] += x10["transport_hours"] >= asg.WIND_HOURS
                            row[2] += xf["transport_hours"] >= asg.WIND_HOURS
                d += timedelta(days=1)

            def q(v, k):
                return f"{np.percentile(v, k):.1f}" if v else "-"

            def r(row):
                return f"{100 * row[1] / row[0]:.0f} / {100 * row[2] / row[0]:.0f} % (n {row[0]})" if row[0] else "-"
            h10 = f"{100 * np.mean(np.array(s10) >= asg.WIND_MS):.0f}" if s10 else "-"
            hf = f"{100 * np.mean(np.array(sf) >= asg.WIND_MS):.0f}" if sf else "-"
            lines.append(f"| {season}-{(season + 1) % 100:02d} | {p['id']} | {z} | {sum(x[0] for x in ws)} | {100 * have:.0f} % | "
                         f"{q(s10, 50)} / {q(sf, 50)} | {q(s10, 90)} / {q(sf, 90)} | {h10} / {hf} % | {r(ws[0])} | {r(ws[1])} |")
            pool["s10"] += s10
            pool["sf"] += sf
            for k in (0, 1):
                for j in range(3):
                    pool["ws"][k][j] += ws[k][j]
            print(lines[-1], flush=True)
    s10, sf = pool["s10"], pool["sf"]
    lines += ["", f"**Pooled:** median 10 m {np.median(s10):.1f} m/s, free air {np.median(sf):.1f} m/s"
              + (f" (ratio {np.median(s10) / np.median(sf):.2f})" if sf else "")
              + f"; hours >= 7.7 m/s: {100 * np.mean(np.array(s10) >= 7.7):.0f} % vs "
              + (f"{100 * np.mean(np.array(sf) >= 7.7):.0f} %" if sf else "-")
              + f". M4 on wind-slab days: {r_(pool['ws'][0])}; on other days: {r_(pool['ws'][1])}.", ""]
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("\n".join(lines[-2:]))
    return 0


def r_(row):
    return f"{100 * row[1] / row[0]:.0f} % (10 m) vs {100 * row[2] / row[0]:.0f} % (free air), n {row[0]}" if row[0] else "-"


if __name__ == "__main__":
    raise SystemExit(main())
