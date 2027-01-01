# Rucksack — European phase: every rule set scored again with and without drift.
# Copyright (C) 2027 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "How the re-score is done" (fixed 2027-01-01, before scoring).

  Columns per set, all under the final rule (eu_score.final_headline):
    ref    the usual three setups without drift, 10 m wind
    nd10   ECMWF (iswr, +1.2 C) without drift, 10 m wind
    d10    ECMWF with drift, 10 m wind
    ndF    ECMWF without drift, free-air wind
    dF     ECMWF with drift, free-air wind
  Every column uses the same region-days: those the drift run covers.
  Free-air wind (ECMWF IFS 850-700 hPa at the band's height) replaces the 10 m wind in
    M4    >= 5 mm snow in the 72 h, then >= 3 h >= 7.7 m/s after the first snow hour, slopes within
          67.5 degrees of downwind (the drift small run's free-air M4)
    E3    >= 3 h >= 7.7 m/s in the 72 h (eu_sets)
    PWLl  through M4 (eu_sets)
    PWL   gr-v1's weak-layer rule with its "loaded by wind" test on the free-air wind; the profile is
          read again only for slopes where that test changes on some snow day (pwl-free.json, cached)
  Parts: 2024-25 and 2025-26 without the Apennines, the 11 unseen regions, the Apennines alone.
  AVAPRO's set is left out (its flags are not computed on the drift runs).

Usage:  .venv/Scripts/python trial/eu_drift_rescore.py [--workers 3] [--out runs/eu/drift-rescore.md]
"""

import argparse
import glob
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta

import asg_mechanisms as asg
import eu_round as er
import eu_score as es
import eu_sets as sets
from eu_wind_check import free_at, free_data
from eu_wind_fit import fires, in_lee

ECMWF = "ecmwf_ifs_iswr_p1.2"
WIND = (7.7, 3, 72)
DRIFT = os.path.join(er.EU, "model-drift")
# part -> (season, points file or None, folder without drift, Apennines: "out" | "only")
PARTS = [("2024-25", 2024, None, "model-perslope", "out"),
         ("2025-26", 2025, None, "model-perslope", "out"),
         ("11 unseen regions, 2025-26", 2025, "points-2025-holdout.json", "model-holdout", None),
         ("Apennines, 2024-25", 2024, None, "model-perslope", "only"),
         ("Apennines, 2025-26", 2025, None, "model-perslope", "only")]
RAW = es.load_signals
FREE = {"on": False}
_WX: dict = {}


def model_of(season: int) -> str:
    return next(v[1] for v in er.variants(season) if v[0] == ECMWF)


def wx_pair(p: dict, season: int, z: int) -> tuple[dict, dict]:
    """(10 m weather, the same with the free-air wind) at height z."""
    key = (p["id"], season, z)
    if key not in _WX:
        w10 = asg.weather_index(er.fetch(p, season, model_of(season), z))
        fws, fwd = free_at(free_data(p, season), z, w10["t"])
        _WX[key] = (w10, dict(w10, ws=fws, wd=fwd))
    return _WX[key]


def pwl_free(job: tuple) -> str:
    """Writes output/pwl-free.json for one region-setup: gr-v1's PWL with the free-air wind test."""
    root, pid, season, pts = job
    if pts:
        os.environ["RUCKSACK_EU_POINTS"] = pts
    else:  # a worker process is reused: clear what an earlier job set
        os.environ.pop("RUCKSACK_EU_POINTS", None)
    import gr_forecast as gr
    p = next(q for q in er.points(season) if q["id"] == pid)
    base = os.path.join(root, f"{pid}-{season}", ECMWF, "output")
    target = os.path.join(base, "pwl-free.json")
    if os.path.exists(target):
        return f"{pid}-{season} {os.path.basename(root)}: kept"
    with open(os.path.join(base, "signals.json"), encoding="utf-8") as f:
        sig = json.load(f)
    out, read = {}, 0
    for sid, z, _aspect, azi in er.stations(p):
        w10, wf = wx_pair(p, season, z)
        per, need = {}, []
        for day, s in (sig.get(sid) or {}).items():
            if not (s and s.get("snow")) or "PWL" not in s:
                continue
            when = datetime.fromisoformat(day) + timedelta(hours=9)
            lf = gr.weather_loaded(wf, when, azi)
            if lf == gr.weather_loaded(w10, when, azi):
                per[day] = bool(s["PWL"])
            else:
                need.append((day, when, lf))
        if need:
            pro = os.path.join(base, f"{sid}.pro")
            had = os.path.exists(pro)
            if er.unpack(pro):
                read += 1
                profs = er.snowpro.read_pro(pro, res="1h")[0]
                for day, when, lf in need:
                    per[day] = bool(gr.pwl_state(profs.get(when), when, lf)["active"])
                del profs
                if not had:
                    os.remove(pro)  # the .xz stays
        out[sid] = per
    with open(target + ".tmp", "w", encoding="utf-8") as f:
        json.dump(out, f)
    os.replace(target + ".tmp", target)
    return f"{pid}-{season} {os.path.basename(root)}: written ({read} profiles read)"


def load_raw(p: dict, season: int, name: str) -> dict | None:
    """The stored signals; with FREE on, M4 and PWL on the free-air wind (E3 and PWLl follow in eu_sets)."""
    sig = RAW(p, season, name)
    if sig is None or not FREE["on"]:
        return sig
    pf = os.path.join(er.case_dir(p, season, name), "output", "pwl-free.json")
    with open(pf, encoding="utf-8") as f:
        pw = json.load(f)
    az = {sid: (z, azi) for sid, z, _a, azi in er.stations(p)}
    for sid, days in sig.items():
        z, azi = az[sid]
        w10, wf = wx_pair(p, season, z)
        for day, s in days.items():
            if not s:
                continue
            if not s.get("snow"):
                s["M4"] = False
                continue
            ok, lee = fires(w10, wf["ws"], wf["wd"], datetime.fromisoformat(day) + timedelta(hours=9), *WIND)
            s["M4"] = bool(ok and in_lee(azi, lee))
            if "PWL" in s:
                s["PWL"] = pw[sid][day]
    return sig


def free_wind(p: dict, season: int, z: int, w: dict) -> dict:
    return wx_pair(p, season, z)[1] if FREE["on"] else w


def rows_for(root: str, season: int, setup: str | None, free: bool) -> list:
    os.environ["RUCKSACK_EU_MODEL"] = root
    FREE["on"] = free
    return es.score([season], setup)["rows"]


def cell(rows: list, ks: tuple, season: int) -> str:
    if not set(ks) <= sets.PRESENT.get(season, set()) or set(ks) & sets.MISSING.get(season, set()):
        return "n/a"
    fh = es.final_headline(rows, ks)
    if not fh["n3"][1]:
        return "-"
    return f"{fh['h3']:.1f} / {fh['h4']:.1f} / {fh['l1']:.1f}{' ✓' if fh['pass'] else ''}"


def lost(base: str, season: int, keys: set, apn: str | None) -> tuple[int, int]:
    """(slope-days in the ECMWF run without drift, of those with no drift value) on the scored days."""
    n = miss = 0
    for p in er.points(season):
        if (apn == "out" and p["id"] in sets.APENNINES) or (apn == "only" and p["id"] not in sets.APENNINES):
            continue
        pa = os.path.join(er.EU, base, f"{p['id']}-{season}", ECMWF, "output", "signals.json")
        pb = os.path.join(DRIFT, f"{p['id']}-{season}", ECMWF, "output", "signals.json")
        if not (os.path.exists(pa) and os.path.exists(pb)):
            continue
        with open(pa, encoding="utf-8") as f:
            a = json.load(f)
        with open(pb, encoding="utf-8") as f:
            b = json.load(f)
        for sid, days in a.items():
            for day, s in days.items():
                if s is None or (season, p["id"], day) not in keys:
                    continue
                n += 1
                miss += (b.get(sid) or {}).get(day) is None
    return n, miss


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--out", default=os.path.join(er.EU, "drift-rescore.md"))
    a = ap.parse_args()
    # 1. gr-v1's PWL on the free-air wind, for ECMWF with and without drift (cached per region-setup)
    jobs = []
    for _label, season, pts, base, _apn in PARTS:
        for d in glob.glob(os.path.join(DRIFT, f"*-{season}", ECMWF, "output", "signals.json")):
            pid = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(d))))[:-5]
            if pts:
                os.environ["RUCKSACK_EU_POINTS"] = pts
            else:
                os.environ.pop("RUCKSACK_EU_POINTS", None)
            if pid not in {q["id"] for q in er.points(season)}:
                continue
            for root in (os.path.join(er.EU, base), DRIFT):
                if os.path.exists(os.path.join(root, f"{pid}-{season}", ECMWF, "output", "signals.json")):
                    jobs.append((root, pid, season, pts))
    os.environ.pop("RUCKSACK_EU_POINTS", None)
    jobs = sorted(set(jobs))
    print(f"PWL on the free-air wind: {len(jobs)} region-setups", flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        for msg in ex.map(pwl_free, jobs):
            print(msg, flush=True)
    # 2. the scores
    es.MAP.update(sets.FIELD)
    es.MAP["ALWAYS"] = ()
    es.load_signals = sets.load_with_field
    sets._orig_load = load_raw
    sets.WIND_AT = free_wind
    table = [s for s in sets.SETS if not s[0].startswith("3.")]
    cols = ("Three setups, 10 m (reference)", "ECMWF no drift, 10 m", "ECMWF drift, 10 m",
            "ECMWF no drift, free air", "ECMWF drift, free air")
    out = ["# Every rule set with and without drift (2024-26)", "",
           "Level 3+ / level 4+ / level 1 region-days flagged (%); ✓ = passes the final rule (≥ 90, ≥ 98, "
           "level 1 ≤ ⅔ of level 3+). Every column on the same region-days (those the drift run covers). "
           "AVAPRO's set is left out (not computed on the drift runs). n/a = the set's rules are not in the files.", ""]
    for label, season, pts, base, apn in PARTS:
        if pts:
            os.environ["RUCKSACK_EU_POINTS"] = pts
        else:
            os.environ.pop("RUCKSACK_EU_POINTS", None)
        root = os.path.join(er.EU, base)
        runs = [rows_for(root, season, None, False), rows_for(root, season, ECMWF, False),
                rows_for(DRIFT, season, ECMWF, False), rows_for(root, season, ECMWF, True),
                rows_for(DRIFT, season, ECMWF, True)]

        def keep(r):
            return apn is None or (apn == "out") != (r[2][1] in sets.APENNINES)
        keys = {r[2] for r in runs[2] if keep(r)}
        runs = [[r for r in rs if r[2] in keys] for rs in runs]
        fh = es.final_headline(runs[2], ("ALWAYS",))
        n, miss = lost(base, season, keys, apn)
        out += [f"## {label}", "",
                f"{len(keys)} region-days: level 3+ {fh['n3'][1]}, level 4+ {fh['n4'][1]}, level 1 {fh['n1'][1]}. "
                f"Slope-days with no drift value (a run broke earlier): {miss} of {n} ({100 * miss / max(1, n):.1f} %).", "",
                "| Set | Rules | " + " | ".join(cols) + " |", "|---|---|" + "---|" * len(cols)]
        for name, ks in table:
            out.append(f"| {name} | {', '.join(ks)} | " + " | ".join(cell(rs, ks, season) for rs in runs) + " |")
        out.append("")
        print(f"{label}: done", flush=True)
    text = "\n".join(out) + "\n"
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
