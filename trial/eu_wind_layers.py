# Rucksack — European phase: wind loading on weak layers (V1, lite form).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "Wind loading on weak layers, V1 and V2" (fixed 2026-12-31, before
any scoring), V1 in its lite form. Reported, not chosen from.

  V1-lite: PWL-lite (A22 on the slope, loaded in the 7 days: >= 20 cm of new snow, M4 on the day or
  the 4 before, or >= 3 rain hours) with M4 read on the free-air wind (7.7 m/s, 3 h, 72 h, lee slopes)
  instead of the 10 m wind; M4 alone not in the level. Against plain gr-v1 (10 m M4 in the level, the
  10 m table) and (0) (free-air M4 in the level, the 10 m table). Tables as eu_level_wind.py: built on
  2024-25, judged on 2025-26 (slope by slope); tuning regions, Apennines left out; by country for the
  bulletins that name wind slab (Spain, Slovenia) and all.

Usage:  .venv/Scripts/python trial/eu_wind_layers.py [--out runs/eu/wind-layers.md]
"""

import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime, timedelta

import asg_mechanisms as asg
import eu_level_wind as lw
import eu_sets
from eu_round import EU, fetch, points, stations, variants
from eu_score import danger, in_band, label_for
from eu_wind_check import free_at, free_data
from eu_wind_fit import fires, in_lee

WIND = (7.7, 3, 72)
OTHER = {"new_snow": ("M5", "M5r"), "wet_snow": ("M3c",)}
NAMED = ("ES", "SI")


def country(rid: str) -> str:
    return rid.split("-")[0].rstrip("0123456789")


def region_days(season: int, model_dir: str | None):
    if model_dir:
        os.environ["RUCKSACK_EU_MODEL"] = os.path.abspath(model_dir)
    else:
        os.environ.pop("RUCKSACK_EU_MODEL", None)
    os.environ.pop("RUCKSACK_EU_POINTS", None)
    with open(os.path.join(EU, "bulletins", f"labels-{season}.json"), encoding="utf-8") as f:
        labels = json.load(f)
    for p in points(season):
        if p["id"] in eu_sets.APENNINES:
            continue
        lab = label_for(labels, p["id"])
        if not lab:
            continue
        free = free_data(p, season)
        slopes = list(stations(p))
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
        cache = {}

        def free_m4(k: int, z: int, day: datetime):  # (fires, lee) for setup k, band z, reading day
            key = (k, z, day)
            if key not in cache:
                cache[key] = fires(*setups[k][1][z], day + timedelta(hours=9), *WIND)
            return cache[key]
        top = max(p["elevations"])
        for day, entry in lab.items():
            if day[5:7] in ("10", "11"):
                continue
            lv = danger(entry, p["elevations"])
            if lv is None:
                continue
            d0 = datetime.fromisoformat(day)
            ws = [set(asp) for t, lo, up, asp, _p in entry["problems"]
                  if t == "wind_slab" and any(in_band(z, lo, up) for z in p["elevations"])]
            named = bool(ws)
            asps = (set().union(*ws) & set(asg.AZIMUTHS)) if ws else set()
            snow = asg.weather_signals(setups[0][1][top][0], d0 + timedelta(hours=9))["snow_mm"] >= asg.SNOW_MM
            n = Counter()
            fire_asp = {"M4 10 m": set(), "M4 free": set(), "V1 layer": set()}
            seen = False
            for k, (sig, wx) in enumerate(setups):
                vals = {sid: sig.get(sid, {}).get(day) for sid, *_x in slopes}
                if not any(vals.values()):
                    continue
                seen = True
                got = {g for g, keys in OTHER.items() if any((v or {}).get(x) for v in vals.values() for x in keys)}
                old_m4 = v1 = pl = free_any = False
                for sid, z, aspect, azi in slopes:
                    s = vals.get(sid) or {}
                    if not s.get("snow"):
                        continue
                    if s.get("M4"):
                        old_m4 = True
                        fire_asp["M4 10 m"].add(aspect)
                    ok, lee = free_m4(k, z, d0)
                    if ok and in_lee(azi, lee):
                        free_any = True
                        fire_asp["M4 free"].add(aspect)
                    pl = pl or bool(s.get("PWLl")) or bool(s.get("M1d"))
                    if s.get("A22"):  # PWL-lite with the free-air M4 as the wind loading
                        back = [(sig.get(sid, {}).get((d0 - timedelta(days=j)).date().isoformat()) or {})
                                for j in range(eu_sets.LOAD_DAYS)]
                        snow7 = sum(b.get("hn24") or 0.0 for b in back)
                        wind5 = any(free_m4(k, z, d0 - timedelta(days=j))[0]
                                    and in_lee(azi, free_m4(k, z, d0 - timedelta(days=j))[1])
                                    for j in range(eu_sets.LOAD_DAYS - 2))
                        w10 = wx[z][0]
                        start = d0 + timedelta(hours=9) - timedelta(days=eu_sets.LOAD_DAYS)
                        rain7 = sum(w10["ta"][i] is not None and w10["ta"][i] >= asg.RAIN_T
                                    and (w10["p"][i] or 0.0) >= asg.WET_MM
                                    for i in (w10["t"].get(start + timedelta(hours=h)) for h in range(24 * eu_sets.LOAD_DAYS))
                                    if i is not None)
                        if snow7 >= eu_sets.PWL_LOAD_CM or wind5 or rain7 >= eu_sets.RAIN_H:
                            v1 = True
                            fire_asp["V1 layer"].add(aspect)
                    if s.get("M1d"):
                        v1 = True
                for g in got:
                    n[g] += 1
                n["pwl_old"] += pl
                n["pwl_v1"] += v1
                n["m4_old"] += old_m4
                n["m4_free"] += free_any
            if not seen:
                continue

            def key(pwl_n, ws_n):
                dd = {g: n[g] for g in OTHER if n[g]}
                if pwl_n:
                    dd["persistent_weak_layers"] = pwl_n
                if ws_n:
                    dd["wind_slab"] = ws_n
                return lw.cell_key(dd)
            yield lv, {"ref": key(n["pwl_old"], n["m4_old"]), "0": key(n["pwl_old"], n["m4_free"]),
                       "V1": key(n["pwl_v1"], 0), "_id": p["id"], "_named": named, "_asps": asps or None,
                       "_snow": snow, "_fire": {"M4 10 m": n["m4_old"] > 0, "M4 free": n["m4_free"] > 0,
                                               "V1 layer": n["pwl_v1"] > 0}, "_fasp": fire_asp}


def rule_rates(days: list, rule: str) -> str:
    ws = [k for _lv, k in days if k["_named"]]
    ot = [k for _lv, k in days if not k["_named"] and k["_snow"]]
    f1 = 100 * sum(k["_fire"][rule] for k in ws) / max(1, len(ws))
    f2 = 100 * sum(k["_fire"][rule] for k in ot) / max(1, len(ot))
    nm = nn = om = on = 0
    for k in ws:
        if not k["_asps"]:
            continue
        for asp in asg.AZIMUTHS:
            hit = asp in k["_fasp"][rule]
            if asp in k["_asps"]:
                nn, nm = nn + 1, nm + hit
            else:
                on, om = on + 1, om + hit
    a3 = f"{100 * nm / nn:.0f} vs {100 * om / on:.0f} %" if nn else "no aspects"
    return f"{f1:.0f} % / {f2:.0f} % | {a3}"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(EU, "wind-layers.md"))
    a = ap.parse_args()
    build = list(region_days(2024, None))
    judge = list(region_days(2025, os.path.join(EU, "model-perslope")))
    tables = {"ref": lw.build([(lv, k["ref"]) for lv, k in build])}
    tables["0"] = tables["ref"]  # (0): the 10 m table read with the free-air M4
    tables["V1"] = lw.build([(lv, k["V1"]) for lv, k in build])
    rows = (("gr-v1: 10 m M4 in the level", "ref", "M4 10 m"), ("(0) free-air M4 in the level", "0", "M4 free"),
            ("V1-lite: free-air wind loads weak layers, M4 not in the level", "V1", "V1 layer"))
    lines = ["# Wind loading on weak layers: V1 (lite), against gr-v1 and (0)", "",
             f"Built on 2024-25 ({len(build)} region-days), judged on 2025-26 slope by slope ({len(judge)}); "
             "tuning regions, Apennines left out. Rule columns: the variant's own rule (M4, or the wind-loaded weak "
             "layer) on wind-slab region-days / on other snow days (>= 5 mm in 72 h); named vs other aspects on "
             "wind-slab days. Level: % of level-3+ days missed / % of level 1-2 over-warned / % exact.", "",
             "| Season | Country | Variant | 1. Wind-slab days / other snow days | 2. Named vs other aspects | 3. Level (2025-26) |",
             "|---|---|---|---|---|---|"]
    for season, days in (("2024-25", build), ("2025-26", judge)):
        for c in NAMED + ("all named",):
            sub = [(lv, k) for lv, k in days if (country(k["_id"]) == c if c in NAMED else country(k["_id"]) in NAMED)]
            if not sub:
                continue
            for label, v, rule in rows:
                lvs = "-"
                if season == "2025-26":
                    m = lw.measure([(lv, lw.estimate(tables[v], k[v])) for lv, k in sub])
                    lvs = f"{m['missed']:.1f} / {m['over']:.1f} / {m['exact']:.1f} % (level 3+: {m['n3']})"
                lines.append(f"| {season} | {c} | {label} | {rule_rates(sub, rule)} | {lvs} |")
    m_all = {v: lw.measure([(lv, lw.estimate(tables[v], k[v])) for lv, k in judge]) for _l, v, _r in rows}
    lines += ["", "All tuning regions, 2025-26 (incl. countries without wind-slab labels): "
              + "; ".join(f"{lab.split(':')[0]} {m_all[v]['missed']:.1f} / {m_all[v]['over']:.1f} / {m_all[v]['exact']:.1f} %"
                          for lab, v, _r in rows)]
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
