# Rucksack — M1 test: does SNOWPACK grow facets at the crust on the ASG M1 dates?
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Mechanism M1 of Avalanche Safety in Greece (docs/sources/avalanche-safety-greece.md): new snow
bonds poorly to a smooth ice crust. The literature explains the same instability with facets
growing at the crust. This test runs SNOWPACK over each M1 bulletin's season and reads, on the
bulletin date, the uppermost buried crust and the grains next to it.

Fixed before the results (decided 2026-12-01):
  - A facet is "at the crust" when a persistent-grain layer (FC, DH, SH, FCxr) lies within 3 cm
    of the crust, above or below, on the bulletin date (09:00 UTC).
  - Variants: the six that passed Vardousia (all ICON-EU; ECMWF with +1.2 C) and the Tirol setup.
  - Points: 2,000 and 2,300 m, N, NE and E slopes (where ASG placed the problem).

Outcomes per point, for the uppermost buried crust: FACETS (new snow on it, facets at it: the
facet rule A-22 covers M1), CRUST ONLY (new snow on it, no facets: M1 needs its own rule),
OLD CRUST (the snow on it is older than NEW_SNOW_DAYS: not the M1 situation), NO CRUST (model or
forcing problem).

Usage:  .venv/Scripts/python trial/m1_crust.py [--fetch-only] [--case ID] [--test]
        .venv/Scripts/python trial/m1_crust.py --report [--detail CASE/VARIANT/STATION/DATE]
