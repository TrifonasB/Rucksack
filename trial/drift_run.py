# Rucksack — test 7b: simulated snow drift (virtual slopes) and wind-slab signals.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Test 7b (method fixed 2026-12-03 in docs/model-testing.md, "Test 7b method", before the full run).

Per mountain, season, model and elevation, two SNOWPACK 3.7.0 runs, each a flat station plus 4
virtual slopes at 30 degrees with snow erosion and redistribution on:
  rot 0   slopes N, E, S, W   (station id e.g. OLY2300)
  rot 45  slopes NE, SE, SW, NW, with the drift direction turned by -45 degrees (OLY2300R)
Drift wind: ICON-EU free-air wind at the slope's elevation (test 7, W2) as VW_DRIFT and DW.
Signals compare each slope with the same slope in test 6's run without drift:
  WSf  surplus of snow <= 3 days old >= 10 cm
  WSo  surplus of snow <= 14 days old >= 20 cm
  WSow WSo on a day with >= 1 % liquid water in the top 50 cm (reported only)
  W2   test 7's weather rule, for comparison
Scored over each bulletin's valid period.

Usage:  .venv/Scripts/python trial/drift_run.py --run [--workers 6]
        .venv/Scripts/python trial/drift_run.py --signals
        .venv/Scripts/python trial/drift_run.py --report
        .venv/Scripts/python trial/drift_run.py --test 8c --run --workers 8   (then --test 8c --accept)
"""

import argparse
import configparser
import glob
import itertools
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, datetime, timedelta

import numpy as np
from openavy.config_writer import _write_sno_file, slope_sno_dir, write_ini
from openavy.smet_reader import Station
from snowpacktools.snowpro import snowpro

from asg_mechanisms import (ALL, BULLETINS, ELEVATIONS, LWC_PCT, MOUNTAINS, RAIN_T, RUN_DIR, SEASONS, VARIANTS,
                            fetch, lwc_top, span)
from m1_crust import layers
from vardousia_trial import ROOT, patch_ini, write_smet
from wind_slab import AZI, SOURCES, UPPER, fetch_extra, fires, free_air, series, window, winds

DRIFT_DIR = os.path.join(ROOT, "runs", "asg-drift")
WIND = "W2"
SNOWPACK = r"C:\Program Files\Snowpack\bin\snowpack.exe"
RUN_VARIANTS = [v for v in VARIANTS if not v[4]]  # ECMWF and ICON-EU, no Tirol
ANGLE = 30.0
ROTATIONS = {0: ("N", "E", "S", "W"), 45: ("NE", "SE", "SW", "NW")}
F3, F3_CM, F14, F14_CM = 3.0, 10.0, 14.0, 20.0
DRY_TA_K = 273.15  # no drift when the air is at or above 0 C (added after the smoke run's spring crashes)
RUN_VERSION = "v3"  # v1: drift at any temperature; v2: no retries after a crash
MAX_RETRIES, CALM_BEFORE_H, CALM_AFTER_H = 5, 6, 3  # repeat crash at the same hour: 96, 384, 1536 h before
SIGS = ("WSf", "WSo", "WSow", "W2")
MAX_OFF_H = 400  # a run with more drift-off hours is dropped (broken-run rule, fixed before any signal)
# Test 7c (method fixed 2026-12-03 before the run): switch at the rain line, and two drift winds
# Test 8 (method fixed 2026-12-04 before the run): chunked runs with bare resets (run version v4)
# Test 8c (method fixed 2026-12-04 before the run): one run, restarted only where it breaks (run version v5)
# Runner: "whole" = one run with crash retries (v3), "chunk" = 7-day pieces (v4), "break" = restart on break (v5)
TESTS = {"7b": ("asg-drift", 273.15, "W2", "whole"),
         "7c-W2": ("asg-drift-7c-W2", 273.15 + RAIN_T, "W2", "whole"),
         "7c-W3": ("asg-drift-7c-W3", 273.15 + RAIN_T, "W3", "whole"),
         "8": ("asg-drift-8", 273.15, "W2", "chunk"),
         "8c": ("asg-drift-8c", 273.15, "W2", "break"),
         "7c-W2-v5": ("asg-drift-7c-W2-v5", 273.15 + RAIN_T, "W2", "break"),
         "7c-W3-v5": ("asg-drift-7c-W3-v5", 273.15 + RAIN_T, "W3", "break")}
RUNNER = "whole"
PIECE_DAYS, BARE_CM, BARE_RETRY_CM = 7, 1.0, 5.0
MAX_BREAKS = 20


def configure(test: str) -> None:
    """Point the module at one test's output folder, temperature switch, drift wind and runner."""
    global DRIFT_DIR, DRY_TA_K, WIND, RUNNER, RUN_VERSION
    folder, DRY_TA_K, WIND, RUNNER = TESTS[test]
    DRIFT_DIR = os.path.join(ROOT, "runs", folder)
    RUN_VERSION = {"whole": "v3", "chunk": "v4", "break": "v5"}[RUNNER]
# Valid periods (first, last day) of the wind-slab bulletins: post date (or stated start) to stated end,
# else 3 days. From docs/sources/avalanche-safety-greece.md, section 1.
VALID = {
    "2024-02-12": ("2024-02-12", "2024-02-14"), "2024-02-15": ("2024-02-15", "2024-02-20"),
    "2024-03-28": ("2024-03-28", "2024-03-30"), "2024-04-18": ("2024-04-18", "2024-04-28"),
    "2024-11-29": ("2024-11-29", "2024-12-02"), "2024-12-08": ("2024-12-08", "2024-12-10"),
    "2025-01-14": ("2025-01-14", "2025-01-16"), "2025-03-14": ("2025-03-19", "2025-03-22"),
    "2026-01-04": ("2026-01-04", "2026-01-06"), "2026-01-09": ("2026-01-09", "2026-01-11"),
    "2026-01-13": ("2026-01-14", "2026-01-17"), "2026-02-01": ("2026-02-01", "2026-02-03"),
    "2026-03-18": ("2026-03-18", "2026-03-20"), "2026-04-03": ("2026-04-03", "2026-04-06"),
    "2026-04-20": ("2026-04-20", "2026-04-22"),
}


