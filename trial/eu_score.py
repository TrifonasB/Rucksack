# Rucksack — European phase: scoring signals against EAWS bulletins per region-day.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "European phase method", sections 3 and 4.

  Unit: a region-day for one model setup (region x setup x day), 1 Dec - 30 Apr, with a bulletin.
  Hit: the bulletin names one of the signal's EAWS problems, and the signal fires on at least one
    of the region's slope-points inside that problem's aspects and elevation band.
  Guard: the signal's fire rate (any slope-point) on region-days naming none of its problems.
  Aspect contrast: on problem days that name aspects, the share of slope-points firing on the
    named aspects against the others (inside the band).
  Danger headline: share of region-days at level 3+ where at least one signal of the set fires on
    any slope-point, against the same on level-1 days. Since the round 3 freeze the set leaves out
    M1d, M7a and M14 (HEADLINE_DROP).
  Pass: hit >= 50 %, hit >= 2x guard, named > other; headline >= 80 % and level-1 share <= half.
  Final headline (frozen 2026-12-28 for the 2025-26 gold test; misses count more than false alarms):
    per region-day, flagged when any signal of the set fires in any model setup; pass when level 3+
    >= 90 %, level 4+ >= 98 % and level 1 at most two-thirds of the level 3+ rate (final_headline).

Usage:  .venv/Scripts/python trial/eu_score.py --season 2021 [2022 ...] [--m3 M3c] [--out runs/eu/score-2021.md]
        Several seasons are pooled (development); --m3 fixes the frozen M3 version (test seasons).
"""

import argparse
import json
import os
import sys

from eu_round import EU, points, stations, variants, case_dir

LEVEL = {"low": 1, "moderate": 2, "considerable": 3, "high": 4, "very_high": 5}
TREELINE = 2000
MAP = {
    "M1": ("new_snow", "wind_slab", "persistent_weak_layers"),
    "M1d": ("new_snow", "wind_slab", "persistent_weak_layers"),
    "M2": ("new_snow",),
    "M3": ("wet_snow", "gliding_snow"), "M3a": ("wet_snow", "gliding_snow"),
    "M3b": ("wet_snow", "gliding_snow"), "M3c": ("wet_snow", "gliding_snow"),
    "M5": ("new_snow",), "M5r": ("new_snow",),
    "M6": ("persistent_weak_layers",), "A22": ("persistent_weak_layers",),
    "M7": ("persistent_weak_layers", "wet_snow"), "M7a": ("persistent_weak_layers", "wet_snow"),
    "M14": ("wet_snow", "gliding_snow"),
    # off-the-shelf comparison (fixed 2026-12-29; eu_round.py docstring)
    "AVnap": ("new_snow", "wind_slab"), "AVpap": ("persistent_weak_layers",),
    "AVdap": ("persistent_weak_layers",), "AVwap": ("wet_snow", "gliding_snow"),
    "P77": ("new_snow", "wind_slab", "persistent_weak_layers"), "LWCi": ("wet_snow", "gliding_snow"),
}
# headline sets compared under the same final rule (any setup flags the region-day)
COMPARE = {"Ours (frozen variant I)": None,  # = HEADLINE_BASE + the chosen M3
           "AVAPRO as shipped (any problem)": ("AVnap", "AVpap", "AVdap", "AVwap"),
           "Literature indices (P77 or LWCi)": ("P77", "LWCi")}
OLD = ("M1", "M3", "M7")  # test 6 versions, shown for comparison only
M3_VERSIONS = ("M3a", "M3c", "M3b")  # order = simplest first (method: tie-break)
SET_BASE = ("M1d", "M2", "M5", "M5r", "M6", "M7a", "M14", "A22")  # + the chosen M3 version
# Round 3 freeze (variant B, chosen on 2021-24 pooled): the headline leaves out M1d, M7a and M14,
# which fire on low-danger days far more than they add on level 3+. They are still scored one by one.
HEADLINE_DROP = ("M1d", "M7a", "M14")
HEADLINE_BASE = tuple(k for k in SET_BASE if k not in HEADLINE_DROP)  # + the chosen M3 version


def num(b):
    if b is None:
        return None
    if str(b).lower() == "treeline":
        return TREELINE
    try:
        return float(b)
    except ValueError:
        return None


def in_band(z: int, lower, upper) -> bool:
    lo, up = num(lower), num(upper)
    return (lo is None or lo <= z) and (up is None or z < up)


def label_for(labels: dict, rid: str) -> dict:
    """The region's labels: its own id, else a parent id the bulletin used (e.g. FR-64 for FR-64-x)."""
    if rid in labels:
        return labels[rid]
    parents = [k for k in labels if rid.startswith(k + "-")]
    return labels[max(parents, key=len)] if parents else {}


