# Rucksack — probe: can a drift run be split into restartable chunks, and can a slope be reset to bare?
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Feasibility probe, no results used for any test. Olympus 2,300 m, 2025-26, ECMWF, N/E/S/W slopes
(test 7b crashed it on 19 Oct 2025 with slope 3 at 0.3 cm). Steps:
  1. one run, 2 Oct -> 8 Oct, written to state files (SNOW_WRITE, same folder in and out);
  2. a second run from that state, 8 Oct -> 14 Oct (no -b: SNOWPACK starts at the .sno ProfileDate);
  3. report the files written, whether .pro files are appended or overwritten, and the slope depths;
  4. reset slope 3 to bare ground (empty .sno at the same ProfileDate) and run 14 Oct -> 16 Oct.

Usage:  .venv/Scripts/python trial/restart_probe.py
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
from crash_diag import last_profile
from drift_run import ANGLE, AZI, ROTATIONS, SNOWPACK, UPPER, configure, drift_smet, fetch_extra, free_air
from vardousia_trial import ROOT, patch_ini

PROBE = os.path.join(ROOT, "runs", "restart-probe")


def header(path: str) -> dict:
    out = {}
    with open(path, encoding="utf-8") as f:
        for ln in f:
            if ln.startswith("[DATA]"):
                break
            if "=" in ln:
                k, v = ln.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def first_time(pro: str):
    with open(pro, encoding="utf-8", errors="replace") as f:
        for ln in f:
            if ln.startswith("0500,") and ln[5:6].isdigit():
                return ln[5:].strip()
    return None


def run(ini: str, ini_dir: str, end: str, begin: str | None, log: str) -> int:
    cmd = [SNOWPACK, "-e", end, "-c", ini] + (["-b", begin] if begin else [])  # 3.7.0 has no -r
    with open(log, "w", encoding="utf-8") as lf:
        return subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=ini_dir,
                              timeout=3600).returncode


def show(out_dir: str, sno: str, sid: str, label: str) -> None:
    print(f"\n== {label}")
    for p in sorted(glob.glob(os.path.join(sno, "*"))):
        h = header(p) if p.endswith(".sno") else {}
        print(f"  sno dir: {os.path.basename(p)}  ProfileDate={h.get('ProfileDate')} HS_Last={h.get('HS_Last')} "
              f"layers={h.get('nSnowLayerData')}")
    for p in sorted(glob.glob(os.path.join(out_dir, "**", "*.pro"), recursive=True)):
        t, hs, n = last_profile(p)
        print(f"  {os.path.relpath(p, out_dir)}: first {first_time(p)}, last {t}, HS {hs:.1f} cm ({n} el.)")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    configure("7b")
    shutil.rmtree(PROBE, ignore_errors=True)
    mountain, season, model, z, rot = "olympus", 2025, "ecmwf_ifs", 2300, 0
    _p, lat, lon = MOUNTAINS[mountain]
    sid = f"{MOUNTAINS[mountain][0]}{z}"
    smet_dir, sno_dir, ini_dir, out_dir = (os.path.join(PROBE, d) for d in ("smet", "sno", "ini", "output"))
    for d in (smet_dir, sno_dir, ini_dir, out_dir):
        os.makedirs(d, exist_ok=True)
    station = Station(sid, lat, lon, float(z), 0.0, ANGLE, False)
    ini = write_ini(station, smet_dir, sno_dir, out_dir, ini_dir, wind_drift=True)
    folder = slope_sno_dir(sno_dir, sid)
    os.makedirs(folder, exist_ok=True)
    d0 = date(2025, 10, 1)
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
    cfg["Output"]["SNOW_WRITE"] = "TRUE"
    cfg["Output"]["SNOWPATH"] = folder
    with open(ini, "w", encoding="utf-8") as f:
        cfg.write(f)
    ws, wd = free_air(fetch_extra(mountain, season, "icon_eu", UPPER, "upper"), float(z))
    drift_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, z, fetch(mountain, season, model, z), ws, wd, rot, lat, lon)

    rc = run(ini, ini_dir, "2025-10-08T00:00", "2025-10-02T00:00", os.path.join(PROBE, "log1.txt"))
    print(f"run 1 exit {rc}")
    show(out_dir, folder, sid, "after run 1 (2 -> 8 Oct)")
    rc = run(ini, ini_dir, "2025-10-14T00:00", None, os.path.join(PROBE, "log2.txt"))
    print(f"run 2 exit {rc}")
    show(out_dir, folder, sid, "after run 2 (8 -> 14 Oct, from state)")
    h = header(os.path.join(folder, f"{sid}3.sno"))
    _write_sno_file(os.path.join(folder, f"{sid}3.sno"), station, f"{sid}3", ANGLE, AZI[ROTATIONS[rot][2]],
                    h["ProfileDate"])
    rc = run(ini, ini_dir, "2025-10-16T00:00", None, os.path.join(PROBE, "log3.txt"))
    print(f"run 3 exit {rc}")
    show(out_dir, folder, sid, "after resetting slope 3 to bare, run 3 (14 -> 16 Oct)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