def sid_of(mountain: str, z: int, rot: int) -> str:
    return f"{MOUNTAINS[mountain][0]}{z}{'R' if rot else ''}"


def case_dir(mountain: str, season: int, variant: str, sid: str) -> str:
    return os.path.join(DRIFT_DIR, f"{mountain}-{season}", variant, sid)


def last_time(pro: str) -> datetime | None:
    """The last profile time written to a .pro file."""
    if not os.path.exists(pro):
        return None
    with open(pro, "rb") as f:
        f.seek(0, os.SEEK_END)
        f.seek(max(0, f.tell() - 400_000))
        tail = f.read().decode("utf-8", errors="replace")
    stamps = [ln[5:] for ln in tail.splitlines() if ln.startswith("0500,") and ln[5:6].isdigit()]
    return datetime.strptime(stamps[-1].strip(), "%d.%m.%Y %H:%M:%S") if stamps else None


def drift_smet(path: str, sid: str, z: int, data: dict, ws: dict, wd: dict, rot: int, lat: float, lon: float,
               calm: frozenset = frozenset()) -> int:
    """The usual SMET with DW = free-air direction turned by -rot, and a VW_DRIFT column (0 in `calm` hours)."""
    missing = write_smet(path, sid, z, 0.0, 0.0, data, with_ilwr=False, lat=lat, lon=lon)
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    out, in_data = [], False
    for ln in lines:
        if ln.startswith("fields"):
            out.append(ln + " VW_DRIFT")
        elif ln == "[DATA]":
            in_data = True
            out.append(ln)
        elif in_data and ln:
            cols = ln.split("\t")
            t = datetime.fromisoformat(cols[0][:16])
            v, d = ws.get(t), wd.get(t)
            cols[5] = "-999" if d is None else f"{(d - rot) % 360.0:.0f}"
            ta = float(cols[1])
            if v is not None and ((ta != -999 and ta >= DRY_TA_K) or t in calm):
                v = 0.0  # wet snow doesn't drift (LI-1997); also avoids SNOWPACK's spring crashes
            cols.append("-999" if v is None else f"{v:.2f}")
            out.append("\t".join(cols))
        else:
            out.append(ln)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")
    return missing


# ---------------------------------------------------------------- chunked runner (test 8)

def sno_header(path: str) -> dict:
    out = {}
    with open(path, encoding="utf-8") as f:
        for ln in f:
            if ln.startswith("[DATA]"):
                break
            if "=" in ln:
                k, v = ln.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def snapshot(slopes: list, pro_dir: str) -> dict:
    """State files' text and .pro sizes, to roll a failed piece back."""
    snos = {}
    for path, *_r in slopes:
        with open(path, encoding="utf-8") as f:
            snos[path] = f.read()
    pros = {p: os.path.getsize(p) for p in glob.glob(os.path.join(pro_dir, "*.pro"))}
    return {"sno": snos, "pro": pros}


def restore(snap: dict, pro_dir: str) -> None:
    for path, text in snap["sno"].items():
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    for p in glob.glob(os.path.join(pro_dir, "*.pro")):
        if p not in snap["pro"]:
            os.remove(p)
        else:
            with open(p, "r+b") as f:
                f.truncate(snap["pro"][p])


def bare_reset(slopes: list, station, limit_cm: float) -> list:
    """Reset every slope holding 0 < depth < limit_cm to bare ground; return [(slope id, depth cm)]."""
    done = []
    for path, sid, angle, azi in slopes:
        h = sno_header(path)
        hs = 100.0 * float(h.get("HS_Last", 0) or 0)
        if int(float(h.get("nSnowLayerData", 0) or 0)) > 0 and hs < limit_cm:
            _write_sno_file(path, station, sid, angle, azi, h["ProfileDate"])
            done.append((sid, round(hs, 2)))
    return done


HANG_GRACE_S, PIECE_LIMIT_S = 30, 7200
# A silent stall (2026-12-31, the crash-fix test, on the PC and on GitHub Actions): SNOWPACK started from a saved
# state sits at 0 % processor with no [E] line, so only PIECE_LIMIT_S caught it, after 2 hours. A piece that uses
# no processor time for STALL_S is killed as a failed try. A running SNOWPACK always uses processor time, so this
# changes no result, only how fast a stuck try is given up.
STALL_S = 600