def danger(entry: dict, elevations: list) -> int | None:
    vals = [(LEVEL.get(v), lo, up) for v, lo, up, _p in entry["ratings"] if LEVEL.get(v)]
    if not vals:
        return None
    inside = [lv for lv, lo, up in vals if any(in_band(z, lo, up) for z in elevations)]
    return max(inside or [lv for lv, *_x in vals])


def load_signals(p: dict, season: int, name: str) -> dict | None:
    path = os.path.join(case_dir(p, season, name), "output", "signals.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def score(seasons: list[int], setup: str | None = None) -> dict:
    """Pooled over the given seasons (round 2 develops on several); setup limits it to one model setup."""
    sigs = list(MAP)
    acc = {k: {"hit": 0, "n": 0, "g_fire": 0, "g_n": 0, "nam_f": 0, "nam_n": 0, "oth_f": 0, "oth_n": 0} for k in sigs}
    units = 0
    rows = []  # per region-setup-day: level and which signals fired anywhere (for the headline)
    for season in seasons:
        units += _score_season(season, sigs, acc, rows, setup)
    return {"acc": acc, "rows": rows, "units": units}


def _score_season(season: int, sigs: list, acc: dict, rows: list, setup: str | None = None) -> int:
    with open(os.path.join(EU, "bulletins", f"labels-{season}.json"), encoding="utf-8") as f:
        labels = json.load(f)
    units = 0
    for p in points(season):
        lab = label_for(labels, p["id"])
        if not lab:
            continue
        slopes = list(stations(p))
        for name, *_r in variants(season):
            if setup is not None and name != setup:
                continue
            sig = load_signals(p, season, name)
            if sig is None:
                continue
            for day, entry in lab.items():
                if day[5:7] in ("10", "11"):
                    continue
                per = {sid: sig.get(sid, {}).get(day) for sid, *_x in slopes}
                if not any(v is not None for v in per.values()):
                    continue  # the run has no profile for this day
                units += 1
                lv = danger(entry, p["elevations"])
                probs = [(t, lo, up, set(asp)) for t, lo, up, asp, _per in entry["problems"]]
                fired_any = {k: any((v or {}).get(k) for v in per.values()) for k in sigs}
                rows.append((lv, fired_any, (season, p["id"], day)))
                for k in sigs:
                    mine = [pr for pr in probs if pr[0] in MAP[k]]
                    if not mine:
                        acc[k]["g_n"] += 1
                        acc[k]["g_fire"] += fired_any[k]
                        continue
                    acc[k]["n"] += 1
                    hit = False
                    for _t, lo, up, asp in mine:
                        for sid, z, aspect, _azi in slopes:
                            if not in_band(z, lo, up):
                                continue
                            f = bool((per[sid] or {}).get(k))
                            named = not asp or aspect in asp
                            hit |= f and named
                            if asp and len(asp) < 8:
                                key = "nam" if aspect in asp else "oth"
                                acc[k][key + "_n"] += 1
                                acc[k][key + "_f"] += f
                    acc[k]["hit"] += hit
    return units


def pct(a, b):
    return 100.0 * a / b if b else float("nan")


def final_headline(rows: list, sset: tuple) -> dict:
    """Final freeze (2026-12-28): unit is the region-day, flagged when any setup flags it.
    Pass: level 3+ >= 90 %, level 4+ >= 98 %, level 1 at most two-thirds of the level 3+ rate."""
    by = {}
    for lv, f, key in rows:
        e = by.setdefault(key, [lv, False])
        e[1] |= any(f[k] for k in sset)
    days = list(by.values())
    c3 = [x for lv, x in days if lv is not None and lv >= 3]
    c4 = [x for lv, x in days if lv is not None and lv >= 4]
    c1 = [x for lv, x in days if lv == 1]
    h3, h4, l1 = pct(sum(c3), len(c3)), pct(sum(c4), len(c4)), pct(sum(c1), len(c1))
    return {"h3": h3, "h4": h4, "l1": l1, "n3": (sum(c3), len(c3)), "n4": (sum(c4), len(c4)),
            "n1": (sum(c1), len(c1)), "pass": h3 >= 90 and h4 >= 98 and l1 <= h3 * 2 / 3}


def report(seasons: list[int], out: str, m3: str | None = None) -> int:
    r = score(seasons)
    acc, rows = r["acc"], r["rows"]
    names = ", ".join(f"{s}-{(s + 1) % 100:02d}" for s in seasons)
    lines = [f"# European phase, season{'s' if len(seasons) > 1 else ''} {names}: signals against EAWS bulletins", "",
             f"Region-setup-days scored: {r['units']}.", "",
             "| Signal | 1. Hit rate (n) | Guard: fire rate without its problems (n) | 2. Hit ≥ 2× guard | "
             "3. Named vs other aspects | Pass |", "|---|---|---|---|---|---|"]
    res = {}
    for k, a in acc.items():
        hit, guard = pct(a["hit"], a["n"]), pct(a["g_fire"], a["g_n"])
        nam, oth = pct(a["nam_f"], a["nam_n"]), pct(a["oth_f"], a["oth_n"])
        c1, c2, c3 = hit >= 50, hit >= 2 * guard, (nam > oth) if a["nam_n"] and a["oth_n"] else True
        res[k] = (hit, guard, c2)
        tag = " (test 6 version)" if k in OLD else ""
        lines.append(f"| {k}{tag} | {hit:.0f} % ({a['n']}) | {guard:.0f} % ({a['g_n']}) | {'yes' if c2 else 'no'} "
                     f"| {nam:.0f} vs {oth:.0f} % | {'yes' if c1 and c2 and c3 else 'no'} |")
    ok = [k for k in M3_VERSIONS if res[k][2]]
    if m3:  # a test season: the frozen version, never re-chosen
        chosen, why = m3, "frozen before this season was opened"
    elif ok:
        chosen = max(ok, key=lambda k: (res[k][0], -M3_VERSIONS.index(k)))
        why = "meets criterion 2 with the highest hit rate"
    else:
        ratio = lambda k: res[k][0] / res[k][1] if res[k][1] else float("inf")
        chosen = max(M3_VERSIONS, key=lambda k: (ratio(k), -M3_VERSIONS.index(k)))
        why = "none meets criterion 2; highest ratio of hit rate to guard"
    lines += ["", f"**M3 version {'used' if m3 else 'chosen on these data'}: {chosen}** ({why})."]
    sset = HEADLINE_BASE + (chosen,)
    fh = final_headline(rows, sset)
    lines += ["", "## Final headline (frozen 2026-12-28 for the gold test; conservative: misses count most)", "",
              "A region-day is flagged when at least one signal of " + ", ".join(sset)
              + " fires on any slope-point in any model setup.", "",
              f"- Level 3+ region-days flagged: **{fh['h3']:.0f} %** ({fh['n3'][0]}/{fh['n3'][1]}); needs ≥ 90 %.",
              f"- Level 4+ region-days flagged: **{fh['h4']:.0f} %** ({fh['n4'][0]}/{fh['n4'][1]}); needs ≥ 98 %.",
              f"- Level 1 region-days flagged: **{fh['l1']:.0f} %** ({fh['n1'][0]}/{fh['n1'][1]}); "
              f"needs ≤ two-thirds of level 3+, here {fh['h3'] * 2 / 3:.0f} %.",
              f"- Pass (all three): **{'yes' if fh['pass'] else 'no'}**."]
    hi = [any(f[k] for k in sset) for lv, f, _key in rows if lv is not None and lv >= 3]
    lo1 = [any(f[k] for k in sset) for lv, f, _key in rows if lv == 1]
    by = {}
    for lv, _f, _key in rows:
        by[lv] = by.get(lv, 0) + 1
    h, l1 = pct(sum(hi), len(hi)), pct(sum(lo1), len(lo1))
    lines += ["", "## Rounds 1-3 headline, for reference (per region-setup-day; signals: " + ", ".join(sset)
              + "; left out since round 3: " + ", ".join(HEADLINE_DROP) + ")", "",
              f"- Level 3+ region-setup-days: at least one signal fires on **{h:.0f} %** ({sum(hi)}/{len(hi)}).",
              f"- Level 1: **{l1:.0f} %** ({sum(lo1)}/{len(lo1)}).",
              f"- Pass (≥ 80 %, level 1 at most half): {'yes' if h >= 80 and l1 <= h / 2 else 'no'}.",
              f"- Region-setup-days per danger level: {dict(sorted(by.items(), key=lambda x: (x[0] is None, x[0] or 0)))}."]
    if any(f.get("AVnap") or f.get("P77") for _lv, f, _key in rows):  # the comparison run's files
        lines += ["", "## Off-the-shelf comparison (fixed 2026-12-29), same final rule", "",
                  "Level 3+ / level 4+ / level 1 region-days flagged; pass = ≥ 90 %, ≥ 98 %, ≤ ⅔ of level 3+.", "",
                  "| Headline set | Pooled | Pass | " + " | ".join(f"{s}-{(s + 1) % 100:02d}" for s in seasons) + " |",
                  "|---|---|---|" + "---|" * len(seasons)]
        for label, ks in COMPARE.items():
            ks = ks or sset
            fp = final_headline(rows, ks)
            per = []
            for s in seasons:
                fs = final_headline([r for r in rows if r[2][0] == s], ks)
                per.append(f"{fs['h3']:.0f} / {fs['h4']:.0f} / {fs['l1']:.0f}{' ✓' if fs['pass'] else ''}")
            lines.append(f"| {label}: {', '.join(ks)} | {fp['h3']:.1f} / {fp['h4']:.1f} / {fp['l1']:.1f} % | "
                         f"{'yes' if fp['pass'] else 'no'} | " + " | ".join(per) + " |")
    setups = sorted({n for s in seasons for n, *_r in variants(s)})
    if len(setups) > 1:  # the same score split by model setup (a breakdown, not a new choice)
        lines += ["", "## Per setup (hit rate / guard; headline level 3+ / level 1)", "",
                  "| Setup | Days | " + " | ".join(SET_BASE + (chosen,)) + " | Headline |",
                  "|---|---|" + "---|" * (len(SET_BASE) + 2)]
        for name in setups:
            rs = score(seasons, name)
            cells = []
            for k in SET_BASE + (chosen,):
                a = rs["acc"][k]
                cells.append(f"{pct(a['hit'], a['n']):.0f} / {pct(a['g_fire'], a['g_n']):.0f} %")
            hi_s = [any(f[k] for k in sset) for lv, f, _key in rs["rows"] if lv is not None and lv >= 3]
            lo_s = [any(f[k] for k in sset) for lv, f, _key in rs["rows"] if lv == 1]
            lines.append(f"| {name} | {rs['units']} | " + " | ".join(cells)
                         + f" | {pct(sum(hi_s), len(hi_s)):.0f} / {pct(sum(lo_s), len(lo_s)):.0f} % |")
    text = "\n".join(lines) + "\n"
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, nargs="+", required=True, help="one or more; several are pooled")
    ap.add_argument("--m3", choices=M3_VERSIONS, help="the frozen M3 version (test seasons)")
    ap.add_argument("--out")
    a = ap.parse_args()
    tag = "-".join(str(s) for s in a.season)
    return report(a.season, a.out or os.path.join(EU, f"score-{tag}.md"), a.m3)


if __name__ == "__main__":
    raise SystemExit(main())
