# Rucksack — European phase: the weather on the drift small run's crash days.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
User, 2026-12-31: are the 3 ICON-EU crash days storm days? For each crash, the crash day and the day
before: snowfall (precipitation below the rain threshold), rain, temperature, 10 m wind and the
free-air (drift) wind, from ICON-EU and from ECMWF at the same point and band. Each value is also given
as its rank among the season's days (100 = the season's highest). Output: runs/eu/drift-crashdays.md.

Usage:  .venv/Scripts/python trial/eu_drift_crashdays.py
"""

import os
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

import asg_mechanisms as asg
import eu_round as er
from eu_wind_check import free_at, free_data

CRASHES = (("ES-CT-RF", 2000, "2025-12-24"), ("ES-CT-RF", 2300, "2026-01-05"), ("ES-CT-PA", 2300, "2026-03-30"))
SEASON = 2025
MODELS = (("ICON-EU", "icon_eu_iswr_p1.2"), ("ECMWF", "ecmwf_ifs_iswr_p1.2"))


def daily(p: dict, model: str, z: int, free: dict) -> dict:
    w = asg.weather_index(er.fetch(p, SEASON, er.ALL_VARIANTS[model][1], z))
    fws, _fwd = free_at(free, z, w["t"])
    out = defaultdict(lambda: {"snow": 0.0, "rain": 0.0, "tmin": 99.0, "tmax": -99.0, "w10": 0.0, "wfree": 0.0,
                               "drift_h": 0})
    for t, i in w["t"].items():
        d, ta, pr, ws, wf = out[t.date()], w["ta"][i], w["p"][i] or 0.0, w["ws"][i] or 0.0, fws[i] or 0.0
        if ta is None:
            continue
        d["snow" if ta < asg.RAIN_T else "rain"] += pr
        d["tmin"], d["tmax"] = min(d["tmin"], ta), max(d["tmax"], ta)
        d["w10"], d["wfree"] = max(d["w10"], ws), max(d["wfree"], wf)
        d["drift_h"] += ta < 1.2 and wf >= 7.7  # hours that can move snow (drift on, strong free-air wind)
    return out


def rank(days: dict, day: date, key: str) -> int:
    vals = sorted(v[key] for k, v in days.items() if k.month in (11, 12, 1, 2, 3, 4))
    x = days[day][key]
    return round(100 * sum(v <= x for v in vals) / len(vals))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    pts = {p["id"]: p for p in er.points(SEASON)}
    lines = ["# Drift small run: the weather on the ICON-EU crash days", "",
             "Value (season rank, 100 = the season's highest day, Nov-Apr). Snow and rain in mm water; wind in m/s, "
             "daily maximum; drift hours = hours below +1.2 °C with free-air wind ≥ 7.7 m/s.", ""]
    for rid, z, crash in CRASHES:
        p = pts[rid]
        free = free_data(p, SEASON)
        c = date.fromisoformat(crash)
        lines += [f"## {rid} {z} m, crashed {crash}", "",
                  "| Model | Day | Snow | Rain | T min / max | 10 m wind | Free-air wind | Drift hours |",
                  "|---|---|---|---|---|---|---|---|"]
        for label, model in MODELS:
            days = daily(p, model, z, free)
            for d in (c - timedelta(days=1), c):
                v = days[d]
                lines.append(f"| {label} | {d.isoformat()} | {v['snow']:.1f} ({rank(days, d, 'snow')}) | {v['rain']:.1f} | "
                             f"{v['tmin']:.1f} / {v['tmax']:.1f} | {v['w10']:.1f} ({rank(days, d, 'w10')}) | "
                             f"{v['wfree']:.1f} ({rank(days, d, 'wfree')}) | {v['drift_h']} ({rank(days, d, 'drift_h')}) |")
        lines.append("")
    with open(os.path.join(er.EU, "drift-crashdays.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