def cpu_seconds(p: subprocess.Popen) -> float | None:
    """Processor time a process has used so far (Windows); None where it can't be read."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes
    times = [wintypes.FILETIME() for _ in range(4)]
    if not ctypes.windll.kernel32.GetProcessTimes(wintypes.HANDLE(int(p._handle)), *[ctypes.byref(t) for t in times]):
        return None
    return sum((t.dwHighDateTime << 32 | t.dwLowDateTime) for t in times[2:]) / 1e7  # kernel + user
# run_on_break's level 4, off unless set: eu_drift_repeat.py, or RUCKSACK_DRIFT_WIDEN="1,3" (GitHub Actions)
WIDEN_DAYS: tuple = tuple(int(x) for x in os.environ.get("RUCKSACK_DRIFT_WIDEN", "").split(",") if x.strip())


def run_watched(cmd: list, log: str, cwd: str) -> int:
    """Run SNOWPACK with its output in `log`; return its exit code. SNOWPACK can print an [E] error and then hang
    instead of exiting (seen 2026-12-05): kill it HANG_GRACE_S after the first [E] line, or at PIECE_LIMIT_S,
    and return -1 (the [E] lines stay in the log, so the caller sees the error)."""
    with open(log, "w", encoding="utf-8") as lf:
        p = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=cwd)
        t0, err_at = time.monotonic(), None
        cpu_last, cpu_at = cpu_seconds(p), t0
        while p.poll() is None:
            time.sleep(2)
            now = time.monotonic()
            if err_at is None:
                with open(log, encoding="utf-8", errors="replace") as rf:
                    if any(ln.startswith("[E]") for ln in rf):
                        err_at = now
            cpu = cpu_seconds(p)
            if cpu is not None and (cpu_last is None or cpu > cpu_last + 0.5):
                cpu_last, cpu_at = cpu, now
            stalled = cpu is not None and now - cpu_at > STALL_S
            if (err_at is not None and now - err_at > HANG_GRACE_S) or now - t0 > PIECE_LIMIT_S or stalled:
                p.kill()
                p.wait()
                why = ("hung after an error" if err_at else
                       f"stalled (no processor time for {STALL_S // 60} min)" if stalled else "time limit")
                lf.write(f"\n[E] killed by the runner: {why}\n")
                return -1
    return p.returncode


def run_piece(ini: str, ini_dir: str, log: str, end: datetime, begin: datetime | None) -> str | None:
    """Run SNOWPACK to `end` from the saved state (or from `begin`); None if fine, else the error."""
    cmd = [SNOWPACK, "-e", end.isoformat(timespec="minutes"), "-c", ini]
    if begin is not None:
        cmd += ["-b", begin.isoformat(timespec="minutes")]
    rc = run_watched(cmd, log, ini_dir)
    with open(log, encoding="utf-8", errors="replace") as lf:
        errors = [ln.strip() for ln in lf if ln.startswith("[E]")]
    if rc == 0 and not errors:
        return None
    return f"exit {rc}: {errors[0][:100] if errors else ''}"


def run_chunked(base: str, ini: str, ini_dir: str, pro_dir: str, slopes: list, station, smet, start: datetime,
                end: datetime) -> tuple[str, dict]:
    """Test 8 runner: 7-day pieces with a 1 cm bare reset before each; a failed piece is rolled back and rerun
    day by day; a failed day gets a 5 cm reset, then no drift, then the run fails."""
    for old in glob.glob(os.path.join(pro_dir, "*.pro")):
        os.remove(old)
    log = {"bare": [], "bare5": [], "calm_days": [], "failed": None}
    calm: set = set()
    smet(calm)
    plog = os.path.join(base, "snowpack.log")
    t = start
    while t < end:
        t_end = min(t + timedelta(days=PIECE_DAYS), end)
        first = t == start
        snap = snapshot(slopes, pro_dir)
        resets = bare_reset(slopes, station, BARE_CM)
        if run_piece(ini, ini_dir, plog, t_end, start if first else None) is None:
            log["bare"] += [(t.isoformat(), s, h) for s, h in resets]
            t = t_end
            continue
        restore(snap, pro_dir)
        d = t
        while d < t_end:
            d_end = min(d + timedelta(days=1), t_end)
            b = start if d == start else None
            snap_d = snapshot(slopes, pro_dir)
            resets = bare_reset(slopes, station, BARE_CM)
            if run_piece(ini, ini_dir, plog, d_end, b) is None:
                log["bare"] += [(d.isoformat(), s, h) for s, h in resets]
                d = d_end
                continue
            restore(snap_d, pro_dir)
            resets = bare_reset(slopes, station, BARE_RETRY_CM)
            err = run_piece(ini, ini_dir, plog, d_end, b)
            if err is not None:
                restore(snap_d, pro_dir)
                resets = bare_reset(slopes, station, BARE_RETRY_CM)
                hours = {d + timedelta(hours=h) for h in range(int((d_end - d).total_seconds() // 3600) + 1)}
                calm |= hours
                smet(calm)
                err = run_piece(ini, ini_dir, plog, d_end, b)
                if err is not None:
                    log["failed"] = (d.isoformat(), err)
                    return f"FAILED at {d:%Y-%m-%d} ({err})", log
                log["calm_days"].append(d.date().isoformat())
            log["bare5"] += [(d.isoformat(), s, h) for s, h in resets]
            d = d_end
        t = t_end
    removed = [h for *_x, h in log["bare"] + log["bare5"]]
    status = (f"ok; bare resets {len(log['bare'])}, 5 cm resets {len(log['bare5'])}, "
              f"days without drift {len(log['calm_days'])}; removed {sum(removed):.1f} cm in all, "
              f"largest {max(removed, default=0):.1f} cm")
    return status, log


def broke_at(pro_dir: str, fallback: datetime) -> datetime:
    """The last profile hour written by every slope (where the run stopped)."""
    times = [t for t in (last_time(p) for p in glob.glob(os.path.join(pro_dir, "*.pro"))) if t]
    return min(times) if times else fallback


def run_on_break(base: str, ini: str, ini_dir: str, pro_dir: str, slopes: list, station, smet, start: datetime,
                 end: datetime) -> tuple[str, dict]:
    """Test 8c runner: one run; where it breaks, rerun the segment to the break day D (state written there),
    then from D try a 1 cm reset, a 5 cm reset, and a 5 cm reset with no drift on D, each to the season's end."""
    for old in glob.glob(os.path.join(pro_dir, "*.pro")):
        os.remove(old)
    log = {"breaks": [], "bare": [], "bare5": [], "calm_days": [], "failed": None}
    calm: set = set()
    smet(calm)
    plog = os.path.join(base, "snowpack.log")
    seg, seg_t = snapshot(slopes, pro_dir), start  # state at the start of the current segment
    begin_of = lambda t: start if t == start else None  # only the season's start is given with -b
    err = run_piece(ini, ini_dir, plog, end, start)
    while err is not None:
        if len(log["breaks"]) >= MAX_BREAKS:
            log["failed"] = (seg_t.isoformat(), f"more than {MAX_BREAKS} breaks")
            return f"FAILED at {seg_t:%Y-%m-%d} (more than {MAX_BREAKS} breaks)", log
        t_break = broke_at(pro_dir, seg_t)
        d = max(datetime(t_break.year, t_break.month, t_break.day), seg_t)
        restore(seg, pro_dir)
        if d > seg_t:  # rerun the segment to D, so its state at D is written (SNOWPACK is repeatable, test 8b)
            rerun = run_piece(ini, ini_dir, plog, d, begin_of(seg_t))
            if rerun is not None:
                log["failed"] = (d.isoformat(), f"rerun to the restart day broke: {rerun}")
                return f"FAILED at {d:%Y-%m-%d} (rerun to the restart day broke: {rerun})", log
        snap_d = snapshot(slopes, pro_dir)
        tried, kept = [], None
        for level in (1, 2, 3):
            restore(snap_d, pro_dir)
            resets = bare_reset(slopes, station, BARE_CM if level == 1 else BARE_RETRY_CM)
            if level < 3 and (not resets or resets in tried):
                continue  # nothing new to reset: the run would break the same way
            tried.append(resets)
            if level == 3:
                calm |= {d + timedelta(hours=h) for h in range(24)}
                smet(calm)
            seg_try = snapshot(slopes, pro_dir)
            err = run_piece(ini, ini_dir, plog, end, begin_of(d))
            if err is None or broke_at(pro_dir, d) >= d + timedelta(days=1):
                kept = (level, resets, seg_try)
                break
        if kept is None:
            # level 4 (only when WIDEN_DAYS is set; 2026-12-31): the crash state built up before D, so go back k days
            # and run with no drift from D-k through D
            for k in WIDEN_DAYS:
                dk = max(d - timedelta(days=k), seg_t)
                restore(seg, pro_dir)
                if dk > seg_t and run_piece(ini, ini_dir, plog, dk, begin_of(seg_t)) is not None:
                    continue
                resets = bare_reset(slopes, station, BARE_RETRY_CM)
                window = {dk + timedelta(hours=h) for h in range(int((d - dk).total_seconds() // 3600) + 24)}
                calm |= window
                smet(calm)
                seg_try = snapshot(slopes, pro_dir)
                err = run_piece(ini, ini_dir, plog, end, begin_of(dk))
                if err is None or broke_at(pro_dir, dk) >= d + timedelta(days=1):
                    kept = (4, resets, seg_try)
                    log["calm_days"] += sorted({t.date().isoformat() for t in window})
                    d = dk
                    break
        if kept is None:
            log["failed"] = (d.isoformat(), err)
            return f"FAILED at {d:%Y-%m-%d} ({err})", log
        level, resets, seg = kept
        seg_t = d
        log["breaks"].append((t_break.isoformat(timespec="hours"), d.date().isoformat(), level))
        log["bare" if level == 1 else "bare5"] += [(d.isoformat(), s, h) for s, h in resets]
        if level == 3:
            log["calm_days"].append(d.date().isoformat())
    removed = [h for *_x, h in log["bare"] + log["bare5"]]
    status = (f"ok; breaks {len(log['breaks'])}, bare resets {len(log['bare'])}, 5 cm resets {len(log['bare5'])}, "
              f"days without drift {len(log['calm_days'])}; removed {sum(removed):.1f} cm in all, "
              f"largest {max(removed, default=0):.1f} cm")
    return status, log


def job(test: str, mountain: str, season: int, variant: str, model: str, z: int, rot: int) -> str:
    configure(test)  # workers are fresh processes on Windows
    _p, lat, lon = MOUNTAINS[mountain]
    sid = sid_of(mountain, z, rot)
    base = case_dir(mountain, season, variant, sid)
    done = os.path.join(base, "done")
    if os.path.exists(done):
        with open(done, encoding="utf-8") as f:
            s = f.read()
            if s.startswith(RUN_VERSION + " ") and "FAILED" not in s:
                return f"{mountain}-{season} {variant} {sid}: already run"
    smet_dir, sno_dir, ini_dir, out_dir = (os.path.join(base, d) for d in ("smet", "sno", "ini", "output"))
    for d in (smet_dir, sno_dir, ini_dir, out_dir):
        os.makedirs(d, exist_ok=True)
    start, end_day = span(season)
    up = fetch_extra(mountain, season, "icon_eu", UPPER, "upper")
    if WIND == "W3":
        ws, wd = series(up, "wind_speed_700hPa"), series(up, "wind_direction_700hPa")
    else:
        ws, wd = free_air(up, float(z))
    station = Station(sid, lat, lon, float(z), 0.0, ANGLE, False)
    ini = write_ini(station, smet_dir, sno_dir, out_dir, ini_dir, wind_drift=True)
    folder = slope_sno_dir(sno_dir, sid)
    os.makedirs(folder, exist_ok=True)
    d0 = date.fromisoformat(start)
    # a rerun starts clean: state and profiles left by an earlier attempt would clash with the fresh .sno
    # (SNOWPACK stops with "Inconsistent ProfileDate" when an old .haz is left beside it; fixed 2026-12-04)
    for old in glob.glob(os.path.join(folder, "*.haz")) + glob.glob(os.path.join(out_dir, "slopes", sid, "*.pro")):
        os.remove(old)
    _write_sno_file(os.path.join(folder, f"{sid}.sno"), station, sid, 0.0, 0.0, d0)
    for k, aspect in enumerate(ROTATIONS[rot], start=1):
        _write_sno_file(os.path.join(folder, f"{sid}{k}.sno"), station, f"{sid}{k}", ANGLE, AZI[aspect], d0)
    patch_ini(ini, "1.2")
    cfg = configparser.ConfigParser(delimiters=("=",), interpolation=None)
    cfg.optionxform = str
    cfg.read(ini, encoding="utf-8")
    cfg["SnowpackAdvanced"]["SNOW_EROSION"] = "TRUE"
    cfg["SnowpackAdvanced"]["SNOW_REDISTRIBUTION"] = "TRUE"
    cfg["Output"]["TS_WRITE"] = "FALSE"
    if RUNNER != "whole":  # state written at the end of each piece, into the folder the next piece reads
        cfg["Output"]["SNOW_WRITE"] = "TRUE"
        cfg["Output"]["SNOWPATH"] = folder
    with open(ini, "w", encoding="utf-8") as f:
        cfg.write(f)
    begin = (d0 + timedelta(days=1)).isoformat() + "T00:00"
    data = fetch(mountain, season, model, z)
    if RUNNER != "whole":
        slopes = [(os.path.join(folder, f"{sid}.sno"), sid, 0.0, 0.0)] + [
            (os.path.join(folder, f"{sid}{k}.sno"), f"{sid}{k}", ANGLE, AZI[a]) for k, a in enumerate(ROTATIONS[rot], 1)]
        smet = lambda calm: drift_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, z, data, ws, wd, rot, lat, lon,
                                       frozenset(calm))
        runner = run_chunked if RUNNER == "chunk" else run_on_break
        status, log = runner(base, ini, ini_dir, os.path.join(out_dir, "slopes", sid), slopes, station, smet,
                             datetime.fromisoformat(begin), datetime.fromisoformat(f"{end_day}T23:00"))
        with open(os.path.join(base, "resets.json"), "w", encoding="utf-8") as f:
            json.dump(log, f, indent=1)
        with open(os.path.join(base, "done"), "w", encoding="utf-8") as f:
            f.write(f"{RUN_VERSION} {status}\n")
        return f"{mountain}-{season} {variant} {sid}: {status}"
    calm: set = set()
    crashes = []
    for attempt in range(MAX_RETRIES + 1):
        for old in glob.glob(os.path.join(out_dir, "slopes", sid, "*.pro")):
            os.remove(old)
        drift_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, z, data, ws, wd, rot, lat, lon, frozenset(calm))
        with open(os.path.join(base, "snowpack.log"), "w", encoding="utf-8") as lf:
            rc = subprocess.run([SNOWPACK, "-b", begin, "-e", f"{end_day}T23:00", "-c", ini], stdout=lf,
                                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=ini_dir,
                                timeout=14400).returncode
        with open(os.path.join(base, "snowpack.log"), encoding="utf-8", errors="replace") as lf:
            errors = [ln.strip() for ln in lf if ln.startswith("[E]")]
        if rc == 0 and not errors:
            break
        # A silent crash (access violation) in the drift code: switch drift off for a few hours around the
        # last hour written, and run again (added 2026-12-03, before any signal was computed)
        times = [t for t in (last_time(p) for p in glob.glob(os.path.join(out_dir, "slopes", sid, "*.pro"))) if t]
        if not times or errors:
            break
        t = min(times)
        crashes.append(t.isoformat(timespec="hours"))
        # same crash hour again: the state that crashes built up earlier, so widen the calm period
        before = CALM_BEFORE_H * 4 ** crashes.count(crashes[-1]) if crashes.count(crashes[-1]) > 1 else CALM_BEFORE_H
        calm |= {t + timedelta(hours=h) for h in range(-before, CALM_AFTER_H + 1)}
    status = "ok" if rc == 0 and not errors else f"FAILED (exit {rc}): {errors[0][:120] if errors else ''}"
    if crashes:
        status += f"; drift off before {', '.join(crashes)} ({len(calm)} h in all)"
    with open(os.path.join(base, "done"), "w", encoding="utf-8") as f:
        f.write(f"{RUN_VERSION} {status}\n")  # a failed run keeps its profiles up to the error, as in test 6
    return f"{mountain}-{season} {variant} {sid}: {status}"


def run_all(test: str, workers: int, mountain: str | None, season: int | None) -> int:
    jobs = [(test, m, s, name, model, z, rot)
            for m, s, (name, model, *_r), z, rot in itertools.product(MOUNTAINS, SEASONS, RUN_VARIANTS, ELEVATIONS, ROTATIONS)
            if (mountain is None or m == mountain) and (season is None or s == season)]
    for m, s in {(j[1], j[2]) for j in jobs}:  # fetch upper-air data once, before the workers start
        fetch_extra(m, s, "icon_eu", UPPER, "upper")
    if sys.platform == "win32":  # no idle standby while running: standby counts toward the piece time limit
        import ctypes  # (seen 2026-12-05); the request ends when this process exits
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(job, *j): j for j in jobs}
        for k, fu in enumerate(as_completed(futs), start=1):
            try:
                line = fu.result()
            except Exception as e:  # report and go on: a job that raised has no done file, so a rerun repeats it
                _t, m, s, name, _model, z, rot = futs[fu]
                line = f"{m}-{s} {name} {sid_of(m, z, rot)}: RUNNER ERROR {type(e).__name__}: {e}"
            print(f"[{k}/{len(jobs)}] {line}", flush=True)
    return 0


