# Rucksack — European phase: the rule sets of docs/model-testing.md, scored side by side.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "Rule sets to compare" and "Holdouts for the tuning phase"
(both fixed 2026-12-30, before any of the new sets was scored).

  Every set under the final rule (eu_score.final_headline): a region-day is flagged when any rule of
  the set fires on any slope-point in any setup; pass = level 3+ >= 90 %, level 4+ >= 98 %, level 1
  <= 2/3 of level 3+.
  Field rules, computed here from the stored signals (hn72, hs, A22) and the cached weather at slope
  height (no SNOWPACK run):
    E3 wind with snow: hn72 >= 10 cm and 10 m wind >= 7.7 m/s for >= 3 h in the 72 h before 09:00 UTC.
    E4 warming or rain after snowfall: >= 10 cm new snow at the day's or the previous day's 09:00
       reading, and on the day either >= 3 rain hours (air above the setup's rain line, >= 0.5 mm/h)
       or a highest air temperature above 0 C and >= 5 C above the day before (days in UTC).
    E6 weak layers, north and thin snow: A22 on N, NE or NW with snow depth <= 100 cm.
  E1 = M5, E2 = M5r, E5 = M1d (stored).
  PWL-lite (PWLl): A22 and, in the 7 days to the reading, >= 20 cm of daily new snow (hn24), M4 on the
    day or the 4 before, or >= 3 rain hours: gr-v1's PWL without its depth window.
  Holdout A: the Apennine regions are left out unless --with-apennines (the end-of-phase score).
  A set whose rules are not in a season's signals (AVAPRO, P77, LWCi outside the slope-by-slope
  2025-26 run) is shown as n/a for that season, not as "never fires".

Usage:  .venv/Scripts/python trial/eu_sets.py --season 2021 2022 2023 2024 [--model-dir DIR]
            [--with-apennines] [--label "tuning"] --out runs/eu/sets-2021-24.md
