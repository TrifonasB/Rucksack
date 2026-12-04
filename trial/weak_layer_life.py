# Rucksack — how long do the model's persistent weak layers last, and when are they "active"?
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Descriptive only (no pass criteria; asked for 2026-12-03 before a dormant/active rule is designed).
Reads test 6's SNOWPACK runs (ECMWF and ICON-EU, +1.2 C; 6 mountains x 3 seasons x 16 slopes).

Per slope and day (09:00, 1 Dec - 30 Apr), every persistent-grain layer (FC, DH, SH, FCxr) is kept with
its formation day (= its identity across days), depth below the surface, grain, punstable, temperature
gradient and the age of the oldest snow above it. A22 layers are those with punstable >= 0.77.

Questions:
  A  How long does an A22 layer last (first to last day it qualifies)?
  B  Does punstable fall as a persistent layer ages?
  C  Which grains and gradients make up the A22 layer-days?
  D  How deep are A22 layers?
  E  How often is an A22 layer "active" by four exploratory conditions (placeholders, not a rule):
       buried   the snow above it is all <= 7 days old (recently buried)
       load     >= 10 cm of snow younger than 3 days on the slope
       warm     test 6's M3 (wet top 50 cm) or M14 (rain on snow)
       reach    the layer's top is <= 100 cm below the surface (needed for every active layer)
     and how that changes the fire rate and the A22 bulletin-day match.

Usage:  .venv/Scripts/python trial/weak_layer_life.py --collect [--workers 8]
        .venv/Scripts/python trial/weak_layer_life.py --report
"""

import argparse
import glob
import itertools
import json
import os
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, datetime, timedelta

import numpy as np
from snowpacktools.snowpro import snowpro

from asg_mechanisms import (ALL, BULLETINS, MOUNTAINS, PU, RUN_DIR, SEASONS, VARIANTS, aspect_of, is_persistent,
                            span, stations)
from m1_crust import layers
from vardousia_punstable import score
from vardousia_trial import ROOT

OUT_DIR = os.path.join(ROOT, "runs", "asg-weak")
RUN_VARIANTS = [v for v in VARIANTS if not v[4]]
BURIED_D, LOAD_CM, REACH_CM, OLD_D = 7.0, 10.0, 100.0, 14.0  # exploratory placeholders


def collect(mountain: str, season: int, name: str) -> str:
    target = os.path.join(OUT_DIR, f"{mountain}-{season}", f"{name}.json")
    if os.path.exists(target):
        return f"{mountain}-{season} {name}: already collected"
    out_dir = os.path.join(RUN_DIR, f"{mountain}-{season}", name, "output")
    with open(os.path.join(out_dir, "signals.json"), encoding="utf-8") as f:
        sig = json.load(f)
    start, end = span(season)
    days = [date(season, 12, 1) + timedelta(days=k) for k in range(0, 152)]
    days = [d for d in days if d <= date.fromisoformat(end)]
    result = {}
    for sid, _z, _aspect, _azi in stations(mountain):
        pro = os.path.join(out_dir, f"{sid}.pro")
        if not os.path.exists(pro) or sid not in sig:
            continue
        profs = snowpro.read_pro(pro, res="1h")[0]
        per_day = {}
        for d in days:
            when = datetime(d.year, d.month, d.day, 9)
            p, s = profs.get(when), sig[sid].get(d.isoformat())
            if p is None or not s or not s.get("snow"):
                continue
            ls = layers(p, when)
            n = len(ls)
            pl = {}
            if any(is_persistent(l["code"]) for l in ls):
                _h, g, pu = score(p)
                for k in range(n):
                    if not is_persistent(g[k]):
                        continue
                    lay = ls[n - 1 - k]  # score is bottom-up, layers() top-down
                    if np.isnan(lay["age"]):
                        continue
                    key = (d - timedelta(days=round(lay["age"]))).isoformat()
                    above = [x["age"] for x in ls[:n - 1 - k] if not np.isnan(x["age"])]
                    rec = [round(lay["top"], 1), int(g[k]) // 100, round(float(pu[k]), 3) if np.isfinite(pu[k]) else None,
                           round(abs(lay["tgrad"]), 1) if lay["tgrad"] is not None else None,
                           round(max(above), 1) if above else 0.0]
                    old = pl.get(key)
                    if old is None or (rec[2] or 0) > (old[2] or 0):
                        pl[key] = rec
            per_day[d.isoformat()] = {"hn72": s.get("hn72", 0.0), "M3": bool(s.get("M3")), "M14": bool(s.get("M14")),
                                      "A22": bool(s.get("A22")), "pl": pl}
        result[sid] = per_day
        del profs
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(result, f)
    os.replace(tmp, target)
    return f"{mountain}-{season} {name}: {len(result)} slopes"


def collect_all(workers: int) -> None:
    jobs = list(itertools.product(MOUNTAINS, SEASONS, [v[0] for v in RUN_VARIANTS]))
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(collect, *j) for j in jobs]
        for k, fu in enumerate(as_completed(futs), start=1):
            print(f"[{k}/{len(jobs)}] {fu.result()}", flush=True)


# ---------------------------------------------------------------- report

def q(v, p):
    return float(np.percentile(v, p)) if len(v) else float("nan")


def active(day: dict) -> dict:
    """Which exploratory conditions hold for the day's A22 layers within reach."""
    weak = [r for r in day["pl"].values() if r[2] is not None and r[2] >= PU]
    reach = [r for r in weak if r[0] <= REACH_CM]
    c = {"A22": bool(weak), "reach": bool(reach),
         "buried": any(r[4] <= BURIED_D for r in reach),
         "load": bool(reach) and day["hn72"] >= LOAD_CM,
         "warm": bool(reach) and (day["M3"] or day["M14"])}
    c["active"] = c["buried"] or c["load"] or c["warm"]
    return c