# ---------------------------------------------------------------- signals

def fresh(p, when: datetime, days: float) -> float:
    if p is None or len(p.get("height", [])) == 0:
        return 0.0
    return sum(l["bot"] - l["top"] for l in layers(p, when) if not np.isnan(l["age"]) and l["age"] <= days)


def run_status(base: str) -> tuple[bool, int]:
    """(failed, drift-off hours in all) from a run's done file."""
    with open(os.path.join(base, "done"), encoding="utf-8") as f:
        s = f.read()
    m = re.search(r"\((\d+) h in all\)", s)
    return "FAILED" in s, int(m.group(1)) if m else 0


def compute_signals(mountain: str, season: int) -> None:
    start, end = span(season)
    days = [date.fromisoformat(start) + timedelta(days=k) for k in range(2, 300)]
    days = [d for d in days if d <= date.fromisoformat(end)]
    for name, model, *_r in RUN_VARIANTS:
        target = os.path.join(DRIFT_DIR, f"{mountain}-{season}", name, "signals.json")
        dirs = [case_dir(mountain, season, name, sid_of(mountain, z, rot)) for z in ELEVATIONS for rot in ROTATIONS]
        if os.path.exists(target) or not all(os.path.exists(os.path.join(d, "done")) for d in dirs):
            continue
        result, coverage = {}, {}
        for z, rot in itertools.product(ELEVATIONS, ROTATIONS):
            sid = sid_of(mountain, z, rot)
            cdir = case_dir(mountain, season, name, sid)
            out_dir = os.path.join(cdir, "output", "slopes", sid)
            failed, off_h = run_status(cdir)
            if off_h > MAX_OFF_H:
                coverage[sid] = {"status": "dropped", "drift_off_h": off_h}
                continue
            cutoff = None  # a failed run counts only on days before the day it broke
            if failed:
                times = [t for t in (last_time(p) for p in glob.glob(os.path.join(out_dir, "*.pro"))) if t]
                cutoff = min(times).date() if times else date.min
            coverage[sid] = {"status": "cut" if failed else "full", "drift_off_h": off_h,
                             "until": cutoff.isoformat() if cutoff else None}
            restart = None  # v5 runs: days from the first restart on carry the restart's cost (A-30), flagged
            rpath = os.path.join(cdir, "resets.json")
            if os.path.exists(rpath):
                with open(rpath, encoding="utf-8") as f:
                    breaks = json.load(f).get("breaks") or []
                restart = min((date.fromisoformat(b[1]) for b in breaks), default=None)
            w = winds(mountain, season, model, z)
            for k, aspect in enumerate(ROTATIONS[rot], start=1):
                slope = f"{MOUNTAINS[mountain][0]}{z}{aspect}"
                pd = os.path.join(out_dir, f"{sid}{k}.pro")
                pb = os.path.join(RUN_DIR, f"{mountain}-{season}", name, "output", f"{slope}.pro")
                if not (os.path.exists(pd) and os.path.exists(pb)):
                    continue
                drift = snowpro.read_pro(pd, res="1h")[0]
                base = snowpro.read_pro(pb, res="1h")[0]
                per_day = {}
                for d in days:
                    if cutoff is not None and d >= cutoff:
                        break
                    when = datetime(d.year, d.month, d.day, 9)
                    p, q = drift.get(when), base.get(when)
                    if p is None or q is None:
                        continue
                    snow = len(p.get("height", [])) > 0
                    s3 = fresh(p, when, F3) - fresh(q, when, F3)
                    s14 = fresh(p, when, F14) - fresh(q, when, F14)
                    wet = snow and max((lwc_top(x) for x in (drift.get(when.replace(hour=h)) for h in range(9, 16))
                                        if x is not None), default=0.0) >= LWC_PCT
                    w2 = fires(window(w["ta"], w["p"], *w["W2"], when, SOURCES["W2"]), AZI[aspect])
                    per_day[d.isoformat()] = {"snow": snow, "s3": round(s3, 1), "s14": round(s14, 1),
                                              "WSf": snow and s3 >= F3_CM, "WSo": snow and s14 >= F14_CM,
                                              "WSow": snow and s14 >= F14_CM and wet, "W2": snow and w2,
                                              "restarted": restart is not None and d >= restart}
                result[slope] = per_day
                del drift, base
        tmp = target + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(result, f, default=lambda o: o.item() if hasattr(o, "item") else str(o))
        os.replace(tmp, target)
        with open(os.path.join(os.path.dirname(target), "coverage.json"), "w", encoding="utf-8") as f:
            json.dump(coverage, f, indent=1)
        print(f"signals {mountain}-{season} {name}: {len(result)} slopes", flush=True)


