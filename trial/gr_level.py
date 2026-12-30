# Rucksack — the estimated EAWS level, v0 (docs/forecast-job.md, section 3).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
A lookup table from the problems the signals point to (gr_forecast.PROBLEMS) to an EAWS level, built
from the European region-days (eu_round / eu_score: 1 Dec - 30 Apr, the bulletin's highest level in
the points' bands).

  Cell: the problems fired by at least two setups ("agreed"), and whether any other problem fired in
    one setup only ("+1"). A region-day's problems come from all its slope-points.
  Level: the upper quartile (nearest rank) of the bulletin levels in the cell, so it leans to
    over-warning (model-testing.md: false alarms are preferred over misses).
  A cell with fewer than MIN_N region-days uses the cell of the same number of agreed problems
    ("n agreed"), and that failing, all region-days.
  Built on BUILD seasons; REPORT seasons are only reported (seen data, not a test: section 3).
  Written to trial/gr_level_v0.json, which gr_forecast.py reads.

Usage:  .venv/Scripts/python trial/gr_level.py
"""

import json
import math
import os
import sys
from collections import Counter

from eu_round import points, stations, variants
from eu_score import danger, label_for, load_signals, EU
from gr_forecast import LEVEL_TABLE as OUT, PROBLEMS, cell_key, count_key, estimate

VERSION = "level-v0"
BUILD, REPORT = (2021, 2022, 2023, 2024), (2025,)
QUANTILE, MIN_N = 0.75, 30


def upper_quartile(levels: list[int]) -> int:
    s = sorted(levels)
    return s[max(0, math.ceil(QUANTILE * len(s)) - 1)]


def region_days(season: int):
    """(level, cell key) per region-day with a bulletin level and signals."""
    with open(os.path.join(EU, "bulletins", f"labels-{season}.json"), encoding="utf-8") as f:
        labels = json.load(f)
    for p in points(season):
        lab = label_for(labels, p["id"])
        if not lab:
            continue
        sigs = {name: load_signals(p, season, name) for name, *_r in variants(season)}
        sigs = {k: v for k, v in sigs.items() if v is not None}
        if not sigs:
            continue
        slopes = [sid for sid, *_x in stations(p)]
        for day, entry in lab.items():
            if day[5:7] in ("10", "11"):
                continue
            lv = danger(entry, p["elevations"])
            if lv is None:
                continue
            per_setup = {name: [s.get(sid, {}).get(day) for sid in slopes] for name, s in sigs.items()}
            if not any(v for vals in per_setup.values() for v in vals):
                continue  # no profile for this day
            n = {ptype: sum(any((v or {}).get(k) for v in vals for k in keys) for vals in per_setup.values())
                 for ptype, keys in PROBLEMS.items()}
            yield lv, cell_key({k: c for k, c in n.items() if c})


def build() -> dict:
    cells, counts, everything = {}, {}, []
    for season in BUILD:
        for lv, key in region_days(season):
            cells.setdefault(key, []).append(lv)
            counts.setdefault(count_key(key), []).append(lv)
            everything.append(lv)
    table = {
        "version": VERSION, "built_on": list(BUILD), "quantile": QUANTILE, "min_n": MIN_N,
        "cells": {k: {"level": upper_quartile(v), "n": len(v), "levels": dict(sorted(Counter(v).items()))}
                  for k, v in sorted(cells.items()) if len(v) >= MIN_N},
        "by_count": {k: {"level": upper_quartile(v), "n": len(v)} for k, v in sorted(counts.items()) if len(v) >= MIN_N},
        "all": {"level": upper_quartile(everything), "n": len(everything)},
    }
    return table


def report(table: dict, seasons) -> str:
    pairs = [(lv, estimate(table, key)) for s in seasons for lv, key in region_days(s)]
    n = len(pairs)
    exact = sum(a == b for a, b in pairs)
    near = sum(abs(a - b) <= 1 for a, b in pairs)
    under = sum(b < a for a, b in pairs)
    lines = [f"{n} region-days: exact {100 * exact / n:.1f} %, within one {100 * near / n:.1f} %, "
             f"too low {100 * under / n:.1f} %, too high {100 * sum(b > a for a, b in pairs) / n:.1f} %",
             "bulletin level -> estimate (rows: bulletin 1-5)"]
    for lv in range(1, 6):
        row = Counter(b for a, b in pairs if a == lv)
        lines.append(f"  {lv}: " + "  ".join(f"{e}:{row.get(e, 0):5d}" for e in range(1, 6)))
    return "\n".join(lines)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    table = build()
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(table, f, indent=1)
        f.write("\n")
    print(f"{VERSION}: {len(table['cells'])} cells, {table['all']['n']} region-days, written to {OUT}")
    for k, c in table["cells"].items():
        print(f"  {k:55s} level {c['level']}  n={c['n']:5d}  {c['levels']}")
    print("by count:", {k: v["level"] for k, v in table["by_count"].items()}, "all:", table["all"]["level"])
    print(f"\nBuilt on {', '.join(map(str, BUILD))} (fit):\n" + report(table, BUILD))
    print(f"\nReported on {', '.join(map(str, REPORT))} (seen, not a test):\n" + report(table, REPORT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
