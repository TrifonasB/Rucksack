# Rucksack — European phase: danger-headline variants on development data.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Compares ways to combine the frozen signals into the danger headline, on development seasons only
(round 3: 2021-22 to 2023-24), before round 3's versions are frozen. Uses eu_score's definitions
(labels, danger level, "fires on any slope-point"); changes only which signals count and how many.

  Per region-setup-day variants: flagged when at least k signals of the set fire.
  Setup-agreement variants: unit is the region-day; flagged when at least 2 model setups with data
    that day are flagged (with k = 1). In 2021-23 there are two setups, so this means both.
  Headline criterion (method, section 3): level 3+ >= 80 % and level 1 at most half of that.

Usage:  .venv/Scripts/python trial/eu_headline.py --season 2021 2022 2023 --m3 M3c
"""

import argparse
import json
import os
import sys

from eu_round import EU, points, stations, variants
from eu_score import SET_BASE, danger, label_for, load_signals

DROP_DEAD = ("M1d", "M7a", "M14")  # hit rate ~ guard in every season scored


def collect(seasons: list[int]) -> list:
    """(season, region, day, setup, level, {signal: fired on any slope-point})"""
    out = []
    for season in seasons:
        with open(os.path.join(EU, "bulletins", f"labels-{season}.json"), encoding="utf-8") as f:
            labels = json.load(f)
        for p in points(season):
            lab = label_for(labels, p["id"])
            if not lab:
                continue
            slopes = [sid for sid, *_x in stations(p)]
            for name, *_r in variants(season):
                sig = load_signals(p, season, name)
                if sig is None:
                    continue
                for day, entry in lab.items():
                    if day[5:7] in ("10", "11"):
                        continue
                    per = [sig.get(sid, {}).get(day) for sid in slopes]
                    if not any(v is not None for v in per):
                        continue
                    keys = {k for v in per if v for k, x in v.items() if x is True}
                    out.append((season, p["id"], day, name, danger(entry, p["elevations"]), keys))
    return out


def rates(flags: list) -> tuple:
    hi = [f for lv, f in flags if lv is not None and lv >= 3]
    l1 = [f for lv, f in flags if lv == 1]
    h = 100.0 * sum(hi) / len(hi) if hi else float("nan")
    l = 100.0 * sum(l1) / len(l1) if l1 else float("nan")
    return h, l, len(hi), len(l1)


def per_setup(rows, sset, k):
    return [(lv, sum(1 for s in sset if s in keys) >= k) for _se, _r, _d, _n, lv, keys in rows]


def agree(rows, sset, need=2):
    by = {}
    for se, r, d, _n, lv, keys in rows:
        e = by.setdefault((se, r, d), [lv, 0, 0])
        e[1] += 1
        e[2] += any(s in keys for s in sset)
    return [(lv, flagged >= min(need, n)) for lv, n, flagged in by.values()]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, nargs="+", required=True)
    ap.add_argument("--m3", required=True)
    a = ap.parse_args()
    rows = collect(a.season)
    full = SET_BASE + (a.m3,)
    lean = tuple(s for s in full if s not in DROP_DEAD)
    no22 = tuple(s for s in lean if s != "A22")
    cases = [
        ("A. current: any of " + ", ".join(full), lambda rs: per_setup(rs, full, 1)),
        ("B. without M1d, M7a, M14", lambda rs: per_setup(rs, lean, 1)),
        ("C. B without A-22", lambda rs: per_setup(rs, no22, 1)),
        ("D. current set, at least 2 signals", lambda rs: per_setup(rs, full, 2)),
        ("E. B set, at least 2 signals", lambda rs: per_setup(rs, lean, 2)),
        ("F. current set, 2 setups agree (region-day)", lambda rs: agree(rs, full)),
        ("G. B set, 2 setups agree (region-day)", lambda rs: agree(rs, lean)),
    ]
    head = "| Variant | Pooled: level 3+ / level 1 | Pass | " + " | ".join(
        f"{s}-{(s + 1) % 100:02d}" for s in a.season) + " |"
    print(f"# Danger-headline variants, development seasons {a.season} (M3 = {a.m3})\n")
    print(head)
    print("|---|---|---|" + "---|" * len(a.season))
    for label, fn in cases:
        h, l, nh, nl = rates(fn(rows))
        ok = "yes" if h >= 80 and l <= h / 2 else "no"
        seas = []
        for s in a.season:
            hs, ls, *_x = rates(fn([r for r in rows if r[0] == s]))
            seas.append(f"{hs:.0f} / {ls:.0f} %")
        print(f"| {label} | {h:.0f} / {l:.0f} % (n = {nh} / {nl}) | {ok} | " + " | ".join(seas) + " |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