# ---------------------------------------------------------------- report

def load() -> dict:
    out = {}
    for path in glob.glob(os.path.join(DRIFT_DIR, "*-*", "*", "signals.json")):
        variant = os.path.basename(os.path.dirname(path))
        case = os.path.basename(os.path.dirname(os.path.dirname(path)))
        with open(path, encoding="utf-8") as f:
            out[(case, variant)] = json.load(f)
    return out


def window_hits(sig, season, mountains, aspects, first: date, last: date, k: str) -> tuple[int, int, int, int]:
    """(hits, points) on the named aspects (or per mountain-elevation-model point when ASG named none),
    and (hits, points) on the other aspects."""
    span_days = [(first + timedelta(days=i)).isoformat() for i in range((last - first).days + 1)]
    h = n = oh = on = 0
    for m, (name, *_r) in itertools.product(mountains, RUN_VARIANTS):
        per_slope = sig.get((f"{m}-{season}", name), {})
        if aspects is ALL:
            for z in ELEVATIONS:
                slopes = [s for s in per_slope if s[3:7] == str(z)]
                snowy = any(per_slope[s].get(d, {}).get("snow") for s in slopes for d in span_days)
                if not snowy:
                    continue
                n += 1
                h += any(per_slope[s].get(d, {}).get(k) for s in slopes for d in span_days)
            continue
        for s, per_day in per_slope.items():
            if not any(per_day.get(d, {}).get("snow") for d in span_days):
                continue
            f = any(per_day.get(d, {}).get(k) for d in span_days)
            if s[7:] in aspects:
                h, n = h + f, n + 1
            else:
                oh, on = oh + f, on + 1
    return h, n, oh, on