def report(out_path: str) -> int:
    data = {}
    for path in glob.glob(os.path.join(OUT_DIR, "*-*", "*.json")):
        data[(os.path.basename(os.path.dirname(path)), os.path.basename(path)[:-5])] = json.load(open(path, encoding="utf-8"))
    L = ["# Persistent weak layers in test 6's runs: lifetime, healing, depth, activity (descriptive)", "",
         "ECMWF and ICON-EU (+1.2 °C), 6 mountains × 3 seasons × 16 slopes, 09:00, 1 Dec – 30 Apr. "
         "A22 layer: persistent grain with punstable ≥ 0.77. A layer's identity is its formation day.", ""]

    # A + B: per layer identity
    life, pu_by_age, end_alive, n_layers = [], defaultdict(list), 0, 0
    grains, grads, depth_top = defaultdict(int), [], []
    for (case, _v), per_slope in data.items():
        season = int(case.split("-")[1])
        last_day = max((d for s in per_slope.values() for d in s), default=None)
        for sid, per_day in per_slope.items():
            seen = defaultdict(list)  # key -> [(day, rec)]
            for d, day in sorted(per_day.items()):
                shallowest = None
                for key, rec in day["pl"].items():
                    seen[key].append((d, rec))
                    if rec[2] is not None and rec[2] >= PU:
                        grains[rec[1]] += 1
                        if rec[3] is not None:
                            grads.append(rec[3])
                        shallowest = rec[0] if shallowest is None else min(shallowest, rec[0])
                if shallowest is not None:
                    depth_top.append(shallowest)
            for key, recs in seen.items():
                q_days = [d for d, r in recs if r[2] is not None and r[2] >= PU]
                if not q_days:
                    continue
                n_layers += 1
                first, last = date.fromisoformat(q_days[0]), date.fromisoformat(q_days[-1])
                life.append((last - first).days + 1)
                if q_days[-1] == last_day:
                    end_alive += 1
                for d, r in recs:
                    age = (date.fromisoformat(d) - first).days
                    if age >= 0 and r[2] is not None:
                        pu_by_age[min(age // 7, 12)].append(r[2])
    life = np.array(life)
    L += ["## A. How long does an A22 layer last?", "",
          f"{n_layers} layers (slope × formation day). Days from first to last day at punstable ≥ 0.77:", "",
          f"- median {q(life, 50):.0f}, 75th percentile {q(life, 75):.0f}, 90th {q(life, 90):.0f}, longest {life.max() if len(life) else 0}",
          f"- lasting ≥ 30 days: {100 * (life >= 30).mean():.0f} %; ≥ 60 days: {100 * (life >= 60).mean():.0f} %; "
          f"≥ 90 days: {100 * (life >= 90).mean():.0f} %",
          f"- still qualifying on the last day of the record (30 Apr or the run's end): {100 * end_alive / max(n_layers, 1):.0f} %", "",
          "## B. Does punstable fall as the layer ages?", "",
          "punstable of persistent layers (any value), by weeks since the layer first reached 0.77:", "",
          "| Weeks since | Layer-days | Median punstable | Share ≥ 0.77 |", "|---|---|---|---|"]
    for w in sorted(pu_by_age):
        v = np.array(pu_by_age[w])
        L.append(f"| {w}{'+' if w == 12 else ''} | {len(v)} | {np.median(v):.2f} | {100 * (v >= PU).mean():.0f} % |")
    tot = sum(grains.values()) or 1
    names = {4: "FC facets", 5: "DH depth hoar", 6: "SH surface hoar", 9: "FCxr rounding facets"}
    L += ["", "## C. Grains and temperature gradient of A22 layer-days", ""]
    L += [f"- {names.get(k, k)}: {100 * v / tot:.0f} %" for k, v in sorted(grains.items())]
    g = np.array(grads)
    L += [f"- |temperature gradient| (K/m): median {q(g, 50):.0f}, 25th {q(g, 25):.0f}, 75th {q(g, 75):.0f}; "
          f"share ≥ 10 K/m: {100 * (g >= 10).mean():.0f} %", "",
          "## D. Depth of the shallowest A22 layer (cm below the surface)", "",
          f"- median {q(depth_top, 50):.0f}, 75th {q(depth_top, 75):.0f}, 90th {q(depth_top, 90):.0f}; "
          f"deeper than {REACH_CM:.0f} cm: {100 * (np.array(depth_top) > REACH_CM).mean():.0f} %", ""]

    # E: activity conditions, fire rate and bulletin match
    keys = ("A22", "reach", "buried", "load", "warm", "active")
    n, fired = 0, dict.fromkeys(keys, 0)
    fired_nofcxr = 0
    for per_slope in data.values():
        for per_day in per_slope.values():
            for day in per_day.values():
                n += 1
                c = active(day)
                for k in keys:
                    fired[k] += c[k]
                fired_nofcxr += any(r[2] is not None and r[2] >= PU and r[1] != 9 for r in day["pl"].values())
    L += ["## E. How often is an A22 layer active? (exploratory conditions, see script header)", "",
          f"Fire rate over {n} slope-days with snow:", "",
          "| Condition | Fire rate |", "|---|---|"]
    label = {"A22": "A22 as in test 6", "reach": "A22 within 100 cm", "buried": "… and buried ≤ 7 days ago",
             "load": "… and ≥ 10 cm new snow in 3 days", "warm": "… and wet surface or rain on snow",
             "active": "**active: within reach and (buried, load or warm)**"}
    L += [f"| {label[k]} | {100 * fired[k] / n:.1f} % |" for k in keys]
    L += [f"| A22 without FCxr | {100 * fired_nofcxr / n:.1f} % |", "",
          "A22 bulletin days (evaluation day as in test 6): fired on named aspects | others", "",
          "| Bulletin | Aspects | A22 | Active |", "|---|---|---|---|"]
    for bid, day, mountains, exp in BULLETINS:
        if "A22" not in exp:
            continue
        aspects = exp["A22"]
        season = date.fromisoformat(day).year if date.fromisoformat(day).month >= 10 else date.fromisoformat(day).year - 1
        cnt = {k: [0, 0, 0, 0] for k in ("A22", "active")}
        for m, (name, *_r) in itertools.product(mountains, RUN_VARIANTS):
            for sid, per_day in data.get((f"{m}-{season}", name), {}).items():
                dd = per_day.get(day)
                if not dd:
                    continue
                c = active(dd)
                on = aspects is ALL or aspect_of(sid) in aspects
                for k in cnt:
                    if on:
                        cnt[k][0] += c[k]
                        cnt[k][1] += 1
                    else:
                        cnt[k][2] += c[k]
                        cnt[k][3] += 1
        cell = lambda a, b: f"{100 * a / b:.0f} %" if b else "–"
        named = "all" if aspects is ALL else "/".join(aspects)
        L.append(f"| {bid} | {named} | " + " | ".join(
            f"{cell(v[0], v[1])}" + ("" if aspects is ALL else f" \\| {cell(v[2], v[3])}") for v in cnt.values()) + " |")
    # F: old persistent grains (any punstable) woken by load or warming, the "dormant layer" reading
    def old_woken(day: dict) -> dict:
        old = [r for r in day["pl"].values() if r[1] != 9 and r[0] <= REACH_CM and r[4] > OLD_D]
        return {"old": bool(old), "woken": bool(old) and (day["hn72"] >= LOAD_CM or day["M3"] or day["M14"])}
    n2, f2 = 0, {"old": 0, "woken": 0}
    for per_slope in data.values():
        for per_day in per_slope.values():
            for day in per_day.values():
                n2 += 1
                c = old_woken(day)
                for k in f2:
                    f2[k] += c[k]
    L += ["", f"## F. Old persistent grains woken up (exploratory): FC/DH/SH within {REACH_CM:.0f} cm, buried more than "
          f"{OLD_D:.0f} days, any punstable; woken = ≥ {LOAD_CM:.0f} cm new snow in 3 days, wet surface or rain", "",
          f"- present: {100 * f2['old'] / n2:.1f} % of slope-days; woken: {100 * f2['woken'] / n2:.1f} %", "",
          "| Bulletin | Aspects | Old grains present | Woken |", "|---|---|---|---|"]
    for bid, day, mountains, exp in BULLETINS:
        if "A22" not in exp and "M6" not in exp:
            continue
        aspects = exp.get("A22", exp.get("M6"))
        dd0 = date.fromisoformat(day)
        season = dd0.year if dd0.month >= 10 else dd0.year - 1
        cnt = {k: [0, 0, 0, 0] for k in ("old", "woken")}
        for m, (name, *_r) in itertools.product(mountains, RUN_VARIANTS):
            for sid, per_day in data.get((f"{m}-{season}", name), {}).items():
                dd = per_day.get(day)
                if not dd:
                    continue
                c = old_woken(dd)
                on = aspects is ALL or aspect_of(sid) in aspects
                for k in cnt:
                    i = 0 if on else 2
                    cnt[k][i] += c[k]
                    cnt[k][i + 1] += 1
        cell = lambda a, b: f"{100 * a / b:.0f} %" if b else "–"
        named = "all" if aspects is ALL else "/".join(aspects)
        L.append(f"| {bid} | {named} | " + " | ".join(
            f"{cell(v[0], v[1])}" + ("" if aspects is ALL else f" \\| {cell(v[2], v[3])}") for v in cnt.values()) + " |")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=os.path.join(OUT_DIR, "report.md"))
    a = ap.parse_args()
    if a.collect:
        collect_all(a.workers)
    if a.report:
        report(a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
