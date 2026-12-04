# Rucksack — test 8b: is SNOWPACK repeatable, and does a restart from saved state continue the run exactly?
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Test 8b (method fixed 2026-12-04 in docs/model-testing.md, "Test 8b method", before the run).

Smolikas 2023-24, ECMWF, 2,300 m, flat + N/E/S/W (SMO2300), 2 Oct -> 1 Dec 2023, test 8 settings,
with drift and with drift off. Per setting:
  A0  continuous, no SNOW_WRITE (test 7b)      A1, A2  continuous, SNOW_WRITE (test 8), twice
  B   to 6 Nov 00:00, then restarted from the written state to 1 Dec (no -b on the second leg)
Compares every hourly profile (codes 0501 heights, 0502 density, 0503 temperature) of the 5 .pro files:
  1. A1 = A2   2. A0 = A1   3. B = A1 (first hour and code to differ, largest 09:00 depth difference)
Keeps B's state files at the restart (sno_at_restart/) for check 4, which is read by hand.

Usage:  .venv/Scripts/python trial/restart_check.py
Writes runs/restart-check/report.md.
"""

import configparser
import glob
import os
import shutil
import subprocess
import sys
from datetime import date

from openavy.config_writer import _write_sno_file, slope_sno_dir, write_ini
from openavy.smet_reader import Station

from asg_mechanisms import MOUNTAINS, fetch
from drift_run import ANGLE, AZI, ROTATIONS, SNOWPACK, UPPER, configure, drift_smet, fetch_extra, free_air
from vardousia_trial import ROOT, patch_ini

OUT = os.path.join(ROOT, "runs", "restart-check")
MOUNTAIN, SEASON, MODEL, Z, ROT = "smolikas", 2023, "ecmwf_ifs", 2300, 0
BEGIN, RESTART, END = "2023-10-02T00:00", "2023-11-06T00:00", "2023-12-01T00:00"
CODES = ("0501", "0502", "0503")


def setup(case: str, drift: bool, snow_write: bool) -> tuple[str, str, str, str]:
    """A fresh case folder like a test 8 run; returns (ini, ini_dir, state folder, profile folder)."""
    base = os.path.join(OUT, case)
    shutil.rmtree(base, ignore_errors=True)
    _p, lat, lon = MOUNTAINS[MOUNTAIN]
    sid = f"{MOUNTAINS[MOUNTAIN][0]}{Z}"
    smet_dir, sno_dir, ini_dir, out_dir = (os.path.join(base, d) for d in ("smet", "sno", "ini", "output"))
    for d in (smet_dir, sno_dir, ini_dir, out_dir):
        os.makedirs(d, exist_ok=True)
    station = Station(sid, lat, lon, float(Z), 0.0, ANGLE, False)
    ini = write_ini(station, smet_dir, sno_dir, out_dir, ini_dir, wind_drift=True)
    folder = slope_sno_dir(sno_dir, sid)
    os.makedirs(folder, exist_ok=True)
    d0 = date(SEASON, 10, 1)
    _write_sno_file(os.path.join(folder, f"{sid}.sno"), station, sid, 0.0, 0.0, d0)
    for k, aspect in enumerate(ROTATIONS[ROT], start=1):
        _write_sno_file(os.path.join(folder, f"{sid}{k}.sno"), station, f"{sid}{k}", ANGLE, AZI[aspect], d0)
    patch_ini(ini, "1.2")
    cfg = configparser.ConfigParser(delimiters=("=",), interpolation=None)
    cfg.optionxform = str
    cfg.read(ini, encoding="utf-8")
    cfg["SnowpackAdvanced"]["SNOW_EROSION"] = "TRUE" if drift else "FALSE"
    cfg["SnowpackAdvanced"]["SNOW_REDISTRIBUTION"] = "TRUE" if drift else "FALSE"
    cfg["Output"]["TS_WRITE"] = "FALSE"
    if snow_write:
        cfg["Output"]["SNOW_WRITE"] = "TRUE"
        cfg["Output"]["SNOWPATH"] = folder
    with open(ini, "w", encoding="utf-8") as f:
        cfg.write(f)
    ws, wd = free_air(fetch_extra(MOUNTAIN, SEASON, "icon_eu", UPPER, "upper"), float(Z))
    drift_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, Z, fetch(MOUNTAIN, SEASON, MODEL, Z), ws, wd, ROT, lat, lon)
    return ini, ini_dir, folder, os.path.join(out_dir, "slopes", sid)


def run(ini: str, ini_dir: str, end: str, begin: str | None, log: str) -> int:
    cmd = [SNOWPACK, "-e", end, "-c", ini] + (["-b", begin] if begin else [])
    with open(log, "a", encoding="utf-8") as lf:
        return subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=ini_dir,
                              timeout=7200).returncode


def profiles(pro: str) -> tuple[dict, int]:
    """{time: {code: raw value text}} for CODES, and the number of repeated times."""
    out, t, dup = {}, None, 0
    with open(pro, encoding="utf-8", errors="replace") as f:
        for ln in f:
            if ln.startswith("0500,") and ln[5:6].isdigit():
                t = ln[5:].strip()
                if t in out:
                    dup += 1
                    t = None
                else:
                    out[t] = {}
            elif t is not None and ln[:4] in CODES:
                out[t][ln[:4]] = ln[5:].strip()
    return out, dup


def depth(vals: dict) -> float:
    v = vals.get("0501", "").split(",")
    return float(v[-1]) if v and v[0] and int(float(v[0])) > 0 else 0.0


def compare(dir_a: str, dir_b: str) -> list[str]:
    """One line per .pro file: identical, or first differing hour and code, largest 09:00 depth difference."""
    lines = []
    for pa in sorted(glob.glob(os.path.join(dir_a, "*.pro"))):
        name = os.path.basename(pa)
        pb = os.path.join(dir_b, name)
        if not os.path.exists(pb):
            lines.append(f"- {name}: missing in the second run")
            continue
        a, dup_a = profiles(pa)
        b, dup_b = profiles(pb)
        first = None
        for t in a:  # file order is time order
            if t not in b:
                first = first or (t, "missing")
                continue
            for c in CODES:
                if a[t].get(c) != b[t].get(c):
                    first = first or (t, c)
                    break
        d9 = [abs(depth(a[t]) - depth(b[t])) for t in a if t in b and t[11:16] == "09:00"]
        extra = f"; repeated hours {dup_a}/{dup_b}" if dup_a or dup_b else ""
        if first is None and len(a) == len(b):
            lines.append(f"- {name}: identical ({len(a)} hours){extra}")
        else:
            lines.append(f"- {name}: first difference {first[0] if first else 'none'} in "
                         f"{first[1] if first else '-'}; hours {len(a)}/{len(b)}; largest 09:00 depth difference "
                         f"{max(d9, default=0):.2f} cm{extra}")
    return lines


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    configure("8")
    L = ["# Test 8b: single-slope restart check", "",
         "Method: docs/model-testing.md, 'Test 8b method'. Smolikas 2023-24, ECMWF, SMO2300, "
         f"{BEGIN} -> {END}, restart at {RESTART}.", ""]
    for drift in (True, False):
        tag = "drift" if drift else "nodrift"
        pro = {}
        for case, sw in (("A0", False), ("A1", True), ("A2", True)):
            ini, ini_dir, _f, pro[case] = setup(f"{tag}/{case}", drift, sw)
            rc = run(ini, ini_dir, END, BEGIN, os.path.join(OUT, tag, case, "snowpack.log"))
            print(f"{tag} {case}: exit {rc}", flush=True)
        ini, ini_dir, folder, pro["B"] = setup(f"{tag}/B", drift, True)
        log = os.path.join(OUT, tag, "B", "snowpack.log")
        rc1 = run(ini, ini_dir, RESTART, BEGIN, log)
        shutil.copytree(folder, os.path.join(OUT, tag, "B", "sno_at_restart"))
        rc2 = run(ini, ini_dir, END, None, log)
        print(f"{tag} B: exit {rc1}, {rc2}", flush=True)
        L += [f"## Drift {'on' if drift else 'off'}", ""]
        for title, x, y in (("1. Repeatable (A1 vs A2)", "A1", "A2"),
                            ("2. Writing state is harmless (A0 vs A1)", "A0", "A1"),
                            ("3. Restart exact (A1 vs B)", "A1", "B")):
            L += [f"**{title}**", ""] + compare(pro[x], pro[y]) + [""]
    with open(os.path.join(OUT, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
