# Rucksack — European phase: SNOWPACK runs and signals at the comparison-region points.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "European phase method", sections 2 and 4 (fixed before any
bulletin was read). Reads no bulletin: scoring is in eu_score.py.

  Points: runs/eu/regions/points-<season>.json (eu_regions.py); 8 aspects at 2,000 m and, where
    the region reaches it, 2,300 m; 30 degrees (38 for Tirol).
  Setups in a season: ECMWF (longwave from shortwave, +1.2 C) and Tirol up to 2022-23; ICON-EU
    joins from 2023-24 (its first full season). Season 1 Oct - 30 Apr, as in test 6.
  Signals per slope-day, read at 09:00 UTC (wet snow 09:00-15:00 UTC), as test 6
    (asg_mechanisms.profile_signals) plus the European-phase versions:
    M1d  test 6's M1 (new snow <= 7 d on a buried crust) and all of: at least 10 cm of snow on the
         crust; the first snow on it fell no more than 3 days ago; the snow above it is dry; the
         crust was fresh: the surface layers down to the crust's thickness held liquid water at some
         hour in the 5 days before the first snow on it (before burial the crust was the surface).
    M3a  M3 today and on none of the 3 days before (first wetting).
    M3b  during the day, a persistent-grain layer or the layer just above a crust, with its top
         more than 10 cm below the surface, holds >= 1 % liquid water.
    M3c  M3 today and the day's highest 2 m temperature >= 3 C above the mean of the 3 days before.
    M7a  test 6's M7 and, during the day, the crust or the layer just above it holds >= 1 % water.
  "Dry" and "held liquid water" use 0.1 % by volume, to keep numerical traces out (an
  implementation value, set before any bulletin was read; "wet" stays test 6's 1 %).
  Off-the-shelf comparison (docs/model-testing.md, "Off-the-shelf comparison", fixed 2026-12-29
  before any of it was scored; published settings, nothing tuned on our data):
    AVnap / AVpap / AVdap / AVwap  AWSOME's AVAPRO (snowpacktools), template thresholds as shipped,
         station mode: non-persistent slab, persistent, deep persistent and wet-snow problem.
    P77  any layer with punstable >= 0.77 (Mayer et al. 2022), no grain-type condition, at 09:00.
    LWCi Mitterer et al. (ISSW 2013) LWC index, mean liquid water of the whole snowpack / 3 %
         by volume, >= 1 (completely wetted, the paper's maximum-instability value), at 12:00 UTC.

Usage:  .venv/Scripts/python trial/eu_round.py --season 2021 [--workers 6] [--signals-only]
"""

import argparse
import json
import os
import sys
import time
import traceback
import urllib.error
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from datetime import date, datetime, timedelta

import numpy as np
from openavy.config_writer import write_ini, write_sno
from openavy.smet_reader import Station
from snowpacktools.snowpro import snowpro

import asg_mechanisms as asg
from drift_run import run_watched
from m1_crust import assess, is_crust, layers
from vardousia_tirol import tirol_ini
from vardousia_trial import ROOT, patch_ini, write_smet

EU = os.path.join(ROOT, "runs", "eu")
SNOWPACK = r"C:\Program Files\Snowpack\bin\snowpack.exe"
ALL_VARIANTS = {v[0]: v for v in asg.VARIANTS}
ICON_FROM = 2023  # first full ICON-EU season in Open-Meteo (archive check, 2026-12-10)
TRACE, WET, LOAD_CM, EARLY_D, FRESH_D, DEEP_CM, WARM_K = 0.1, 1.0, 10.0, 3.0, 5.0, 10.0, 3.0
NEW = ("M1d", "M3a", "M3b", "M3c", "M7a")
MIN_FREE_GB = float(os.environ.get("RUCKSACK_MIN_FREE_GB", 40))  # no new region with less free disk (GitHub Actions: 5)
MIN_FREE_RAM_GB = 4.0  # adaptive workers: no new region below this much free memory (2026-12-30)


def free_ram_gb() -> float:
    if sys.platform != "win32":
        return float("inf")
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    s = Status()
    s.dwLength = ctypes.sizeof(Status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return s.ullAvailPhys / 2**30


def variants(season: int) -> list:
    names = ["ecmwf_ifs_iswr_p1.2", "ecmwf_ifs_tirol_p1.2"] + (["icon_eu_iswr_p1.2"] if season >= ICON_FROM else [])
    return [ALL_VARIANTS[n] for n in names]


def points(season: int) -> list[dict]:
    # RUCKSACK_EU_POINTS: another points file (holdout B), set in main
    name = os.environ.get("RUCKSACK_EU_POINTS", f"points-{season}.json")
    with open(os.path.join(EU, "regions", name), encoding="utf-8") as f:
        pts = json.load(f)["points"]
    for k, p in enumerate(sorted(pts, key=lambda q: q["id"])):  # 3-character station prefix
        p["prefix"] = "E" + np.base_repr(k, 36).rjust(2, "0")
    return pts


def fetch(p: dict, season: int, model: str, z: int) -> dict:
    """Same request as asg_mechanisms.fetch, at the region's point."""
    asg.MOUNTAINS[p["id"]] = (p["prefix"], p["lat"], p["lon"])
    saved = asg.RUN_DIR
    asg.RUN_DIR = EU  # cache under runs/eu/cache
    try:
        for attempt in range(8):
            try:
                return asg.fetch(p["id"], season, model, z)
            except OSError as e:  # rate limits (429) and dropped connections: wait and retry
                if (isinstance(e, urllib.error.HTTPError) and e.code != 429) or attempt == 7:
                    raise
                print(f"{type(e).__name__} at {p['id']} {model} {z} m: waiting", flush=True)
                time.sleep(600 if attempt >= 2 else 70)
    finally:
        asg.RUN_DIR = saved


def stations(p: dict):
    for z in p["elevations"]:
        for aspect, azi in asg.AZIMUTHS.items():
            yield f"{p['prefix']}{z}{aspect}", z, aspect, azi


def case_dir(p: dict, season: int, name: str) -> str:
    # RUCKSACK_EU_MODEL: another model folder (a check run); set in main, inherited by the workers
    return os.path.join(os.environ.get("RUCKSACK_EU_MODEL", os.path.join(EU, "model")), f"{p['id']}-{season}", name)


def run_sp(cmd: list, log: str) -> tuple[int, list[str]]:
    """SNOWPACK with test 8c's watch: killed 30 s after an [E] line if it hangs, or at the time limit."""
    rc = run_watched(cmd, log, os.path.dirname(cmd[cmd.index("-c") + 1]))
    with open(log, encoding="utf-8", errors="replace") as lf:
        return rc, [ln.strip() for ln in lf if ln.startswith("[E]")]


def run_point(p: dict, season: int, only: str | None = None, per_slope: bool = False) -> str:
    start, end_day = asg.span(season)
    begin = (date.fromisoformat(start) + timedelta(days=1)).isoformat() + "T00:00"
    end = f"{end_day}T23:00"
    lines = []
    for name, model, lw, rain, tirol in variants(season):
        if only is not None and name != only:
            continue
        base = case_dir(p, season, name)
        smet_dir, sno_dir, ini_dir, out_dir = (os.path.join(base, d) for d in ("smet", "sno", "ini", "output"))
        if os.path.exists(os.path.join(base, "done")):
            lines.append(f"{name}: already run")
            continue
        for d in (smet_dir, sno_dir, ini_dir, out_dir):
            os.makedirs(d, exist_ok=True)
        angle = 38.0 if tirol else 30.0
        ini = None
        for sid, z, _aspect, azi in stations(p):
            write_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, z, azi, angle, fetch(p, season, model, z),
                       with_ilwr=(lw == "cloud"), with_tau_cld=tirol, lat=p["lat"], lon=p["lon"])
            st = Station(sid, p["lat"], p["lon"], float(z), azi, angle, False)
            ini = write_ini(st, smet_dir, sno_dir, out_dir, ini_dir, wind_drift=False)
            write_sno(st, sno_dir, date.fromisoformat(start))
            patch_ini(ini, rain)
        run_ini = ini
        if tirol:
            run_ini = os.path.join(ini_dir, "tirol.ini")
            tirol_ini(run_ini, smet_dir, sno_dir, out_dir, ini)
        if per_slope:  # each slope its own process from the start (round 3 note): no all-slopes run to lose
            status = "per slope"
        else:
            rc, errors = run_sp([SNOWPACK, "-b", begin, "-e", end, "-c", run_ini], os.path.join(out_dir, "snowpack.log"))
            status = "ok" if rc == 0 and not errors else f"FAILED (exit {rc}, {len(errors)} errors)"
        if status != "ok":  # as test 6: one slope's error stops the others, so rerun slope by slope
            crashed = []
            for sid, *_x in stations(p):
                r, e = run_sp([SNOWPACK, "-b", begin, "-e", end, "-c", run_ini, "-s", sid],
                              os.path.join(out_dir, f"snowpack-{sid}.log"))
                if r != 0 or e:
                    crashed.append(sid)
            status = f"stopped early on {', '.join(crashed)}" if crashed else "ok (per slope)"
        with open(os.path.join(base, "done"), "w", encoding="utf-8") as f:
            f.write(status + "\n")  # a failed run keeps its profiles up to the error, as in test 6
        lines.append(f"{name}: {status}")
    return f"{p['id']}-{season}: " + "; ".join(lines)


# ---------------------------------------------------------------- new signal versions

def lwc_down(p) -> list[float]:
    """Liquid water (% vol) per layer, surface first (matching m1_crust.layers)."""
    lwc = p.get("lwc")
    return [] if lwc is None else [float(x) for x in list(lwc)[::-1]]


def m1d(profs: dict, when: datetime) -> bool:
    p = profs.get(when)
    a = assess(p, when)
    if a["outcome"] not in ("CRUST ONLY", "FACETS"):
        return False
    if a["snow_on_crust"] < LOAD_CM or a["on_top_age"] > EARLY_D:
        return False
    ls, lw = layers(p, when), lwc_down(p)
    if any(w > TRACE for l, w in zip(ls, lw) if l["bot"] <= a["snow_on_crust"] + 1e-6):
        return False  # the snow on the crust isn't dry
    burial = when - timedelta(days=a["on_top_age"])
    depth = max(a["crust_cm"], 1.0)
    t = burial - timedelta(days=FRESH_D)
    t = t.replace(minute=0, second=0, microsecond=0)
    while t <= burial:
        q = profs.get(t)
        if q is not None and len(q.get("height", [])):
            if any(w > TRACE for l, w in zip(layers(q, t), lwc_down(q)) if l["top"] < depth):
                return True
        t += timedelta(hours=1)
    return False


def day_hours(profs: dict, when: datetime):
    for hr in range(9, 16):
        q = profs.get(when.replace(hour=hr))
        if q is not None and len(q.get("height", [])):
            yield q, when.replace(hour=hr)


def m3b(profs: dict, when: datetime) -> bool:
    for q, t in day_hours(profs, when):
        ls, lw = layers(q, t), lwc_down(q)
        for j, (l, w) in enumerate(zip(ls, lw)):
            above_crust = j + 1 < len(ls) and is_crust(ls[j + 1]["code"])
            if l["top"] > DEEP_CM and w >= WET and (asg.is_persistent(l["code"]) or above_crust):
                return True
    return False


def m7a(profs: dict, when: datetime, m7: bool) -> bool:
    if not m7:
        return False
    for q, t in day_hours(profs, when):
        ls, lw = layers(q, t), lwc_down(q)
        i = 0
        while i < len(ls):
            if is_crust(ls[i]["code"]):
                j = i
                while j + 1 < len(ls) and is_crust(ls[j + 1]["code"]):
                    j += 1
                top, bot = ls[i]["top"], ls[j]["bot"]
                thick = bot - top >= asg.THICK_CRUST_CM
                facets = any(asg.is_persistent(l["code"]) and bot - 1e-6 <= l["top"] < bot + asg.NEAR_CM for l in ls)
                wet = any(w >= WET for w in lw[i:j + 1]) or (i > 0 and lw[i - 1] >= WET)
                if thick and facets and wet:
                    return True
                i = j + 1
            else:
                i += 1
    return False


def tmax_by_day(data: dict) -> dict:
    out: dict = {}
    for t, ta in zip(data["hourly"]["time"], data["hourly"]["temperature_2m"]):
        if ta is not None:
            d = t[:10]
            out[d] = max(out.get(d, -99.0), ta)
    return out


AVAPRO_INI = os.path.join(ROOT, "vendor", "awsome", "snowpacktools", "snowpacktools", "avapro",
                          "config-files", "avapro_template.ini")


def avapro_flags(pro: str, smet: str, season: int, work: str) -> dict:
    """AVAPRO as shipped (template thresholds), per day: {iso day: {AVnap, AVpap, AVdap, AVwap}}.
    Station mode, as in vardousia_avapro.py. An AVAPRO failure leaves the slope without flags."""
    import configparser
    import contextlib
    import io

    import pandas as pd
    from snowpacktools.avapro import find_aps, post_process_aps
    start, end = asg.span(season)
    cfg = configparser.ConfigParser()
    cfg.read(AVAPRO_INI)
    a = cfg["AVAPRO"]
    a["SNP_DIR"], a["OUTPUT_DIR"] = os.path.dirname(pro), work
    a["DATE_OPERA"], a["initilization_type"] = end, "station"
    a["season_start"] = (date.fromisoformat(start) + timedelta(days=1)).isoformat()
    a["season_end"] = end
    os.makedirs(work, exist_ok=True)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            _m, df, _meta = find_aps.find_aps(cfg, pro, smet)
            df = post_process_aps.assign_aps(df, cfg)
    except Exception as e:  # noqa: BLE001 - report and go on, as the runner does
        print(f"AVAPRO failed on {os.path.basename(pro)}: {type(e).__name__}: {e}", flush=True)
        return {}

    def one(r, col):
        try:
            return bool(r.get(col) == 1)
        except (TypeError, ValueError):
            return False
    out = {}
    for _i, r in df.iterrows():
        d = pd.to_datetime(r["dy"]).date().isoformat()
        out[d] = {"AVnap": one(r, "napex_sele"), "AVpap": one(r, "papex_sele"),
                  "AVdap": one(r, "dapex_isrel_red"), "AVwap": one(r, "wapex_sele")}
    return out


def p77(p) -> bool:
    """Mayer et al. (2022): any layer with punstable >= 0.77, whatever its grain type."""
    _h, _g, pu = asg.score(p)
    return bool(np.any(np.isfinite(pu) & (np.asarray(pu, dtype=float) >= 0.77)))


def lwc_index(p) -> float | None:
    """Mitterer et al. (2013): thickness-weighted mean liquid water of the whole snowpack / 3 % vol."""
    h = np.asarray(p.get("height", []), dtype=float) if p else np.array([])
    lwc = p.get("lwc") if p else None
    if h.size == 0 or lwc is None:
        return None
    thick = np.diff(np.concatenate(([0.0], h)))
    return float(np.sum(thick * np.asarray(lwc, dtype=float)) / h[-1] / 3.0) if h[-1] > 0 else None


# Rules versions whose weak-layer rule (pwl_state, weather_loaded) is gr-v1's. gr-v1.1 (commit 7a9e592)
# moved M4 to the free-air wind and only stores the layer's depth and grain in pwl_state; weather_loaded
# keeps the 10 m wind, so PWL is unchanged (checked 2026-12-31). gr-v1.2 (commit 3d8ee32) adds level 1
# and "no rating" on quiet bands only; pwl_state and weather_loaded are untouched (checked 2026-12-31,
# after the AVAPRO rerun's control region on GitHub Actions came out without PWL).
PWL_AS_GR_V1 = ("gr-v1", "gr-v1.1", "gr-v1.2")


def _gr_v1():
    """gr-v1's weak-layer rule (commit dd309d4, trial/gr_forecast.py), used as it is (rule set 10,
    docs/model-testing.md, fixed 2026-12-30). None for a rules version not checked to keep it: PWL is
    then left out of the signals (set 10 n/a), rather than stopping the region (2026-12-31)."""
    import gr_forecast as gr
    if gr.RULES not in PWL_AS_GR_V1:
        return None
    return gr.pwl_state, gr.weather_loaded


def pwl(profs: dict, when: datetime, wx_z: dict, azi: float) -> bool | None:
    """gr-v1 PWL: a persistent weak layer within reach (top 20-94 cm deep, 150 cm after 50 cm of new
    snow) and loaded in the last 7 days (20 cm of new snow, wind loading on the slope or rain)."""
    rule = _gr_v1()
    if rule is None:
        return None
    pwl_state, weather_loaded = rule
    return bool(pwl_state(profs.get(when), when, weather_loaded(wx_z, when, azi))["active"])


def add_pwl(p: dict, season: int, name: str) -> bool:
    """Adds PWL to an existing signals.json (no other key changes). True if the file was updated."""
    base = case_dir(p, season, name)
    target = os.path.join(base, "output", "signals.json")
    if not os.path.exists(target):
        return False
    with open(target, encoding="utf-8") as f:
        result = json.load(f)
    if all("PWL" in s for days in result.values() for s in days.values() if s and s.get("snow")):
        return False
    model = next(v[1] for v in variants(season) if v[0] == name)
    wx = {z: asg.weather_index(fetch(p, season, model, z)) for z in p["elevations"]}
    for sid, z, _aspect, azi in stations(p):
        pro = os.path.join(base, "output", f"{sid}.pro")
        if sid not in result or not unpack(pro):
            continue
        profs = snowpro.read_pro(pro, res="1h")[0]
        for day, s in result[sid].items():
            if s and s.get("snow"):
                d = date.fromisoformat(day)
                s["PWL"] = pwl(profs, datetime(d.year, d.month, d.day, 9), wx[z], azi)
        del profs
        os.remove(pro)  # the .xz stays
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(result, f, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    os.replace(tmp, target)
    return True


def signals(p: dict, season: int, only: str | None = None) -> None:
    start, end = asg.span(season)
    days = [date.fromisoformat(start) + timedelta(days=k) for k in range(2, 300)]
    days = [d for d in days if d <= date.fromisoformat(end)]
    for name, model, *_r in variants(season):
        if only is not None and name != only:
            continue
        base = case_dir(p, season, name)
        target = os.path.join(base, "output", "signals.json")
        if os.path.exists(target) or not os.path.exists(os.path.join(base, "done")):
            continue
        data = {z: fetch(p, season, model, z) for z in p["elevations"]}
        wx = {z: asg.weather_index(data[z]) for z in p["elevations"]}
        tmax = {z: tmax_by_day(data[z]) for z in p["elevations"]}
        result = {}
        for sid, z, _aspect, azi in stations(p):
            pro = os.path.join(base, "output", f"{sid}.pro")
            if not unpack(pro):  # a .pro.gz from an archived run is unpacked first
                continue
            profs = snowpro.read_pro(pro, res="1h")[0]
            smet_out = os.path.join(base, "output", f"{sid}.smet")
            av = avapro_flags(pro, smet_out, season, os.path.join(base, "avapro", sid)) \
                if unpack(smet_out) else {}
            per_day = {}
            for d in days:
                when = datetime(d.year, d.month, d.day, 9)
                s = asg.profile_signals(profs, when, asg.weather_signals(wx[z], when), azi)
                if s is None:
                    continue
                if s.get("snow"):
                    s["M1d"] = m1d(profs, when)
                    s["M3b"] = m3b(profs, when)
                    s["M7a"] = m7a(profs, when, s["M7"])
                    prev = [tmax[z].get((d - timedelta(days=k)).isoformat()) for k in (1, 2, 3)]
                    today = tmax[z].get(d.isoformat())
                    s["M3c"] = bool(s["M3"] and today is not None and all(x is not None for x in prev)
                                    and today >= sum(prev) / 3 + WARM_K)
                    s["M3a"] = bool(s["M3"] and all(
                        not per_day.get((d - timedelta(days=k)).isoformat(), {}).get("M3") for k in (1, 2, 3)))
                    # off-the-shelf comparison (fixed 2026-12-29)
                    s["P77"] = p77(profs[when])
                    li = lwc_index(profs.get(when.replace(hour=12)))
                    s["LWCi"] = bool(li is not None and li >= 1.0)
                    pw = pwl(profs, when, wx[z], azi)  # rule set 10, gr-v1 (fixed 2026-12-30)
                    if pw is not None:
                        s["PWL"] = pw
                s.update(av.get(d.isoformat(), {"AVnap": False, "AVpap": False, "AVdap": False, "AVwap": False}
                                if s.get("snow") else {}))
                per_day[d.isoformat()] = s
            result[sid] = per_day
            del profs
        tmp = target + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(result, f, default=lambda o: o.item() if hasattr(o, "item") else str(o))
        os.replace(tmp, target)


def archive(p: dict, season: int, name: str) -> None:
    """Keep a setup's profiles xz-compressed (.pro.xz, about 8x smaller than the 90 MB text; gzip
    gave only 4x) instead of deleting them, so new rules can be computed later without rerunning
    SNOWPACK (signals() unpacks an archive when the file is gone). An older .gz archive is converted.
    The .haz files are not needed and are dropped, as are AVAPRO's work files."""
    import lzma
    import shutil
    out = os.path.join(case_dir(p, season, name), "output")
    if not os.path.exists(os.path.join(out, "signals.json")):
        return
    for sid, *_x in stations(p):
        for ext in (".pro", ".smet"):  # profiles, and the time series AVAPRO reads with them
            path = os.path.join(out, sid + ext)
            if os.path.exists(path + ".gz"):
                unpack(path)  # convert a gzip archive to xz below
                os.remove(path + ".gz")
            if os.path.exists(path) and os.path.exists(path + ".xz"):  # unpacked from the archive: drop it
                os.remove(path)
            elif os.path.exists(path):
                with open(path, "rb") as src, lzma.open(path + ".xz.tmp", "wb", preset=6) as dst:
                    shutil.copyfileobj(src, dst)
                os.replace(path + ".xz.tmp", path + ".xz")
                os.remove(path)
        haz = os.path.join(out, sid + ".haz")
        if os.path.exists(haz):
            os.remove(haz)
    shutil.rmtree(os.path.join(case_dir(p, season, name), "avapro"), ignore_errors=True)


def unpack(pro: str) -> bool:
    """Restore a file (<sid>.pro or <sid>.smet) from its .xz (or older .gz) archive if only the
    archive is there. True if the file is now present."""
    import gzip
    import lzma
    import shutil
    if os.path.exists(pro):
        return True
    for ext, opener in ((".xz", lzma.open), (".gz", gzip.open)):
        if os.path.exists(pro + ext):
            with opener(pro + ext, "rb") as src, open(pro + ".tmp", "wb") as dst:
                shutil.copyfileobj(src, dst)
            os.replace(pro + ".tmp", pro)
            return True
    return False


def prune(p: dict, season: int, name: str) -> None:
    """Drop a setup's hourly profiles once its signals are written: scoring reads only signals.json
    and the logs, and the profiles (~40 MB a slope) would need hundreds of GB over all rounds.
    A region's profiles can be rebuilt by deleting its 'done' and signals.json and running again."""
    out = os.path.join(case_dir(p, season, name), "output")
    if not os.path.exists(os.path.join(out, "signals.json")):
        return
    for sid, *_x in stations(p):
        for ext in (".pro", ".haz"):
            path = os.path.join(out, sid + ext)
            if os.path.exists(path):
                os.remove(path)
    import shutil
    shutil.rmtree(os.path.join(case_dir(p, season, name), "avapro"), ignore_errors=True)  # AVAPRO work files


def job(p: dict, season: int, signals_only: bool, keep_profiles: bool, per_slope: bool = False,
        archive_profiles: bool = False, only_pwl: bool = False) -> str:
    import shutil
    if only_pwl:  # rule set 10: PWL added to the existing signals, nothing else run or changed
        done = [name for name, *_r in variants(season) if add_pwl(p, season, name)]
        return f"{p['id']}-{season}: PWL added ({', '.join(done) or 'nothing to add'})"
    free_gb = shutil.disk_usage(EU).free / 1e9
    if free_gb < MIN_FREE_GB:  # disk guard: leave the region undone (no 'done'), to run once space is freed
        raise RuntimeError(f"only {free_gb:.0f} GB free (< {MIN_FREE_GB} GB): region skipped")
    lines = []
    for name, *_r in variants(season):  # one setup at a time: at most one setup's profiles on disk
        if not signals_only:
            lines.append(run_point(p, season, only=name, per_slope=per_slope).split(": ", 1)[1])
        signals(p, season, only=name)
        if archive_profiles:
            archive(p, season, name)
        elif not keep_profiles:
            prune(p, season, name)
    return f"{p['id']}-{season}: " + ("signals only" if signals_only else "; ".join(lines))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--signals-only", action="store_true")
    ap.add_argument("--keep-profiles", action="store_true", help="keep the hourly .pro/.haz files")
    ap.add_argument("--region", help="one region id (a check run)")
    ap.add_argument("--regions", nargs="*", help="these region ids only (a GitHub Actions job)")
    ap.add_argument("--per-slope", action="store_true", help="run each slope as its own SNOWPACK process")
    ap.add_argument("--archive-profiles", action="store_true",
                    help="keep the profiles gzip-compressed (.pro.gz) instead of deleting them")
    ap.add_argument("--model-dir", help="write the model runs here, not runs/eu/model (a check run)")
    ap.add_argument("--add-pwl", action="store_true",
                    help="add gr-v1's PWL to existing signals from the archived profiles (rule set 10)")
    ap.add_argument("--points", help="points file under runs/eu/regions (holdout B: points-<season>-holdout.json)")
    a = ap.parse_args()
    if a.model_dir:
        os.environ["RUCKSACK_EU_MODEL"] = os.path.abspath(a.model_dir)
    if a.points:
        os.environ["RUCKSACK_EU_POINTS"] = a.points
    pts = [p for p in points(a.season) if (a.region is None or p["id"] == a.region)
           and (not a.regions or p["id"] in a.regions)]
    for p in pts:  # weather first, one request at a time (the free API's limits)
        for _n, model, *_r in variants(a.season):
            for z in p["elevations"]:
                fetch(p, a.season, model, z)
    print(f"weather ready for {len(pts)} regions", flush=True)
    if sys.platform == "win32":  # no idle standby during the runs (test 8c)
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    # Adaptive workers (user, 2026-12-30): up to --workers regions at once, one more started per
    # minute while free memory stays above MIN_FREE_RAM_GB; below it no new region starts until
    # memory is back (running regions are never stopped, so no work is lost).
    pending, running, k, held = list(pts), {}, 0, False
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        while pending or running:
            if pending and len(running) < a.workers:
                ram = free_ram_gb()
                if not running or ram >= MIN_FREE_RAM_GB:
                    p = pending.pop(0)
                    running[ex.submit(job, p, a.season, a.signals_only, a.keep_profiles, a.per_slope,
                                      a.archive_profiles, a.add_pwl)] = p
                    if held:
                        print(f"memory back ({ram:.1f} GB free): {len(running)} regions running", flush=True)
                    held = False
                elif not held:
                    print(f"only {ram:.1f} GB memory free: holding at {len(running)} regions", flush=True)
                    held = True
            done, _ = wait(running, timeout=60 if pending else None, return_when=FIRST_COMPLETED)
            for fu in done:
                k += 1
                try:
                    line = fu.result()
                except Exception as e:  # report and go on
                    tb = "".join(traceback.format_exception(e)).rstrip().replace("\n", "\n    ")
                    line = f"{running[fu]['id']}: RUNNER ERROR {type(e).__name__}: {e}\n    {tb}"
                del running[fu]
                print(f"[{k}/{len(pts)}] {line}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
