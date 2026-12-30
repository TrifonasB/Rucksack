# Rucksack — European phase: how wind slab enters the level table, four variants.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "Wind slab in the level table" (fixed 2026-12-31, before any
variant was built). The table's method is gr_level.py's (upper quartile, cells >= 30 region-days,
fallback by number of agreed problems); gr_level.py and gr_forecast.py are not changed.

  (0) table with the 10 m M4, read with the free-air M4;  (a) rebuilt with the free-air M4;
  (b) without wind slab;  (c) wind slab only on setups where new snow fires too.
  Built on 2024-25, judged on 2025-26 (slope by slope, seen); tuning regions, Apennines left out.

Usage:  .venv/Scripts/python trial/eu_level_wind.py [--out runs/eu/level-wind.md]
"""

import argparse
import json
import math
import os
import sys
from collections import Counter
from datetime import datetime, timedelta

import asg_mechanisms as asg
import eu_sets
from eu_round import EU, fetch, points, stations, variants
from eu_score import danger, label_for
from eu_wind_check import free_at, free_data
from eu_wind_fit import fires, in_lee

PROBLEMS = {"new_snow": ("M5", "M5r"), "persistent_weak_layers": ("PWLl", "M1d"), "wet_snow": ("M3c",)}
QUANTILE, MIN_N = 0.75, 30
BUILD, JUDGE = 2024, 2025
WIND = (7.7, 3, 72)  # as the Greek forecast now: 7.7 m/s, 3 h, snow in the 72 h
VARIANTS = ("0", "a", "b", "c")


def cell_key(n: dict) -> str:  # as gr_forecast.cell_key
    agreed = sorted(k for k, c in n.items() if c >= 2)
    return (",".join(agreed) or "none") + ("+1" if any(c == 1 for c in n.values()) else "")


def count_key(key: str) -> str:  # as gr_forecast.count_key
    base = key.removesuffix("+1")
    return f"{0 if base == 'none' else len(base.split(','))} agreed" + ("+1" if key.endswith("+1") else "")


def upper_quartile(v: list[int]) -> int:
    s = sorted(v)
    return s[max(0, math.ceil(QUANTILE * len(s)) - 1)]


def build(pairs: list) -> dict:
    cells, counts, everything = {}, {}, []
    for lv, key in pairs:
        cells.setdefault(key, []).append(lv)
        counts.setdefault(count_key(key), []).append(lv)
        everything.append(lv)
    return {"cells": {k: upper_quartile(v) for k, v in cells.items() if len(v) >= MIN_N},
            "by_count": {k: upper_quartile(v) for k, v in counts.items() if len(v) >= MIN_N},
            "all": upper_quartile(everything)}


def estimate(t: dict, key: str) -> int:
    return t["cells"].get(key, t["by_count"].get(count_key(key), t["all"]))


def region_days(season: int, model_dir: str | None, keep=lambda rid: rid not in eu_sets.APENNINES,
                points_file: str | None = None):
    """(level, {variant: cell key, "_ws": ..., "_id": region}) per region-day."""
    if model_dir:
        os.environ["RUCKSACK_EU_MODEL"] = os.path.abspath(model_dir)
    else:
        os.environ.pop("RUCKSACK_EU_MODEL", None)
    if points_file:
        os.environ["RUCKSACK_EU_POINTS"] = points_file
    else:
        os.environ.pop("RUCKSACK_EU_POINTS", None)
    with open(os.path.join(EU, "bulletins", f"labels-{season}.json"), encoding="utf-8") as f:
        labels = json.load(f)
    for p in points(season):
        if not keep(p["id"]):
            continue
        lab = label_for(labels, p["id"])
        if not lab:
            continue
        free = free_data(p, season)
        setups = []
        for name, model, *_r in variants(season):
            sig = eu_sets.load_with_field(p, season, name)
            if sig is None:
                continue
            wx = {}
            for z in p["elevations"]:
                w10 = asg.weather_index(fetch(p, season, model, z))
                wx[z] = (w10, *free_at(free, z, w10["t"]))
            setups.append((sig, wx))
        if not setups:
            continue
        slopes = list(stations(p))
        for day, entry in lab.items():
            if day[5:7] in ("10", "11"):
                continue
            lv = danger(entry, p["elevations"])
            if lv is None:
                continue
            when = datetime.fromisoformat(day) + timedelta(hours=9)
            n = Counter()
            seen = False
            for sig, wx in setups:
                vals = [sig.get(sid, {}).get(day) for sid, *_x in slopes]
                if not any(vals):
                    continue
                seen = True
                fired = {k for k, keys in PROBLEMS.items() if any((v or {}).get(x) for v in vals for x in keys)}
                old = any((v or {}).get("M4") for v in vals)
                free_fire = False
                for z in p["elevations"]:
                    ok, lee = fires(*wx[z], when, *WIND)
                    if ok and any(in_lee(azi, lee) and (sig.get(sid, {}).get(day) or {}).get("snow")
                                  for sid, zz, _a, azi in slopes if zz == z):
                        free_fire = True
                for k in fired:
                    n[k] += 1
                n["old"] += old
                n["free"] += free_fire
                n["free_ns"] += free_fire and "new_snow" in fired
            if not seen:
                continue
            base = {k: n[k] for k in PROBLEMS if n[k]}

            def key(ws):
                d = dict(base)
                if ws:
                    d["wind_slab"] = ws
                return cell_key(d)
            named = any(t == "wind_slab" and es_in_band(p["elevations"], lo, up) for t, lo, up, *_x in entry["problems"])
            yield lv, {"old": key(n["old"]), "a": key(n["free"]), "b": key(0), "c": key(n["free_ns"]),
                       "_ws": (named, n["old"] > 0, n["free"] > 0), "_id": p["id"]}


def es_in_band(elevations: list, lo, up) -> bool:
    from eu_score import in_band
    return any(in_band(z, lo, up) for z in elevations)


def measure(pairs: list) -> dict:
    hi = [(a, b) for a, b in pairs if a >= 3]
    lo = [(a, b) for a, b in pairs if a <= 2]
    return {"n": len(pairs), "missed": 100 * sum(b < 3 for a, b in hi) / max(1, len(hi)), "n3": len(hi),
            "over": 100 * sum(b >= 3 for a, b in lo) / max(1, len(lo)),
            "exact": 100 * sum(a == b for a, b in pairs) / max(1, len(pairs)),
            "near": 100 * sum(abs(a - b) <= 1 for a, b in pairs) / max(1, len(pairs))}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(EU, "level-wind.md"))
    a = ap.parse_args()
    b_days = list(region_days(BUILD, None))
    j_days = list(region_days(JUDGE, os.path.join(EU, "model-perslope")))
    tables = {"0": build([(lv, k["old"]) for lv, k in b_days])}
    for v in ("a", "b", "c"):
        tables[v] = build([(lv, k[v]) for lv, k in b_days])
    read = {"0": "a", "a": "a", "b": "b", "c": "c"}  # (0): the 10 m table read with the free-air keys
    res = {}
    for v in VARIANTS:
        res[v] = (measure([(lv, estimate(tables[v], k[read[v]])) for lv, k in b_days]),
                  measure([(lv, estimate(tables[v], k[read[v]])) for lv, k in j_days]))
    names = {"0": "(0) today: 10 m table, free-air M4", "a": "(a) free-air M4 as a problem",
             "b": "(b) wind slab left out", "c": "(c) wind slab only with new snow"}
    lines = ["# Wind slab in the level table", "",
             f"Built on 2024-25 ({res['b'][0]['n']} region-days), judged on 2025-26 slope by slope "
             f"({res['b'][1]['n']} region-days, seen); tuning regions, Apennines left out.", "",
             "| Variant | 2025-26: level 3+ missed | over-warned (1-2 → 3+) | exact | within one | "
             "2024-25 (fit): missed / over / exact |", "|---|---|---|---|---|---|"]
    for v in VARIANTS:
        j, b = res[v][1], res[v][0]
        lines.append(f"| {names[v]} | {j['missed']:.1f} % (of {j['n3']}) | {j['over']:.1f} % | {j['exact']:.1f} % | "
                     f"{j['near']:.1f} % | {b['missed']:.1f} / {b['over']:.1f} / {b['exact']:.1f} % |")
    low = min(res[v][1]["missed"] for v in "abc")
    pick = [v for v in "bca" if res[v][1]["missed"] <= low + 1.0]
    best = max(pick, key=lambda v: (round(res[v][1]["exact"], 1), -"bca".index(v)))
    # Reference row (added 2026-12-31 after the result, at the app session's request; not used for the
    # choice): plain gr-v1, M4 on the 10 m wind, wind slab in the level, the 10 m table read with 10 m keys.
    g = measure([(lv, estimate(tables["0"], k["old"])) for lv, k in j_days])
    gb = measure([(lv, estimate(tables["0"], k["old"])) for lv, k in b_days])
    lines.append(f"| (ref) plain gr-v1: 10 m M4, 10 m table | {g['missed']:.1f} % (of {g['n3']}) | {g['over']:.1f} % | "
                 f"{g['exact']:.1f} % | {g['near']:.1f} % | {gb['missed']:.1f} / {gb['over']:.1f} / {gb['exact']:.1f} % |")
    lines += ["", "M4 (any setup, any slope) on region-days whose bulletin names wind slab on the bands, against the others:"]
    for lab, days in (("2024-25", b_days), ("2025-26", j_days)):
        ws = [k["_ws"] for _lv, k in days if k["_ws"][0]]
        ot = [k["_ws"] for _lv, k in days if not k["_ws"][0]]
        pc = lambda xs, i: 100 * sum(x[i] for x in xs) / max(1, len(xs))  # noqa: E731
        lines.append(f"- {lab}: 10 m wind {pc(ws, 1):.1f} % of {len(ws)} wind-slab days against {pc(ot, 1):.1f} % of "
                     f"{len(ot)} others; free-air wind {pc(ws, 2):.1f} % against {pc(ot, 2):.1f} %")
    lines += ["", f"**Chosen (fixed rule): {names[best]}.**", "",
              "Cells of each table (level, built on 2024-25):"]
    for v in VARIANTS[1:]:
        lines.append(f"- ({v}): " + "; ".join(f"{k} {lv}" for k, lv in sorted(tables[v]["cells"].items()))
                     + f"; by count {tables[v]['by_count']}; all {tables[v]['all']}")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
