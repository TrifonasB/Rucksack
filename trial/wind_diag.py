# Rucksack — diagnostics after test 7b: model wind strength at altitude, and the 0 C drift switch.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Descriptive only (no pass criteria), prompted by two user points after test 7b (2026-12-03):
  1. Winds of Beaufort 10 happen many times a season in the high Greek mountains: how often do the
     model wind sources reach Beaufort 8-11?
  2. The "no drift at or above 0 C" switch may be why drift fires so little: how much drift-capable
     time did it remove?
Drift-capable hour: free-air wind at slope height (W2) >= 7.7 m/s, Dec-Apr, with >= WET_MM of snowfall
(air below the rain line) in that hour or the 72 h before.

Usage:  .venv/Scripts/python trial/wind_diag.py [--out runs/asg-drift/wind_diag.md]
"""

import argparse
import itertools
import os
import sys
from datetime import date, timedelta

import numpy as np

from asg_mechanisms import BULLETINS, ELEVATIONS, MOUNTAINS, RAIN_T, SEASONS, WET_MM
from drift_run import DRIFT_DIR, RUN_VARIANTS, VALID
from wind_slab import SOURCES, winds

BF = ((8, 17.2), (9, 20.8), (10, 24.5), (11, 28.5))
LABEL = {"W0": "10 m wind", "W1": "10 m gusts", "W2": "free air at slope height (ICON-EU)",
         "W3": "700 hPa (ICON-EU)"}


def winter(t) -> bool:
    return t.month in (12, 1, 2, 3, 4)


def snowfall_hours(ta: dict, p: dict) -> set:
    return {t for t, v in p.items() if v is not None and v >= WET_MM and ta.get(t) is not None and ta[t] < RAIN_T}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(DRIFT_DIR, "wind_diag.md"))
    a = ap.parse_args()
    n_seasons = len(MOUNTAINS) * len(SEASONS)
    wind = {}   # (source, model, z) -> list of (time, speed), Dec-Apr, all mountains and seasons
    peaks = {}  # (mountain, z) -> per season (max W2, days with an hour >= Bf 10)
    temp = {}   # (model, z) -> [drift-capable hours, of which at or above 0 C]
    temp_b = {}  # same, inside the wind-slab bulletins' valid periods on their mountains
    for m, s, (name, model, *_r), z in itertools.product(MOUNTAINS, SEASONS, RUN_VARIANTS, ELEVATIONS):
        w = winds(m, s, model, z)
        short = model.split("_")[0]
        for k in ("W0", "W1", "W2", "W3"):
            if k in ("W2", "W3") and name != RUN_VARIANTS[0][0]:
                continue  # ICON-EU upper air: the same for both setups
            src = short if k in ("W0", "W1") else "icon"
            wind.setdefault((k, src, z), []).extend((m, t, v) for t, v in w[k][0].items()
                                                    if v is not None and winter(t))
        if name == RUN_VARIANTS[0][0]:
            ws = w["W2"][0]
            vals = [v for t, v in ws.items() if v is not None and winter(t)]
            storm_days = {t.date() for t, v in ws.items() if v is not None and winter(t) and v >= BF[2][1]}
            peaks.setdefault((m, z), []).append((max(vals), len(storm_days)))
        ta, p = w["ta"], w["p"]
        falls = snowfall_hours(ta, p)
        ws, _wd = w["W2"]
        bull = set()
        for bid, _day, mountains, exp in BULLETINS:
            if "M4" in exp and m in mountains:
                first, last = (date.fromisoformat(x) for x in VALID[bid])
                bull |= {first + timedelta(days=i) for i in range((last - first).days + 1)}
        for t, v in ws.items():
            if v is None or v < SOURCES["W2"] or not winter(t) or ta.get(t) is None:
                continue
            if not any(t - timedelta(hours=h) in falls for h in range(0, 73)):
                continue
            warm = ta[t] >= 0.0
            c = temp.setdefault((short, z), [0, 0])
            c[0], c[1] = c[0] + 1, c[1] + warm
            if t.date() in bull:
                c = temp_b.setdefault((short, z), [0, 0])
                c[0], c[1] = c[0] + 1, c[1] + warm

    lines = ["# Wind and temperature diagnostics after test 7b (descriptive)", "",
             "Dec–Apr, 6 mountains × 3 seasons. Beaufort 8 ≥ 17.2, 9 ≥ 20.8, 10 ≥ 24.5, 11 ≥ 28.5 m/s "
             "(hourly values: means for wind, the hour's highest gust for gusts).", "",
             "## 1. How strong do the model winds get?", "",
             "| Source | Model | Elevation | Median | 99th pct | Highest | Hours/season ≥ Bf 8 | ≥ Bf 10 "
             "| Days/season with ≥ Bf 10 |", "|---|---|---|---|---|---|---|---|---|"]
    for (k, src, z), tv in sorted(wind.items()):
        v = np.array([x for _m, _t, x in tv])
        days10 = len({(mm, t.date()) for mm, t, x in tv if x >= BF[2][1]})
        lines.append(f"| {k} {LABEL[k]} | {src} | {z} | {np.median(v):.1f} | {np.percentile(v, 99):.1f} | {v.max():.1f} "
                     f"| {(v >= BF[0][1]).sum() / n_seasons:.0f} | {(v >= BF[2][1]).sum() / n_seasons:.1f} "
                     f"| {days10 / n_seasons:.1f} |")
    lines += ["", "Per mountain, W2 (free air at slope height): highest hourly wind and days with an hour ≥ Bf 10, "
              "per season (2023-24 / 2024-25 / 2025-26).", "",
              "| Mountain | Elevation | Highest (m/s) | Days ≥ Bf 10 |", "|---|---|---|---|"]
    for (m, z), per in peaks.items():
        lines.append(f"| {m} | {z} | {' / '.join(f'{x:.0f}' for x, _n in per)} | {' / '.join(str(n) for _x, n in per)} |")
    lines += ["", "## 2. How much drift did the 0 °C switch remove?", "",
              "Drift-capable hours: W2 ≥ 7.7 m/s with snowfall in that hour or the 72 h before. "
              "Share with air at or above 0 °C, where test 7b set the drift wind to 0.", "",
              "| Model | Elevation | Drift-capable hours | Switched off (≥ 0 °C) | In bulletin periods: hours | switched off |",
              "|---|---|---|---|---|---|"]
    for key in sorted(temp):
        n, warm = temp[key]
        bn, bw = temp_b.get(key, [0, 0])
        lines.append(f"| {key[0]} | {key[1]} | {n} | {100 * warm / n:.0f} % | {bn} | "
                     f"{100 * bw / bn if bn else float('nan'):.0f} % |")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