def report(out_path: str) -> int:
    sig = load()
    pct = lambda a, b: 100 * a / b if b else float("nan")
    test = next(k for k, v in TESTS.items() if os.path.join(ROOT, "runs", v[0]) == DRIFT_DIR)
    lines = [f"# Test {test}: simulated snow drift", "",
             f"Method: docs/model-testing.md, \"Test {test[:2]} method\". Drift wind {WIND}, "
             f"no drift at or above {DRY_TA_K - 273.15:+.1f} °C.", ""]
    lines += ["## Runs kept (broken-run rule)", "", "| Mountain | Model | Full | Cut short (scored until) | Dropped |",
              "|---|---|---|---|---|"]
    for m in MOUNTAINS:
        for name, *_r in RUN_VARIANTS:
            full, cut, dropped = 0, [], 0
            for s in SEASONS:
                path = os.path.join(DRIFT_DIR, f"{m}-{s}", name, "coverage.json")
                if not os.path.exists(path):
                    continue
                with open(path, encoding="utf-8") as f:
                    for sid, c in json.load(f).items():
                        if c["status"] == "full":
                            full += 1
                        elif c["status"] == "cut":
                            cut.append(f"{sid} {c['until']}")
                        else:
                            dropped += 1
            lines.append(f"| {m} | {name.split('_')[0]} | {full} | {len(cut)}{': ' + ', '.join(cut) if cut else ''} "
                         f"| {dropped} |")
    lines.append("")
    lines += ["## Per bulletin (valid period): hits on named aspects | others; chance = same-length periods, same season", ""]
    pooled = {k: [0, 0, 0.0, 0, 0, 0, 0] for k in SIGS}  # hits, n, expected hits, named h/n (named bulletins), other h/n
    for bid, _day, mountains, exp in BULLETINS:
        if "M4" not in exp:
            continue
        aspects = exp["M4"]
        first, last = (date.fromisoformat(x) for x in VALID[bid])
        season = first.year if first.month >= 10 else first.year - 1
        length = (last - first).days
        cells = []
        for k in SIGS:
            h, n, oh, on = window_hits(sig, season, mountains, aspects, first, last, k)
            # chance: every period of the same length starting 1 Dec - 30 Apr of that season
            ch = cn = 0
            t0 = date(season, 12, 1)
            while t0 + timedelta(days=length) <= date(season + 1, 4, 30):
                a, b, _x, _y = window_hits(sig, season, mountains, aspects, t0, t0 + timedelta(days=length), k)
                ch, cn = ch + a, cn + b
                t0 += timedelta(days=1)
            chance = ch / cn if cn else 0.0
            P = pooled[k]
            P[0] += h
            P[1] += n
            P[2] += chance * n
            if aspects is not ALL:
                P[3] += h
                P[4] += n
                P[5] += oh
                P[6] += on
            other = "" if aspects is ALL else f" | {pct(oh, on):.0f} %"
            cells.append(f"{k} {pct(h, n):.0f} % ({h}/{n}){other}, chance {100 * chance:.0f} %")
        named = "any aspect" if aspects is ALL else "/".join(aspects)
        lines.append(f"- **{bid}** ({VALID[bid][0]} – {VALID[bid][1]}; {named}): " + "; ".join(cells))

    lines += ["", "## Pass criteria", "",
              "| Signal | 1. Bulletin periods (chance) | 2. Daily fire rate | 3. Named vs other | Pass |",
              "|---|---|---|---|---|"]
    after = []  # v5: share of fired slope-days that come after a restart (descriptive)
    for k in SIGS:
        n_days = fired = fired_after = 0
        for (_case, _v), per_slope in sig.items():
            for per_day in per_slope.values():
                for day, s in per_day.items():
                    if s.get("snow") and date.fromisoformat(day).month not in (10, 11):
                        n_days += 1
                        fired += bool(s.get(k))
                        fired_after += bool(s.get(k)) and bool(s.get("restarted"))
        after.append(f"{k} {pct(fired_after, fired):.0f} %")
        P = pooled[k]
        hit, chance, rate = pct(P[0], P[1]), pct(P[2], P[1]), pct(fired, n_days)
        named, other = pct(P[3], P[4]), pct(P[5], P[6])
        ok = hit >= 50 and hit >= 2 * chance and rate <= 20 and named > other
        tag = " (reported only)" if k == "WSow" else (" (test 7 rule)" if k == "W2" else "")
        lines.append(f"| {k}{tag} | {hit:.0f} % ({P[0]}/{P[1]}) (chance {chance:.0f} %) | {rate:.1f} % of {n_days} "
                     f"| {named:.0f} % vs {other:.0f} % | {'yes' if ok else 'no'} |")
    if RUNNER == "break":
        lines += ["", "Fired slope-days that come after a restart (flagged, A-30): " + ", ".join(after)]
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(tmp, out_path)
    print("\n".join(lines))
    return 0


