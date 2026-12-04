# Rucksack — proof of concept: a meteo.gr station's daily wind against the model winds.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Descriptive only. Reads a station's daily wind (mean wind, highest gust; transcribed from its public
NOAA-style monthly report into runs/stations/, which is not committed: licence unclear) and compares it
with Open-Meteo for the same point and local days:
  10 m wind and gusts (ECMWF IFS, ICON-EU), free air at the station's height (W2, ICON-EU), 700 hPa (W3).

Usage:  .venv/Scripts/python trial/station_check.py
"""

import csv
import json
import math
import os
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime

from vardousia_trial import API, ROOT

STATION = {"name": "Drakolimni Smolika", "lat": 40.089642, "lon": 20.90694, "z": 2200.0,
           "csv": os.path.join(ROOT, "runs", "stations", "drakolimni-smolikas_daily.csv")}
UP = ["wind_speed_850hPa", "wind_direction_850hPa", "wind_speed_700hPa", "wind_direction_700hPa",
      "geopotential_height_850hPa", "geopotential_height_700hPa"]


def get(model: str, hourly: list, start: str, end: str) -> dict:
    params = {"latitude": STATION["lat"], "longitude": STATION["lon"], "start_date": start, "end_date": end,
              "hourly": ",".join(hourly), "models": model, "timezone": "Europe/Athens", "wind_speed_unit": "kmh"}
    with urllib.request.urlopen(API + "?" + urllib.parse.urlencode(params), timeout=120) as r:
        return json.load(r)["hourly"]


def free_air(h: dict, i: int, z: float) -> float | None:
    vals = [h[k][i] for k in UP]
    if None in vals:
        return None
    s8, d8, s7, d7, z8, z7 = vals
    f = min(1.0, max(0.0, (z - z8) / (z7 - z8)))
    u = (1 - f) * s8 * math.sin(math.radians(d8)) + f * s7 * math.sin(math.radians(d7))
    v = (1 - f) * s8 * math.cos(math.radians(d8)) + f * s7 * math.cos(math.radians(d7))
    return math.hypot(u, v)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    with open(STATION["csv"], encoding="utf-8") as f:
        obs = {r["date"]: r for r in csv.DictReader(f)}
    start, end = min(obs), max(obs)
    series = defaultdict(lambda: defaultdict(list))  # source -> day -> hourly values (km/h)
    for model, short in (("ecmwf_ifs", "ECMWF"), ("icon_eu", "ICON")):
        h = get(model, ["wind_speed_10m", "wind_gusts_10m"], start, end)
        for i, t in enumerate(h["time"]):
            d = t[:10]
            for k, name in (("wind_speed_10m", f"{short} 10 m"), ("wind_gusts_10m", f"{short} gust")):
                if h[k][i] is not None:
                    series[name][d].append(h[k][i])
    h = get("icon_eu", UP, start, end)
    for i, t in enumerate(h["time"]):
        w2 = free_air(h, i, STATION["z"])
        if w2 is not None:
            series["W2 free air"][t[:10]].append(w2)
        if h["wind_speed_700hPa"][i] is not None:
            series["W3 700 hPa"][t[:10]].append(h["wind_speed_700hPa"][i])
    means = ["ECMWF 10 m", "ICON 10 m", "W2 free air", "W3 700 hPa"]
    gusts = ["ECMWF gust", "ICON gust"]
    out = [f"# {STATION['name']} ({STATION['z']:.0f} m): station vs model, daily, km/h", "",
           "Mean wind: daily mean. Gust / highest: daily maximum (model means: highest hourly mean).", "",
           "| Day | Station mean | " + " | ".join(means) + " | Station gust | " + " | ".join(gusts)
           + " | W2 highest | W3 highest |", "|" + "---|" * (len(means) + len(gusts) + 5)]
    ratio = defaultdict(list)
    for d, r in sorted(obs.items()):
        sm, sg = float(r["wind_mean_kmh"]), float(r["gust_max_kmh"])
        row = [d, f"{sm:.0f}"]
        for s in means:
            v = series[s].get(d)
            m = sum(v) / len(v) if v else float("nan")
            row.append(f"{m:.0f}")
            if v and m > 0:
                ratio[s].append(sm / m)
        row.append(f"{sg:.0f}")
        for s in gusts + ["W2 free air", "W3 700 hPa"]:
            v = series[s].get(d)
            mx = max(v) if v else float("nan")
            row.append(f"{mx:.0f}")
            if v and mx > 0:
                ratio[s + " max"].append(sg / mx)
        out.append("| " + " | ".join(row) + " |")
    out += ["", "Median ratio station / model (mean wind vs daily mean; gust vs daily max):", ""]
    for s, v in ratio.items():
        v = sorted(v)
        out.append(f"- {s}: {v[len(v) // 2]:.2f} ({len(v)} days)")
    path = os.path.join(ROOT, "runs", "stations", "smolikas_check.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