"""

import argparse
import glob
import itertools
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

import numpy as np
from openavy.config_writer import write_ini, write_sno
from openavy.smet_reader import Station
from snowpacktools.snowpro import snowpro

from vardousia_trial import API, HOURLY, ROOT, patch_ini, write_smet
from vardousia_tirol import run_snowpack, tirol_ini

RUN_DIR = os.path.join(ROOT, "runs", "m1")

# Point coordinates: model grids are 7-9 km, so summit-level precision is enough.
CASES = {
    # 2024-03-06, Olympus: natural avalanche on the NE face of Stefani. Stefani has no published
    # coordinates; Mytikas (en.wikipedia, Mount Olympus) is about 300 m south of it.
    "olympus-2024": {"prefix": "OLY", "lat": 40.08556, "lon": 22.35861,
                     "start": "2023-10-01", "end": "2024-03-07", "dates": ["2024-03-06"]},
    # 2026-01-09, Greece, especially Epirus. Tymfi, summit Gamila (el.wikipedia, Τύμφη).
    "tymfi-2026": {"prefix": "TYM", "lat": 39.99722, "lon": 20.81389,
                   "start": "2025-10-01", "end": "2026-02-02", "dates": ["2026-01-09"]},
    # 2026-01-23 and 2026-02-01: Vardousia, where the field guide's data came from (accident point).
    "vardousia-2026": {"prefix": "VAR", "lat": 38.68441, "lon": 22.14478,
                       "start": "2025-10-01", "end": "2026-02-02", "dates": ["2026-01-23", "2026-02-01"]},
}
ELEVATIONS = (2000, 2300)
AZIMUTHS = {"N": 0.0, "NE": 45.0, "E": 90.0}
# (name, model, longwave, rain threshold, tirol)
VARIANTS = [
    ("icon_eu_iswr_p1.2", "icon_eu", "iswr", "1.2", False),
    ("icon_eu_iswr_m0.5", "icon_eu", "iswr", "-0.5", False),
    ("icon_eu_cloud_p1.2", "icon_eu", "cloud", "1.2", False),
    ("icon_eu_cloud_m0.5", "icon_eu", "cloud", "-0.5", False),
    ("ecmwf_ifs_iswr_p1.2", "ecmwf_ifs", "iswr", "1.2", False),
    ("ecmwf_ifs_cloud_p1.2", "ecmwf_ifs", "cloud", "1.2", False),
    ("ecmwf_ifs_tirol_p1.2", "ecmwf_ifs", "tirol", "1.2", True),
]
NEAR_CM = 3.0
# "New snow on the crust": everything above the crust fell within this many days (about one storm
# cycle). Added after the first report run, which counted crusts under weeks of old snow; the
# plan fixed beforehand asked for a crust "at the old surface, with new snow on top".
NEW_SNOW_DAYS = 7.0
PERSISTENT = (4, 5, 6, 9)  # FC, DH, SH, FCxr (first digit of the Swiss grain code)
NAMES = {1: "PP", 2: "DF", 3: "RG", 4: "FC", 5: "DH", 6: "SH", 7: "MF", 8: "IF", 9: "FCxr"}


# ---------------------------------------------------------------- run

def fetch(case: str, model: str, elevation: int) -> dict:
    c = CASES[case]
    cache = os.path.join(RUN_DIR, case, "cache")
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, f"{model}_{elevation}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    params = {"latitude": c["lat"], "longitude": c["lon"], "elevation": elevation,
              "start_date": c["start"], "end_date": c["end"], "hourly": HOURLY, "models": model,
              "timezone": "UTC", "wind_speed_unit": "ms"}
    with urllib.request.urlopen(API + "?" + urllib.parse.urlencode(params), timeout=120) as resp:
        data = json.load(resp)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    time.sleep(1)  # be gentle with the free API
    return data


def coverage(data: dict) -> tuple[int, int]:
    """(hours, hours with any missing value) over the variables SNOWPACK needs."""
    h = data["hourly"]
    keys = ("temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m",
            "shortwave_radiation", "cloud_cover")
    bad = sum(1 for i in range(len(h["time"])) if any(h[k][i] is None for k in keys))
    return len(h["time"]), bad


def run_case(case: str, snowpack: str, test: bool, only: set | None = None) -> int:
    c = CASES[case]
    begin = (date.fromisoformat(c["start"]) + timedelta(days=1)).isoformat() + "T00:00"
    end = ((date.fromisoformat(c["start"]) + timedelta(days=3)).isoformat() + "T23:00" if test
           else f"{c['end']}T23:00")
    failures = 0
    for name, model, lw, rain, tirol in VARIANTS:
        base = os.path.join(RUN_DIR, case, name)
        smet_dir, sno_dir, ini_dir, out_dir = (os.path.join(base, d) for d in ("smet", "sno", "ini", "output"))
        for d in (smet_dir, sno_dir, ini_dir, out_dir):
            os.makedirs(d, exist_ok=True)
        angle = 38.0 if tirol else 30.0
        ini = None
        missing = 0
        for z, (aspect, azi) in itertools.product(ELEVATIONS, AZIMUTHS.items()):
            sid = f"{c['prefix']}{z}{aspect}"
            missing += write_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, z, azi, angle,
                                  fetch(case, model, z), with_ilwr=(lw == "cloud"),
                                  with_tau_cld=tirol, lat=c["lat"], lon=c["lon"])
            station = Station(sid, c["lat"], c["lon"], float(z), azi, angle, False)
            ini = write_ini(station, smet_dir, sno_dir, out_dir, ini_dir, wind_drift=False)
            write_sno(station, sno_dir, date.fromisoformat(c["start"]))
            patch_ini(ini, rain)
        if tirol:
            run_ini = os.path.join(ini_dir, "tirol.ini")
            tirol_ini(run_ini, smet_dir, sno_dir, out_dir, ini)
        else:
            run_ini = ini
        if only and name not in only:
            continue
        rc, errors = run_snowpack(snowpack, run_ini, out_dir, end, begin)
        status = "ok" if rc == 0 and not errors else f"FAILED (exit {rc}, {len(errors)} errors)"
        if status != "ok" and not errors:
            # A crash (no logged error) stops every station after it: rerun one station at a time,
            # so the others still run and the crashing ones are named.
            crashed = []
            for z, aspect in itertools.product(ELEVATIONS, AZIMUTHS):
                sid = f"{c['prefix']}{z}{aspect}"
                log = os.path.join(out_dir, f"snowpack-{sid}.log")
                with open(log, "w", encoding="utf-8") as lf:
                    r = subprocess.run([snowpack, "-b", begin, "-e", end, "-c", run_ini, "-s", sid],
                                       stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                       cwd=os.path.dirname(run_ini), timeout=3600).returncode
                if r != 0:
                    crashed.append(sid)
            status = f"crashed on {', '.join(crashed)}" if crashed else "ok (per station)"
        failures += not status.startswith("ok")
        print(f"{case:15s} {name:21s} missing values={missing:5d}  {status}", flush=True)
        for e in errors[:3]:
            print("    ", e, flush=True)
    return failures


# ---------------------------------------------------------------- report

def grain(code: float) -> str:
    c = int(code)
    return "MFcr" if c == 772 else NAMES.get(c // 100, str(c))


def is_crust(code: float) -> bool:
    c = int(code)
    return c == 772 or c // 100 == 8


def profile_at(pro_path: str, when: datetime):
    """The profile at `when`, or None when the run stopped before it (a crashed station)."""
    profs, _meta, _header = snowpro.read_pro(pro_path, res="1h")
    earlier = [t for t in profs if t <= when]
    if not earlier or when - max(earlier) > timedelta(hours=1):
        return None
    return profs[max(earlier)]


def ages_days(p, when: datetime) -> list[float]:
    """Layer age in days. SNOWPACK writes code 0505 as an age or a date (PROF_AGE_OR_DATE);
    snowpacktools parses it as a date when it can, so whole-number ages come back as years < 1900."""
    v = p["element deposition date (ISO)"]
    if np.issubdtype(v.dtype, np.datetime64):
        years = v.astype("datetime64[Y]").astype(int) + 1970
        if (years < 1900).all():
            return [float(y) for y in years]
        return [float((np.datetime64(when, "D") - d) / np.timedelta64(1, "D")) for d in v]
    return [float(x) for x in v]


def layers(p, when: datetime) -> list[dict]:
    """Layers from the surface down, with depths (cm below the surface) of their top and bottom."""
    h = list(p.get("height", []))
    if not h:
        return []
    hs = h[-1]
    tg = p.get("temperature gradient (K m-1)")
    age = ages_days(p, when)
    out = []
    for i in range(len(h) - 1, -1, -1):
        bottom = h[i - 1] if i > 0 else 0.0
        out.append({"top": hs - h[i], "bot": hs - bottom, "code": p["grain type (Swiss Code F1F2F3)"][i],
                    "tgrad": float(tg[i]) if tg is not None else None,
                    "age": age[i]})
    return out


def assess(p, when: datetime) -> dict:
    """The uppermost buried crust and the grains within NEAR_CM of it."""
    if p is None:
        return {"outcome": "NO RUN"}
    ls = layers(p, when)
    if not ls:
        return {"outcome": "NO SNOW"}
    # contiguous crust blocks, top down
    blocks, cur = [], None
    for layer in ls:
        if is_crust(layer["code"]):
            if cur is None:
                cur = {"top": layer["top"], "bot": layer["bot"], "kinds": {grain(layer["code"])}}
            else:
                cur["bot"] = layer["bot"]
                cur["kinds"].add(grain(layer["code"]))
        elif cur is not None:
            blocks.append(cur)
            cur = None
    if cur is not None:
        blocks.append(cur)
    buried = [b for b in blocks if b["top"] > 0.5]
    hs = ls[-1]["bot"]
    if not buried:
        return {"outcome": "NO CRUST", "hs": hs, "surface_crust": bool(blocks)}
    b = buried[0]
    above, below, tgrads = set(), set(), []
    for layer in ls:
        if layer["bot"] <= b["top"] and layer["bot"] > b["top"] - NEAR_CM:
            side = above
        elif layer["top"] >= b["bot"] and layer["top"] < b["bot"] + NEAR_CM:
            side = below
        else:
            continue
        if int(layer["code"]) // 100 in PERSISTENT:
            side.add(grain(layer["code"]))
        if layer["tgrad"] is not None:
            tgrads.append(abs(layer["tgrad"]))
    on_top_age = max((l["age"] for l in ls if l["bot"] <= b["top"] and not np.isnan(l["age"])), default=0.0)
    any_facets_at_deeper = any(
        any(int(l["code"]) // 100 in PERSISTENT and
            (b2["top"] - NEAR_CM < l["bot"] <= b2["top"] or b2["bot"] <= l["top"] < b2["bot"] + NEAR_CM)
            for l in ls)
        for b2 in buried[1:])
    if on_top_age > NEW_SNOW_DAYS:
        outcome = "OLD CRUST"
    else:
        outcome = "FACETS" if (above or below) else "CRUST ONLY"
    return {"outcome": outcome, "hs": hs, "on_top_age": on_top_age,
            "snow_on_crust": b["top"], "crust_cm": b["bot"] - b["top"], "kinds": "+".join(sorted(b["kinds"])),
            "above": "+".join(sorted(above)) or "-", "below": "+".join(sorted(below)) or "-",
            "max_tgrad": max(tgrads) if tgrads else None, "deeper_facets": any_facets_at_deeper}


def report(detail: str | None) -> int:
    if detail:
        case, variant, sid, day = detail.split("/")
        when = datetime.fromisoformat(f"{day}T09:00")
        p = profile_at(os.path.join(RUN_DIR, case, variant, "output", f"{sid}.pro"), when)
        print(f"{detail} at 09:00 UTC, top down: top_cm bot_cm grain age_d tgrad_K/m")
        for layer in layers(p, when):
            print(f"  {layer['top']:6.1f} {layer['bot']:6.1f} {grain(layer['code']):5s} {layer['age']:6.1f} "
                  f"{layer['tgrad'] if layer['tgrad'] is not None else '':>8}")
        return 0
    print("case/date | variant | point | outcome | snow on crust, age of its oldest layer | crust | facets above / below | max |grad| near crust | facets at a deeper crust")
    for case, c in CASES.items():
        for day in c["dates"]:
            when = datetime.fromisoformat(f"{day}T09:00")
            counts = {}
            for name, *_ in VARIANTS:
                for pro in sorted(glob.glob(os.path.join(RUN_DIR, case, name, "output", "*.pro"))):
                    sid = os.path.basename(pro)[:-4]
                    a = assess(profile_at(pro, when), when)
                    counts[a["outcome"]] = counts.get(a["outcome"], 0) + 1
                    if "snow_on_crust" in a:
                        tg = f"{a['max_tgrad']:.0f}" if a["max_tgrad"] is not None else "?"
                        print(f"{case}/{day} | {name} | {sid} | {a['outcome']} | {a['snow_on_crust']:.0f} cm, "
                              f"oldest {a['on_top_age']:.1f} d | "
                              f"{a['crust_cm']:.1f} cm {a['kinds']} | {a['above']} / {a['below']} | {tg} K/m | "
                              f"{'yes' if a['deeper_facets'] else 'no'}")
                    else:
                        print(f"{case}/{day} | {name} | {sid} | {a['outcome']} | HS {a.get('hs', 0):.0f} cm")
            print(f"== {case}/{day}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snowpack", default=r"C:\Program Files\Snowpack\bin\snowpack.exe")
    ap.add_argument("--case", choices=sorted(CASES))
    ap.add_argument("--variants", default="", help="comma-separated variant names (default: all)")
    ap.add_argument("--fetch-only", action="store_true")
    ap.add_argument("--test", action="store_true", help="3 days only")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--detail", help="CASE/VARIANT/STATION/DATE, e.g. tymfi-2026/ecmwf_ifs_iswr_p1.2/TYM2300N/2026-01-09")
    args = ap.parse_args()
    if args.report or args.detail:
        return report(args.detail)
    cases = [args.case] if args.case else list(CASES)
    for case in cases:
        for model in sorted({v[1] for v in VARIANTS}):
            for z in ELEVATIONS:
                n, bad = coverage(fetch(case, model, z))
                print(f"fetched {case} {model} {z} m: {n} hours, {bad} with a missing value", flush=True)
    if args.fetch_only:
        return 0
    only = set(filter(None, args.variants.split(","))) or None
    failures = sum(run_case(case, args.snowpack, args.test, only) for case in cases)
    print(f"done, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