def hs_at_9(pro: str) -> dict:
    """Snow depth (cm) per day at 09:00, read from a .pro file (code 0501 = element heights)."""
    out, t = {}, None
    with open(pro, encoding="utf-8", errors="replace") as f:
        for ln in f:
            if ln.startswith("0500,") and ln[5:6].isdigit():
                t = ln[5:].strip()
            elif ln.startswith("0501,") and t is not None and t[11:19] == "09:00:00":
                v = ln.split(",")[1:]
                n = int(float(v[0])) if v else 0
                out[t[:10]] = float(v[-1]) if n > 0 else 0.0
                t = None
    return out


def accept(out_path: str) -> int:
    """Test 8 acceptance check (criteria in docs/model-testing.md, 'Test 8 method')."""
    configure("8")
    new_root, old_root = DRIFT_DIR, os.path.join(ROOT, "runs", TESTS["7b"][0])
    runs = glob.glob(os.path.join(new_root, "*-*", "*", "*", "done"))
    ok, calm_days, run_days, resets, removed, big = 0, 0, 0, 0, [], []
    agree = n_cmp = 0
    worst = []
    for done in runs:
        base = os.path.dirname(done)
        rel = os.path.relpath(base, new_root)
        with open(done, encoding="utf-8") as f:
            status = f.read()
        ok += status.startswith("v4 ok")
        with open(os.path.join(base, "resets.json"), encoding="utf-8") as f:
            log = json.load(f)
        calm_days += len(log["calm_days"])
        season = int(rel.split(os.sep)[0].split("-")[1])
        run_days += (date(season + 1, 4, 30) - date(season, 10, 2)).days + 1
        for _t, s, h in log["bare"] + log["bare5"]:
            resets += 1
            removed.append(h)
            if h > BARE_RETRY_CM:
                big.append((rel, s, h))
        old_done = os.path.join(old_root, rel, "done")
        if not os.path.exists(old_done):
            continue
        with open(old_done, encoding="utf-8") as f:
            old_status = f.read()
        if not old_status.startswith("v3 ok"):
            continue
        sid = os.path.basename(base)
        for pro in glob.glob(os.path.join(base, "output", "slopes", sid, "*.pro")):
            old_pro = os.path.join(old_root, rel, "output", "slopes", sid, os.path.basename(pro))
            if not os.path.exists(old_pro):
                continue
            a, b = hs_at_9(pro), hs_at_9(old_pro)
            diffs = [abs(a[d] - b[d]) for d in a.keys() & b.keys()]
            n_cmp += len(diffs)
            agree += sum(x <= 0.5 for x in diffs)
            if diffs:
                worst.append((max(diffs), f"{rel}{os.sep}{os.path.basename(pro)}"))
    n = len(runs)
    worst.sort(reverse=True)
    pc = lambda a, b: 100 * a / b if b else float("nan")
    c1, c2, c3 = ok >= 0.95 * 144, pc(calm_days, run_days) <= 1.0, pc(agree, n_cmp) >= 99.0
    L = ["# Test 8: chunked drift runs with bare resets — acceptance check", "",
         f"Runs: {n}. Criteria from docs/model-testing.md, 'Test 8 method'.", "",
         "| Criterion | Result | Pass |", "|---|---|---|",
         f"| 1. ≥ 95 % of runs complete the season | {ok} of {n} ({pc(ok, n):.0f} %) | {'yes' if c1 else 'no'} |",
         f"| 2. days without drift ≤ 1 % of run-days | {calm_days} of {run_days} ({pc(calm_days, run_days):.2f} %) "
         f"| {'yes' if c2 else 'no'} |",
         f"| 3. 09:00 depth within 0.5 cm of test 7b on ≥ 99 % of slope-days (runs that finished in 7b) "
         f"| {pc(agree, n_cmp):.2f} % of {n_cmp} | {'yes' if c3 else 'no'} |",
         f"| 4. resets (descriptive) | {resets} resets, {sum(removed):.1f} cm removed in all, largest "
         f"{max(removed, default=0):.1f} cm, over 5 cm: {len(big)} | – |", "",
         "Largest depth differences against test 7b (cm): " + "; ".join(f"{p} {d:.1f}" for d, p in worst[:8]), "",
         "Failed runs: " + "; ".join(os.path.relpath(os.path.dirname(d), new_root) for d in runs
                                     if not open(d, encoding="utf-8").read().startswith("v4 ok")), ""]
    if big:
        L.append("Resets over 5 cm: " + "; ".join(f"{r} {s} {h} cm" for r, s, h in big))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def accept_8c(out_path: str) -> int:
    """Test 8c acceptance check (criteria in docs/model-testing.md, 'Test 8c method')."""
    configure("8c")
    new_root, old_root = DRIFT_DIR, os.path.join(ROOT, "runs", TESTS["7b"][0])
    runs = sorted(glob.glob(os.path.join(new_root, "*-*", "*", "*", "done")))
    ok, calm_days, run_days, after_days, removed, big, restarts, failed = 0, 0, 0, 0, [], [], [], []
    pure = pure_restarted = n_cmp = n_same = 0
    mismatch = []
    for done in runs:
        base = os.path.dirname(done)
        rel = os.path.relpath(base, new_root)
        with open(done, encoding="utf-8") as f:
            status = f.read().strip()
        ok += status.startswith("v5 ok")
        if not status.startswith("v5 ok"):
            failed.append(f"{rel} ({status[3:]})")
        with open(os.path.join(base, "resets.json"), encoding="utf-8") as f:
            log = json.load(f)
        calm_days += len(log["calm_days"])
        season = int(rel.split(os.sep)[0].split("-")[1])
        last = date(season + 1, 4, 30)
        run_days += (last - date(season, 10, 2)).days + 1
        restarts.append(len(log["breaks"]))
        if log["breaks"]:
            after_days += (last - date.fromisoformat(log["breaks"][0][1])).days + 1
        for _t, s, h in log["bare"] + log["bare5"]:
            removed.append(h)
            if h > BARE_RETRY_CM:
                big.append((rel, s, h))
        old_done = os.path.join(old_root, rel, "done")
        if not os.path.exists(old_done):
            continue
        with open(old_done, encoding="utf-8") as f:
            if f.read().strip() != "v3 ok":
                continue
        pure += 1
        if log["breaks"]:
            pure_restarted += 1
            continue
        sid = os.path.basename(base)
        for pro in glob.glob(os.path.join(base, "output", "slopes", sid, "*.pro")):
            old_pro = os.path.join(old_root, rel, "output", "slopes", sid, os.path.basename(pro))
            a, b = hs_at_9(pro), hs_at_9(old_pro) if os.path.exists(old_pro) else {}
            same = sum(a.get(d) == b.get(d) for d in a.keys() | b.keys())
            n_cmp += len(a.keys() | b.keys())
            n_same += same
            if same < len(a.keys() | b.keys()):
                mismatch.append(f"{rel}{os.sep}{os.path.basename(pro)}")
    n = len(runs)
    pc = lambda a, b: 100 * a / b if b else float("nan")
    rs = sorted(restarts)
    c1, c2, c3 = ok >= 0.95 * 144, pc(calm_days, run_days) <= 1.0, n_cmp > 0 and n_same == n_cmp
    L = ["# Test 8c: restart only where a run breaks — acceptance check", "",
         f"Runs: {n}. Criteria from docs/model-testing.md, 'Test 8c method'.", "",
         "| Criterion | Result | Pass |", "|---|---|---|",
         f"| 1. ≥ 95 % of runs complete the season | {ok} of {n} ({pc(ok, n):.0f} %) | {'yes' if c1 else 'no'} |",
         f"| 2. days without drift ≤ 1 % of run-days | {calm_days} of {run_days} ({pc(calm_days, run_days):.2f} %) "
         f"| {'yes' if c2 else 'no'} |",
         f"| 3. identical to test 7b where nothing breaks ({pure} runs clean in 7b; {pure_restarted} of them "
         f"restarted here, expected 0) | {n_same} of {n_cmp} slope-days identical | {'yes' if c3 else 'no'} |",
         f"| 4. restarts and resets (descriptive) | restarts per run: median {rs[len(rs) // 2] if rs else 0}, "
         f"largest {max(rs, default=0)}, runs with none {rs.count(0)}; slope-days after a restart "
         f"{pc(after_days, run_days):.1f} %; {len(removed)} resets, {sum(removed):.1f} cm removed, largest "
         f"{max(removed, default=0):.1f} cm, over 5 cm: {len(big)} | – |", "",
         "Failed runs: " + ("; ".join(failed) or "none"), ""]
    if mismatch:
        L.append("Not identical to test 7b: " + "; ".join(mismatch[:20]))
    if big:
        L.append("Resets over 5 cm: " + "; ".join(f"{r} {s} {h} cm" for r, s, h in big))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--signals", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--accept", action="store_true", help="test 8 acceptance check")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    ap.add_argument("--mountain", choices=sorted(MOUNTAINS))
    ap.add_argument("--season", type=int, choices=SEASONS)
    ap.add_argument("--test", choices=sorted(TESTS), default="7b")
    ap.add_argument("--out")
    a = ap.parse_args()
    configure(a.test)
    a.out = a.out or os.path.join(DRIFT_DIR, "report.md")
    if a.run:
        run_all(a.test, a.workers, a.mountain, a.season)
    if a.signals:
        for m, s in itertools.product(MOUNTAINS, SEASONS):
            if (a.mountain is None or m == a.mountain) and (a.season is None or s == a.season):
                compute_signals(m, s)
    if a.report:
        report(a.out)
    if a.accept and a.test == "8c":
        accept_8c(os.path.join(ROOT, "runs", TESTS["8c"][0], "accept.md"))
    elif a.accept:
        accept(os.path.join(ROOT, "runs", TESTS["8"][0], "accept.md"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
