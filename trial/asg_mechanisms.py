# Rucksack — ASG mechanisms on their bulletin days (M2-M7, M14, with M1 = A-26 and A-22).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Runs SNOWPACK through three full seasons (1 Oct - 30 Apr, 2023-24 to 2025-26) on six Greek
mountains, then computes each mechanism's model signal on every day, and compares the signals
with the Avalanche Safety in Greece bulletins (docs/sources/avalanche-safety-greece.md,
section 1). All candidates stay candidates whatever the result (D-39); this records evidence.

Fixed before the runs (decided 2026-12-01, defaults agreed with the author):
  Points: Olympus, Tymfi, Vardousia, Smolikas (N Pindus), Parnassos, Chelmos; 2,000 and 2,300 m;
    8 aspects; 30-degree slopes (38 for Tirol).
  Variants: ecmwf_ifs_iswr_p1.2 (best on Vardousia), icon_eu_iswr_p1.2, ecmwf_ifs_tirol_p1.2.
  Read at 09:00 UTC on the evaluation date (wet snow: highest value 09:00-15:00 UTC). The
  weather window is the 72 h before 09:00. Rain hour: precipitation >= 0.5 mm with T2m >= 1.2 C
  (the variants' rain line); snow: precipitation with T2m < 1.2 C.
  Signals, per slope:
    M1  (A-26) new snow on a fresh crust: the m1_crust.py outcome CRUST ONLY or FACETS.
    M2  rain then snow bonds: a rain hour followed by >= 5 mm of snow in the window, and no crust
        or persistent grain within 3 cm of the base of the snow younger than 3 days.
    M3  wet snow: thickness-weighted mean liquid water in the top 50 cm >= 1 % by volume
        (LWC index 0.33 of Mitterer et al. 2016's 3 %).
    M4  wind slab, weather only (no snow transport between slopes, A-11): >= 5 mm of snow in the
        window and >= 3 h of 10 m wind >= 7.7 m/s (A-18) at or after the first snow hour; fires on
        slopes within 67.5 degrees of the lee direction (vector-mean direction of those hours + 180).
    M5  new snow: snow younger than 3 days on the slope >= 30 cm (24 h amount also reported).
    M5r new-snow rate (ASG's "over 50 cm in 12 h"; added 2026-12-02 at the author's request, before
        any signals were computed): at some point in the 72 h before the reading (checked every 3 h),
        the snow younger than 12 h on the slope is >= 50 cm. The largest 12-h amount is stored too.
    M6  basal weak layer: persistent grain with punstable >= 0.77 whose bottom is in the lowest
        30 cm of the snowpack.
    M7  weak layer under a thick crust: a crust block >= 3 cm thick with a persistent-grain layer
        starting within 3 cm below it.
    M14 rain on snow: >= 3 rain hours in the window, with snow on the slope at its start.
    A22 persistent weak layer anywhere: persistent grain with punstable >= 0.77.
  Bulletin match: per bulletin and mechanism, the share of slope-points firing on the aspects ASG
  named, against the other aspects; where ASG named no aspect ("lee", "all"), the share overall.
  Quiet-day check: the share of slope-days with snow (1 Dec - 30 Apr) on which each signal fires.
  ASG posts irregularly, so this is a fire rate, not a false-alarm rate.

Usage:  .venv/Scripts/python trial/asg_mechanisms.py [--season 2023] [--mountain olympus] [--fetch-only]
        .venv/Scripts/python trial/asg_mechanisms.py --signals [--season 2023]
        .venv/Scripts/python trial/asg_mechanisms.py --report
"""

import argparse
import glob
import itertools
import json
import math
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

from m1_crust import assess, is_crust, layers
from vardousia_punstable import score
from vardousia_tirol import run_snowpack, tirol_ini
from vardousia_trial import API, HOURLY, ROOT, patch_ini, write_smet

RUN_DIR = os.path.join(ROOT, "runs", "asg")

# Summit coordinates: Olympus (Mytikas), Tymfi (Gamila) and Vardousia as in m1_crust.py; the rest
# from en.wikipedia (Smolikas; Mount Parnassus, Liakoura; Aroania (mountain), Psili Koryfi), read
# 2026-12-01. Model grids are 7-9 km, so summit-level precision is enough.
MOUNTAINS = {
    "olympus": ("OLY", 40.08556, 22.35861),
    "tymfi": ("TYM", 39.99722, 20.81389),
    "vardousia": ("VAR", 38.68441, 22.14478),
    "smolikas": ("SMO", 40.08972, 20.92611),
    "parnassos": ("PAR", 38.53583, 22.62417),
    "chelmos": ("CHE", 37.97389, 22.20694),
}
SEASONS = (2023, 2024, 2025)  # season starting 1 Oct of that year, ending 30 Apr of the next
# Extra seasons that can be run on request for case studies (e.g. Chelmos 2021-22), not part of test 6
EXTRA_SEASONS = (2021, 2022)
ELEVATIONS = (2000, 2300)
AZIMUTHS = {"N": 0.0, "NE": 45.0, "E": 90.0, "SE": 135.0, "S": 180.0, "SW": 225.0, "W": 270.0, "NW": 315.0}
# (name, model, longwave, rain threshold, tirol)
VARIANTS = [
    ("ecmwf_ifs_iswr_p1.2", "ecmwf_ifs", "iswr", "1.2", False),
    ("icon_eu_iswr_p1.2", "icon_eu", "iswr", "1.2", False),
    ("ecmwf_ifs_tirol_p1.2", "ecmwf_ifs", "tirol", "1.2", True),
]
SIGNALS = ("M1", "M2", "M3", "M4", "M5", "M5r", "M6", "M7", "M14", "A22")

RAIN_T, WET_MM = 1.2, 0.5
SNOW_MM, WIND_MS, WIND_HOURS, LEE_HALF = 5.0, 7.7, 3, 67.5
HN_CM, LWC_PCT, LWC_DEPTH = 30.0, 1.0, 50.0
HN12_CM, HN12_STEP_H = 50.0, 3
BASE_CM, THICK_CRUST_CM, NEAR_CM, PU = 30.0, 3.0, 3.0, 0.77
PERSISTENT = (4, 5, 6, 9)

ALL = None  # ASG named no aspect
GR = tuple(MOUNTAINS)
PINDUS = ("smolikas", "tymfi")
# id, evaluation date (start of the stated validity when later than the post), mountains,
# {signal: aspects ASG named, or ALL}. From section 1 of the ASG source file.
BULLETINS = [
    ("2024-02-12", "2024-02-12", PINDUS, {"M4": ("NE",), "M2": ALL, "M3": ALL}),
    ("2024-02-15", "2024-02-15", GR, {"M4": ("N", "NE"), "M3": ALL}),
    ("2024-03-06", "2024-03-06", ("olympus",), {"M1": ("N", "NE"), "M3": ALL, "M6": ("N", "NE"), "A22": ("N", "NE")}),
    ("2024-03-28", "2024-03-28", ("olympus",), {"M7": ("SW", "S", "SE"), "A22": ("SW", "S", "SE"),
                                                "M4": ("NE", "N", "NW"), "M3": ALL}),
    ("2024-04-18", "2024-04-18", PINDUS + ("olympus",), {"M5": ALL, "M5r": ALL, "M4": ALL, "M3": ALL, "M14": ALL,
                                                          "M6": ("N",), "A22": ("N",)}),
    ("2024-11-29", "2024-11-29", GR, {"M5": ALL, "M5r": ALL, "M4": ALL}),
    ("2024-12-08", "2024-12-08", GR, {"M4": ALL, "M3": ALL}),
    ("2024-12-27", "2024-12-27", ("olympus",), {"M6": ("NE",), "A22": ("NE",)}),
    ("2025-01-14", "2025-01-14", GR, {"M5": ALL, "M5r": ALL, "M4": ALL}),
    ("2025-03-14", "2025-03-19", ("tymfi", "smolikas", "vardousia"), {"M5": ALL, "M5r": ALL, "M4": ALL, "M3": ALL}),
    ("2026-01-04", "2026-01-04", GR, {"M6": ALL, "A22": ALL, "M3": ("SE", "S", "SW"), "M4": ("E",)}),
    ("2026-01-09", "2026-01-09", GR, {"M1": ("N", "NE", "E"), "M4": ("N", "NE", "E")}),
    ("2026-01-13", "2026-01-14", GR, {"M3": ("S", "SE", "SW"), "M4": ALL}),
    ("2026-01-23", "2026-01-24", GR, {"M3": ("E", "SE", "S", "SW", "W"), "A22": ("N", "NE", "NW"),
                                      "M1": ("N", "NE", "NW")}),
    ("2026-02-01", "2026-02-01", GR, {"M1": ("N", "NE", "NW"), "M4": ("N", "NE", "NW"), "M3": ALL}),
    ("2026-03-18", "2026-03-18", GR, {"M4": ("W", "SW"), "M5": ALL, "M5r": ALL, "A22": ("E", "NE"), "M3": ALL}),
    ("2026-04-03", "2026-04-03", GR, {"M5": ALL, "M5r": ALL, "M4": ALL}),
    ("2026-04-06", "2026-04-06", GR, {"M3": ALL}),
    ("2026-04-20", "2026-04-20", ("olympus",), {"M4": ALL, "M3": ALL}),
]


def season_of(day: date) -> int:
    return day.year if day.month >= 10 else day.year - 1


def span(season: int) -> tuple[str, str]:
    return f"{season}-10-01", f"{season + 1}-04-30"


# ---------------------------------------------------------------- run

def fetch(mountain: str, season: int, model: str, elevation: int) -> dict:
    _p, lat, lon = MOUNTAINS[mountain]
    cache = os.path.join(RUN_DIR, "cache")
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, f"{mountain}_{season}_{model}_{elevation}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    start, end = span(season)
    params = {"latitude": lat, "longitude": lon, "elevation": elevation, "start_date": start,
              "end_date": end, "hourly": HOURLY, "models": model, "timezone": "UTC", "wind_speed_unit": "ms"}
    for attempt in range(3):
        try:
            with urllib.request.urlopen(API + "?" + urllib.parse.urlencode(params), timeout=180) as resp:
                data = json.load(resp)
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(10)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    time.sleep(1)  # be gentle with the free API
    return data


def stations(mountain: str):
    prefix = MOUNTAINS[mountain][0]
    for z, (aspect, azi) in itertools.product(ELEVATIONS, AZIMUTHS.items()):
        yield f"{prefix}{z}{aspect}", z, aspect, azi


def run_case(mountain: str, season: int, snowpack: str) -> int:
    _prefix, lat, lon = MOUNTAINS[mountain]
    start, end_day = span(season)
    begin = (date.fromisoformat(start) + timedelta(days=1)).isoformat() + "T00:00"
    end = f"{end_day}T23:00"
    failures = 0
    for name, model, lw, rain, tirol in VARIANTS:
        base = os.path.join(RUN_DIR, f"{mountain}-{season}", name)
        smet_dir, sno_dir, ini_dir, out_dir = (os.path.join(base, d) for d in ("smet", "sno", "ini", "output"))
        if os.path.exists(os.path.join(base, "done")):
            print(f"{mountain}-{season} {name}: already run", flush=True)
            continue
        for d in (smet_dir, sno_dir, ini_dir, out_dir):
            os.makedirs(d, exist_ok=True)
        angle = 38.0 if tirol else 30.0
        ini, missing = None, 0
        for sid, z, _aspect, azi in stations(mountain):
            missing += write_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, z, azi, angle,
                                  fetch(mountain, season, model, z), with_ilwr=(lw == "cloud"),
                                  with_tau_cld=tirol, lat=lat, lon=lon)
            station = Station(sid, lat, lon, float(z), azi, angle, False)
            ini = write_ini(station, smet_dir, sno_dir, out_dir, ini_dir, wind_drift=False)
            write_sno(station, sno_dir, date.fromisoformat(start))
            patch_ini(ini, rain)
        run_ini = ini
        if tirol:
            run_ini = os.path.join(ini_dir, "tirol.ini")
            tirol_ini(run_ini, smet_dir, sno_dir, out_dir, ini)
        rc, errors = run_snowpack(snowpack, run_ini, out_dir, end, begin)
        status = "ok" if rc == 0 and not errors else f"FAILED (exit {rc}, {len(errors)} errors)"
        if status != "ok":
            # A crash, or a logged SNOWPACK error ("Temperature out of bound", "transportVapourMass"),
            # stops every station after it: rerun one station at a time, so the others run their full
            # season and the failing one keeps its profiles up to the error (the signals then skip the
            # days it has no profile for). Added 2026-12-02 after 9 ECMWF/Tirol runs stopped this way.
            crashed = []
            for sid, *_ in stations(mountain):
                with open(os.path.join(out_dir, f"snowpack-{sid}.log"), "w", encoding="utf-8") as lf:
                    r = subprocess.run([snowpack, "-b", begin, "-e", end, "-c", run_ini, "-s", sid],
                                       stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                       cwd=os.path.dirname(run_ini), timeout=7200).returncode
                if r != 0:
                    crashed.append(sid)
            status = f"crashed on {', '.join(crashed)}" if crashed else "ok (per station)"
        if status.startswith("ok") or status.startswith("crashed"):
            with open(os.path.join(base, "done"), "w", encoding="utf-8") as f:
                f.write(status + "\n")
        failures += not status.startswith("ok")
        print(f"{mountain}-{season} {name:21s} missing values={missing:5d}  {status}", flush=True)
        for e in errors[:3]:
            print("    ", e, flush=True)
    return failures


# ---------------------------------------------------------------- signals

def weather_index(data: dict) -> dict:
    h = data["hourly"]
    return {"t": {datetime.fromisoformat(t): i for i, t in enumerate(h["time"])},
            "ta": h["temperature_2m"], "p": h["precipitation"],
            "ws": h["wind_speed_10m"], "wd": h["wind_direction_10m"]}


def weather_signals(w: dict, when: datetime) -> dict:
    """Rain, snow and wind over the 72 h before `when`."""
    idx = [w["t"].get(when - timedelta(hours=k)) for k in range(72, 0, -1)]
    idx = [i for i in idx if i is not None]
    snow_mm, rain_hours, first_snow, rain_then_snow_mm, seen_rain = 0.0, 0, None, 0.0, False
    for i in idx:
        ta, p = w["ta"][i], w["p"][i] or 0.0
        if ta is None:
            continue
        if ta >= RAIN_T and p >= WET_MM:
            rain_hours += 1
            seen_rain = True
        elif ta < RAIN_T and p > 0:
            snow_mm += p
            if seen_rain:
                rain_then_snow_mm += p
            if first_snow is None and p >= WET_MM:
                first_snow = i
    u = v = 0.0
    transport = 0
    if first_snow is not None:
        for i in idx:
            if i >= first_snow and (w["ws"][i] or 0.0) >= WIND_MS and w["wd"][i] is not None:
                transport += 1
                u += math.sin(math.radians(w["wd"][i]))
                v += math.cos(math.radians(w["wd"][i]))
    lee = (math.degrees(math.atan2(u, v)) + 180.0) % 360.0 if transport else None
    return {"snow_mm": snow_mm, "rain_hours": rain_hours, "transport_hours": transport, "lee": lee,
            "rain_then_snow_mm": rain_then_snow_mm}


def lwc_top(p) -> float:
    """Thickness-weighted mean liquid water (% by volume) in the top LWC_DEPTH cm."""
    h = np.asarray(p.get("height", []), dtype=float)
    lwc = p.get("lwc")
    if h.size == 0 or lwc is None:
        return 0.0
    hs, total, w = h[-1], 0.0, 0.0
    for i in range(len(h) - 1, -1, -1):
        top, bot = hs - h[i], hs - (h[i - 1] if i > 0 else 0.0)
        if top >= LWC_DEPTH:
            break
        t = min(bot, LWC_DEPTH) - top
        total += t * float(lwc[i])
        w += t
    return total / w if w else 0.0


def is_persistent(code) -> bool:
    return int(code) // 100 in PERSISTENT


def profile_signals(profs: dict, when: datetime, wx: dict, azi: float) -> dict | None:
    p = profs.get(when)
    if p is None:
        return None
    if len(p.get("height", [])) == 0:
        return {"snow": False}
    ls = layers(p, when)
    hs = ls[-1]["bot"]
    fresh = lambda days: sum(l["bot"] - l["top"] for l in ls if not np.isnan(l["age"]) and l["age"] <= days)
    hn24, hn72 = fresh(1.0), fresh(3.0)
    s = {"snow": True, "hs": round(hs, 1), "hn24": round(hn24, 1), "hn72": round(hn72, 1)}

    s["M1"] = assess(p, when)["outcome"] in ("CRUST ONLY", "FACETS")

    # base of the snow younger than 3 days (contiguous from the surface)
    base = None
    for l in ls:
        if np.isnan(l["age"]) or l["age"] > 3.0:
            break
        base = l["bot"]
    near_base = base is not None and any(
        (is_crust(l["code"]) or is_persistent(l["code"])) and l["top"] < base + NEAR_CM and l["bot"] > base - NEAR_CM
        for l in ls)
    s["M2"] = base is not None and wx["rain_then_snow_mm"] >= SNOW_MM and not near_base

    s["lwc"] = round(max(lwc_top(q) for q in (profs.get(when.replace(hour=hr)) for hr in range(9, 16)) if q is not None), 2)
    s["M3"] = s["lwc"] >= LWC_PCT

    lee = wx["lee"]
    s["M4"] = (wx["snow_mm"] >= SNOW_MM and wx["transport_hours"] >= WIND_HOURS and lee is not None
               and abs((azi - lee + 180.0) % 360.0 - 180.0) <= LEE_HALF)
    s["M5"] = hn72 >= HN_CM

    # 12-hour rate: largest amount of snow younger than 12 h, over the 72 h before the reading
    hn12max = 0.0
    for k in range(0, 72 + 1, HN12_STEP_H):
        tk = when - timedelta(hours=k)
        pk = profs.get(tk)
        if pk is None or len(pk.get("height", [])) == 0:
            continue
        lk = layers(pk, tk)
        hn12max = max(hn12max, sum(l["bot"] - l["top"] for l in lk if not np.isnan(l["age"]) and l["age"] <= 0.5))
    s["hn12max"] = round(hn12max, 1)
    s["M5r"] = hn12max >= HN12_CM

    m7 = False
    i = 0
    while i < len(ls):
        if is_crust(ls[i]["code"]):
            j = i
            while j + 1 < len(ls) and is_crust(ls[j + 1]["code"]):
                j += 1
            top, bot = ls[i]["top"], ls[j]["bot"]
            if bot - top >= THICK_CRUST_CM and any(is_persistent(l["code"]) and bot - 1e-6 <= l["top"] < bot + NEAR_CM
                                                   for l in ls):
                m7 = True
            i = j + 1
        else:
            i += 1
    s["M7"] = m7

    before = profs.get(when - timedelta(hours=72))
    snow_before = before is not None and len(before.get("height", [])) > 0
    s["M14"] = wx["rain_hours"] >= 3 and snow_before

    s["M6"] = s["A22"] = False
    if any(is_persistent(l["code"]) for l in ls):
        h, g, pu = score(p)
        for k in range(len(h)):
            if is_persistent(g[k]) and np.isfinite(pu[k]) and pu[k] >= PU:
                s["A22"] = True
                if (h[k - 1] if k > 0 else 0.0) <= BASE_CM:
                    s["M6"] = True
    return s


def compute_signals(mountain: str, season: int) -> None:
    start, end = span(season)
    days = [date.fromisoformat(start) + timedelta(days=k) for k in range(2, 300)]
    days = [d for d in days if d <= date.fromisoformat(end)]
    for name, model, *_ in VARIANTS:
        out_dir = os.path.join(RUN_DIR, f"{mountain}-{season}", name, "output")
        target = os.path.join(out_dir, "signals.json")
        if os.path.exists(target) or not os.path.exists(os.path.join(os.path.dirname(out_dir), "done")):
            continue  # already computed, or the run hasn't finished
        wx = {z: weather_index(fetch(mountain, season, model, z)) for z in ELEVATIONS}
        result = {}
        for sid, z, _aspect, azi in stations(mountain):
            pro = os.path.join(out_dir, f"{sid}.pro")
            if not os.path.exists(pro):
                continue
            profs = snowpro.read_pro(pro, res="1h")[0]
            per_day = {}
            for d in days:
                when = datetime(d.year, d.month, d.day, 9)
                s = profile_signals(profs, when, weather_signals(wx[z], when), azi)
                if s is not None:
                    per_day[d.isoformat()] = s
            result[sid] = per_day
            del profs
        # numpy bools/numbers become plain JSON; write to a temp file first so a crash leaves no half file
        tmp = target + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(result, f, default=lambda o: o.item() if hasattr(o, "item") else str(o))
        os.replace(tmp, target)
        print(f"signals {mountain}-{season} {name}: {len(result)} slopes", flush=True)


# ---------------------------------------------------------------- report

def load_signals() -> dict:
    out = {}
    for path in glob.glob(os.path.join(RUN_DIR, "*-*", "*", "output", "signals.json")):
        variant = os.path.basename(os.path.dirname(os.path.dirname(path)))
        case = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(path))))
        with open(path, encoding="utf-8") as f:
            out[(case, variant)] = json.load(f)
    return out


def aspect_of(sid: str) -> str:
    return sid[7:]


def report() -> int:
    sig = load_signals()
    print("# Bulletin match: fired / slope-points (on aspects ASG named | on the others; or overall)")
    for bid, day, mountains, expected in BULLETINS:
        d = date.fromisoformat(day)
        season = season_of(d)
        print(f"\n## {bid} (read {day}) on {', '.join(mountains)}")
        for signal, aspects in expected.items():
            hit = tot = ohit = otot = 0
            by_var = {}
            for m, (name, *_r) in itertools.product(mountains, VARIANTS):
                for sid, per_day in sig.get((f"{m}-{season}", name), {}).items():
                    s = per_day.get(day)
                    if not s or not s.get("snow"):
                        continue
                    on = aspects is ALL or aspect_of(sid) in aspects
                    f = bool(s[signal])
                    if on:
                        hit, tot = hit + f, tot + 1
                        bv = by_var.setdefault(name, [0, 0])
                        bv[0] += f
                        bv[1] += 1
                    else:
                        ohit, otot = ohit + f, otot + 1
            pct = lambda a, b: f"{a}/{b} ({100 * a / b:.0f}%)" if b else "-"
            named = "overall" if aspects is ALL else "/".join(aspects)
            other = "" if aspects is ALL else f" | others {pct(ohit, otot)}"
            per_var = ", ".join(f"{k.split('_p')[0]} {v[0]}/{v[1]}" for k, v in by_var.items())
            print(f"  {signal:4s} {named:12s} {pct(hit, tot)}{other}   [{per_var}]")

    print("\n# Fire rate: share of slope-days with snow, 1 Dec - 30 Apr, all mountains and variants")
    bulletin_days = {day for _b, day, *_ in BULLETINS}
    print("season  " + "  ".join(f"{s:>5s}" for s in SIGNALS) + "   slope-days")
    for season in SEASONS:
        n, fires = 0, dict.fromkeys(SIGNALS, 0)
        for (case, _v), per_slope in sig.items():
            if not case.endswith(str(season)):
                continue
            for per_day in per_slope.values():
                for day, s in per_day.items():
                    d = date.fromisoformat(day)
                    if not s.get("snow") or (d.month in (10, 11)):
                        continue
                    n += 1
                    for k in SIGNALS:
                        fires[k] += bool(s[k])
        if n:
            print(f"{season}-{(season + 1) % 100:02d} " + "  ".join(f"{100 * fires[k] / n:4.0f}%" for k in SIGNALS)
                  + f"   {n}")
    print(f"(bulletin days in the window: {len(bulletin_days)})")
    return 0


def detail(spec: str) -> int:
    """Print one simulated profile, top down, with punstable, plus the day's signals.
    spec: CASE/VARIANT/STATION/YYYY-MM-DDTHH:MM, e.g. chelmos-2021/ecmwf_ifs_iswr_p1.2/CHE2300N/2022-02-05T09:00"""
    from m1_crust import grain
    case, variant, sid, when_s = spec.split("/")
    when = datetime.fromisoformat(when_s)
    pro = os.path.join(RUN_DIR, case, variant, "output", f"{sid}.pro")
    profs = snowpro.read_pro(pro, res="1h")[0]
    p = profs.get(when)
    if p is None or len(p.get("height", [])) == 0:
        print("no profile (no snow, or the run stopped before this time)")
        return 1
    pu = None
    try:
        _h, _g, pu = score(p)
    except Exception as e:  # noqa: BLE001 - diagnostics only
        print(f"(punstable not available: {e})")
    ls = layers(p, when)
    lwc = p.get("lwc")
    print(f"{spec}: HS {ls[-1]['bot']:.0f} cm. Top down: top-bottom cm, grain, age d, |gradient| K/m, LWC %, punstable")
    n = len(ls)
    for j, l in enumerate(ls):
        k = n - 1 - j  # index bottom-up
        pv = f"{pu[k]:.2f}" if pu is not None and np.isfinite(pu[k]) else "-"
        lw = f"{float(lwc[k]):.1f}" if lwc is not None else "-"
        tg = f"{abs(l['tgrad']):.0f}" if l["tgrad"] is not None else "-"
        print(f"  {l['top']:6.1f}-{l['bot']:6.1f}  {grain(l['code']):5s} {l['age']:6.1f}  {tg:>4}  {lw:>4}  {pv}")
    mountain = case.rsplit("-", 1)[0]
    season = int(case.rsplit("-", 1)[1])
    model = next(v[1] for v in VARIANTS if v[0] == variant)
    z = int(sid[3:7])
    azi = AZIMUTHS[sid[7:]]
    wx = weather_signals(weather_index(fetch(mountain, season, model, z)), when)
    s = profile_signals(profs, when, wx, azi)
    print("signals:", {k: s[k] for k in SIGNALS}, "| hn24", s["hn24"], "hn72", s["hn72"], "hn12max", s["hn12max"], "lwc", s["lwc"])
    print("weather 72 h:", {k: (round(v, 1) if isinstance(v, float) else v) for k, v in wx.items()})
    return 0


def case_slice(spec: str) -> int:
    """Per variant and day, which signals fire on how many of the 16 slopes of one mountain.
    spec: CASE/FIRST_DAY/LAST_DAY, e.g. parnassos-2025/2026-04-03/2026-04-06"""
    case, first, last = spec.split("/")
    d0, d1 = date.fromisoformat(first), date.fromisoformat(last)
    sig = load_signals()
    for (c, variant), stations in sorted(sig.items()):
        if c != case:
            continue
        print(f"## {case} {variant}")
        d = d0
        while d <= d1:
            day = d.isoformat()
            fired = {k: [] for k in SIGNALS}
            n = 0
            for sid, per_day in stations.items():
                s = per_day.get(day)
                if not s:
                    continue
                n += 1
                for k in SIGNALS:
                    if s.get(k):
                        fired[k].append(sid[3:])
            parts = [f"{k} {len(v)}" for k, v in fired.items() if v]
            print(f"  {day}  slopes {n:2d}:  " + (", ".join(parts) if parts else "nothing"))
            for k in ("M3", "M14", "M5r"):
                if fired[k] and len(fired[k]) < n:
                    print(f"      {k} on {' '.join(fired[k])}")
            d += timedelta(days=1)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snowpack", default=r"C:\Program Files\Snowpack\bin\snowpack.exe")
    ap.add_argument("--season", type=int, choices=SEASONS + EXTRA_SEASONS)
    ap.add_argument("--mountain", choices=sorted(MOUNTAINS))
    ap.add_argument("--fetch-only", action="store_true")
    ap.add_argument("--signals", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--detail", help="CASE/VARIANT/STATION/YYYY-MM-DDTHH:MM: print one profile and its signals")
    ap.add_argument("--slice", help="CASE/FIRST_DAY/LAST_DAY: signals per day on one mountain")
    args = ap.parse_args()
    if args.slice:
        return case_slice(args.slice)
    if args.detail:
        return detail(args.detail)
    if args.report:
        return report()
    seasons = [args.season] if args.season else list(SEASONS)
    mountains = [args.mountain] if args.mountain else list(MOUNTAINS)
    if args.signals:
        for season, m in itertools.product(seasons, mountains):
            compute_signals(m, season)
        return 0
    for season, m in itertools.product(seasons, mountains):
        for model in sorted({v[1] for v in VARIANTS}):
            for z in ELEVATIONS:
                fetch(m, season, model, z)
        print(f"fetched {m}-{season}", flush=True)
    if args.fetch_only:
        return 0
    failures = sum(run_case(m, season, args.snowpack) for season, m in itertools.product(seasons, mountains))
    print(f"done, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