"""

import argparse
import os
import sys
from datetime import datetime, timedelta

import eu_score as es
from eu_round import EU, fetch, variants

APENNINES = tuple(f"IT-MeteoMont-{r}" for r in ("10-2", "11-1", "11-2", "11-3", "11-5", "12-1", "13-3", "14-1"))
LOAD_CM, WIND_MS, WIND_H, RAIN_H, WET_MM, WARM_K, THIN_CM = 10.0, 7.7, 3, 3, 0.5, 5.0, 100.0
NORTH = ("N", "NE", "NW")
LOAD_DAYS, PWL_LOAD_CM = 7, 20.0  # PWL-lite, as gr-v1 (gr_forecast.py LOAD_DAYS, LOAD_CM)
FIELD = {"PWL": ("persistent_weak_layers",), "PWLl": ("persistent_weak_layers",), "E3": ("new_snow", "wind_slab"), "E4": ("wet_snow", "gliding_snow", "new_snow"),
         "E6": ("persistent_weak_layers",)}
OURS_I = es.HEADLINE_BASE + ("M3c",)
SETS = [
    ("1. Ours, frozen (variant I)", OURS_I),
    ("2. Ours, all signals (variant H)", es.SET_BASE + ("M3c",)),
    ("3. AVAPRO as shipped", ("AVnap", "AVpap", "AVdap", "AVwap")),
    ("4. Literature (P77, LWCi)", ("P77", "LWCi")),
    ("5. Field rules E1-E6", ("M5", "M5r", "E3", "E4", "M1d", "E6")),
    ("5b. Field rules without our numbers (E1, E2, E5)", ("M5", "M5r", "M1d")),
    ("6. Field rules, weather only (E1-E4)", ("M5", "M5r", "E3", "E4")),
    ("6b. Weather only without our numbers (E1, E2)", ("M5", "M5r")),
    ("7. Baseline: new snow only (M5)", ("M5",)),
    ("8. Baseline: always on", ("ALWAYS",)),
    ("9a. Hybrid: ours with gr-v1-lite", ("M2", "M5", "M5r", "PWLl", "M3c")),
    ("9b. Hybrid: ours with north thin weak layers", ("M2", "M5", "M5r", "E6", "M3c")),
    ("9c. Hybrid: ours plus wind and warming", OURS_I + ("E3", "E4")),
    ("9d. Hybrid: gr-v1-lite plus wind and warming", ("M2", "M5", "M5r", "PWLl", "M3c", "E3", "E4")),
    ("9e. Hybrid: 9d plus a basal weak layer at any time", ("M2", "M5", "M5r", "PWLl", "M3c", "E3", "E4", "M6")),
    ("10. gr-v1 headline", ("M2", "M5", "M5r", "PWL", "M3c")),
]
PRESENT: dict[int, set] = {}  # season -> signal keys found in its files
MISSING: dict[int, set] = {}  # season -> optional keys absent on some snow day
OPTIONAL = ("AVnap", "AVpap", "AVdap", "AVwap", "P77", "LWCi", "PWL")
_orig_load = es.load_signals
WIND_AT = None  # optional (p, season, z, weather) -> weather with another wind (the drift re-score's free air)


def _hours(w: dict, start: datetime, n: int) -> list[int]:
    return [i for i in (w["t"].get(start + timedelta(hours=k)) for k in range(n)) if i is not None]


def _tmax(w: dict, day: datetime) -> float | None:
    vals = [w["ta"][i] for i in _hours(w, day, 24) if w["ta"][i] is not None]
    return max(vals) if vals else None


def load_with_field(p: dict, season: int, name: str) -> dict | None:
    sig = _orig_load(p, season, name)
    if sig is None:
        return None
    v = next(x for x in variants(season) if x[0] == name)
    model, rain_t = v[1], float(v[3])
    import asg_mechanisms as asg
    wx = {}
    keys = PRESENT.setdefault(season, set())
    for sid, days in sig.items():
        z, aspect = int(sid[3:7]), sid[7:]  # <3-character prefix><elevation, 4 digits><aspect>
        if z not in wx:
            wx[z] = asg.weather_index(fetch(p, season, model, z))
            if WIND_AT is not None:
                wx[z] = WIND_AT(p, season, z, wx[z])
        w = wx[z]
        for day, s in days.items():
            if not s:
                continue
            keys.update(s)
            if s.get("snow"):  # a rule missing anywhere makes its sets n/a for the season
                MISSING.setdefault(season, set()).update(k for k in OPTIONAL if k not in s)
            s["ALWAYS"] = True
            if not s.get("snow"):
                s["E3"] = s["E4"] = s["E6"] = False
                continue
            d0 = datetime.fromisoformat(day)
            when = d0 + timedelta(hours=9)
            hn = s.get("hn72") or 0.0
            windy = sum((w["ws"][i] or 0.0) >= WIND_MS for i in _hours(w, when - timedelta(hours=72), 72))
            s["E3"] = hn >= LOAD_CM and windy >= WIND_H
            prev = days.get((d0 - timedelta(days=1)).date().isoformat()) or {}
            loaded = max(hn, prev.get("hn72") or 0.0) >= LOAD_CM
            rain = sum(w["ta"][i] is not None and w["ta"][i] >= rain_t and (w["p"][i] or 0.0) >= WET_MM
                       for i in _hours(w, d0, 24))
            t1, t0 = _tmax(w, d0), _tmax(w, d0 - timedelta(days=1))
            warm = t1 is not None and t0 is not None and t1 > 0.0 and t1 - t0 >= WARM_K
            s["E4"] = loaded and (rain >= RAIN_H or warm)
            s["E6"] = bool(s.get("A22")) and aspect in NORTH and (s.get("hs") or 0.0) <= THIN_CM
            # PWL-lite: A22 on a slope loaded in the 7 days to the reading (gr-v1 without its depth window)
            back = [days.get((d0 - timedelta(days=k)).date().isoformat()) or {} for k in range(LOAD_DAYS)]
            snow7 = sum(b.get("hn24") or 0.0 for b in back)
            wind5 = any(b.get("M4") for b in back[:LOAD_DAYS - 2])
            rain7 = sum(w["ta"][i] is not None and w["ta"][i] >= rain_t and (w["p"][i] or 0.0) >= WET_MM
                        for i in _hours(w, when - timedelta(days=LOAD_DAYS), 24 * LOAD_DAYS))
            s["PWLl"] = bool(s.get("A22")) and (snow7 >= PWL_LOAD_CM or wind5 or rain7 >= RAIN_H)
    keys.update(("E3", "E4", "E6", "PWLl", "ALWAYS"))
    return sig


def cell(rows: list, ks: tuple, seasons: list[int], dp: int = 0) -> str:
    if any(not set(ks) <= PRESENT.get(s, set()) or set(ks) & MISSING.get(s, set()) for s in seasons):
        return "n/a"
    fh = es.final_headline(rows, ks)
    if not fh["n3"][1]:
        return "-"
    out = f"{fh['h3']:.{dp}f} / {fh['h4']:.{dp}f} / {fh['l1']:.{dp}f}{' ✓' if fh['pass'] else ''}"
    if dp:  # pooled: the day counts behind the rates
        out += " ({}/{}, {}/{}, {}/{})".format(*fh["n3"], *fh["n4"], *fh["n1"])
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, nargs="+", required=True)
    ap.add_argument("--model-dir", help="model folder (default runs/eu/model)")
    ap.add_argument("--with-apennines", action="store_true", help="include holdout A (end-of-phase score only)")
    ap.add_argument("--only-apennines", action="store_true", help="holdout A alone (end-of-phase score only)")
    ap.add_argument("--points", help="another points file in runs/eu/regions (holdout B)")
    ap.add_argument("--sets", nargs="+", help="only these sets, by number (e.g. 1 9d 10)")
    ap.add_argument("--label", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.model_dir:
        os.environ["RUCKSACK_EU_MODEL"] = os.path.abspath(a.model_dir)
    if a.points:
        os.environ["RUCKSACK_EU_POINTS"] = a.points
    es.MAP.update(FIELD)
    es.MAP["ALWAYS"] = ()
    es.load_signals = load_with_field
    rows = es.score(a.season)["rows"]
    if a.only_apennines:
        rows = [r for r in rows if r[2][1] in APENNINES]
    elif not a.with_apennines:
        rows = [r for r in rows if r[2][1] not in APENNINES]
    sets = [s for s in SETS if not a.sets or s[0].split(".")[0] in a.sets]
    names = [f"{s}-{(s + 1) % 100:02d}" for s in a.season]
    where = os.environ.get("RUCKSACK_EU_MODEL", os.path.join(EU, "model"))
    lines = [f"# Rule sets, {', '.join(names)}{' (' + a.label + ')' if a.label else ''}", "",
             f"Model folder: `{os.path.relpath(where, EU)}`; Apennines (holdout A) "
             + ("only" if a.only_apennines else "included" if a.with_apennines else "left out")
             + (f"; points `{a.points}`" if a.points else "") + f"; {len(rows)} region-setup-days.", "",
             "Level 3+ / level 4+ / level 1 region-days flagged (%), any setup; ✓ = passes the final rule "
             "(≥ 90, ≥ 98, level 1 ≤ ⅔ of level 3+). n/a = the set's rules are not in that season's files.", "",
             "| Set | Rules | Pooled | " + " | ".join(names) + " |", "|---|---|---|" + "---|" * len(names)]
    for label, ks in sets:
        per = [cell([r for r in rows if r[2][0] == s], ks, [s]) for s in a.season]
        lines.append(f"| {label} | {', '.join(ks)} | {cell(rows, ks, a.season, 1)} | " + " | ".join(per) + " |")
    text = "\n".join(lines) + "\n"
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
