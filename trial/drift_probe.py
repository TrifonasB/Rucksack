# Rucksack — test 7b feasibility probe: does SNOWPACK 3.7.0 run virtual slopes with snow drift?
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
One station (Vardousia 2,300 m, ECMWF, season 2025-26, 1 Dec - 15 Jan) as a flat main station plus
4 virtual slopes (N, E, S, W at 30 degrees), run three ways:
  none   SNOW_EROSION / SNOW_REDISTRIBUTION off (as in tests 1-7)
  stock  SNOW_EROSION = TRUE, SNOW_REDISTRIBUTION = TRUE (classic SNOWPACK virtual slopes)
  nve    SNOW_EROSION = REDEPOSIT, SNOW_REDISTRIBUTION = ADVANCED (openavy / NVE branch values)
Drift wind: ICON-EU free-air wind at 2,300 m (test 7, W2) written as VW_DRIFT and as DW.
Prints, per setup, SNOWPACK's exit code and errors, and the snow depth of each slope on a few dates.
Usage:  .venv/Scripts/python trial/drift_probe.py
"""

import configparser
import os
import subprocess
import sys
from datetime import date, datetime

from openavy.config_writer import VIRTUAL_SLOPE_AZIMUTHS, write_ini, write_slope_snos
from openavy.smet_reader import Station
from snowpacktools.snowpro import snowpro

from asg_mechanisms import MOUNTAINS, RUN_DIR, fetch
from vardousia_trial import patch_ini, write_smet
from wind_slab import fetch_extra, free_air, UPPER

SNOWPACK = r"C:\Program Files\Snowpack\bin\snowpack.exe"
MOUNTAIN, SEASON, MODEL, Z = "vardousia", 2025, "ecmwf_ifs", 2300
BEGIN, END = "2025-12-01T00:00", "2026-01-15T23:00"
SETUPS = {"none": ("NONE", "NONE"), "stock": ("TRUE", "TRUE"), "nve": ("REDEPOSIT", "ADVANCED")}
DATES = ("2025-12-31T09:00", "2026-01-05T09:00", "2026-01-10T09:00", "2026-01-15T09:00")


def drift_smet(path: str, sid: str, data: dict, ws: dict, wd: dict, lat: float, lon: float) -> None:
    """The usual SMET, with DW replaced by the free-air direction and a VW_DRIFT column added."""
    write_smet(path, sid, Z, 0.0, 0.0, data, with_ilwr=False, lat=lat, lon=lon)
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    out, in_data = [], False
    for ln in lines:
        if ln.startswith("fields"):
            out.append(ln + " VW_DRIFT")
            continue
        if ln == "[DATA]":
            in_data = True
            out.append(ln)
            continue
        if in_data and ln:
            cols = ln.split("\t")
            t = datetime.fromisoformat(cols[0][:16])
            v, d = ws.get(t), wd.get(t)
            cols[5] = "-999" if d is None else f"{d:.0f}"  # DW
            cols.append("-999" if v is None else f"{v:.2f}")
            ln = "\t".join(cols)
        out.append(ln)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    _p, lat, lon = MOUNTAINS[MOUNTAIN]
    data = fetch(MOUNTAIN, SEASON, MODEL, Z)
    ws, wd = free_air(fetch_extra(MOUNTAIN, SEASON, "icon_eu", UPPER, "upper"), float(Z))
    for name, (erosion, redis) in SETUPS.items():
        base = os.path.join(RUN_DIR, "drift-probe", name)
        smet_dir, sno_dir, ini_dir, out_dir = (os.path.join(base, d) for d in ("smet", "sno", "ini", "output"))
        for d in (smet_dir, sno_dir, ini_dir, out_dir):
            os.makedirs(d, exist_ok=True)
        sid = f"VAR{Z}"
        drift_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, data, ws, wd, lat, lon)
        station = Station(sid, lat, lon, float(Z), 0.0, 30.0, False)
        ini = write_ini(station, smet_dir, sno_dir, out_dir, ini_dir, wind_drift=True)
        write_slope_snos(station, sno_dir, date(2025, 12, 1))
        patch_ini(ini, "1.2")
        cfg = configparser.ConfigParser(delimiters=("=",), interpolation=None)
        cfg.optionxform = str
        cfg.read(ini, encoding="utf-8")
        cfg["SnowpackAdvanced"]["SNOW_EROSION"] = erosion
        cfg["SnowpackAdvanced"]["SNOW_REDISTRIBUTION"] = redis
        with open(ini, "w", encoding="utf-8") as f:
            cfg.write(f)
        log = os.path.join(base, "snowpack.log")
        with open(log, "w", encoding="utf-8") as lf:
            rc = subprocess.run([SNOWPACK, "-b", BEGIN, "-e", END, "-c", ini], stdout=lf, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, cwd=ini_dir, timeout=3600).returncode
        with open(log, encoding="utf-8", errors="replace") as lf:
            msgs = [ln.strip() for ln in lf if ln.startswith(("[E]", "[W]"))]
        print(f"\n== {name}: SNOW_EROSION={erosion} SNOW_REDISTRIBUTION={redis}  exit {rc}")
        for m in msgs[:6]:
            print("   ", m[:200])
        pro_dir = os.path.join(out_dir, "slopes", sid)
        pros = sorted(p for p in os.listdir(pro_dir) if p.endswith(".pro")) if os.path.isdir(pro_dir) else []
        print("    .pro files:", pros)
        for p in pros:
            profs = snowpro.read_pro(os.path.join(pro_dir, p), res="1h")[0]
            hs = []
            for t in DATES:
                q = profs.get(datetime.fromisoformat(t))
                h = q.get("height", []) if q else []
                hs.append(f"{(h[-1] if len(h) else 0.0):6.1f}")
            print(f"    {p:14s} HS (cm) on {', '.join(t[:10] for t in DATES)}: {' '.join(hs)}")
    print("\nvirtual slope k faces", dict(enumerate(VIRTUAL_SLOPE_AZIMUTHS, start=1)))
    # What a drifted layer looks like: top 80 cm of the E slope (lee of the W wind) with and without drift
    when = datetime.fromisoformat("2026-01-10T09:00")
    for name in ("none", "stock"):
        p = snowpro.read_pro(os.path.join(RUN_DIR, "drift-probe", name, "output", "slopes", "VAR2300", "VAR23002.pro"),
                             res="1h")[0][when]
        print(f"\n{name} E slope {when}: keys {sorted(p)}")
        h = p["height"]
        for i in range(len(h) - 1, -1, -1):
            if h[-1] - h[i] > 80:
                break
            row = {k: p[k][i] for k in p if k not in ("height",) and hasattr(p[k], "__len__") and len(p[k]) == len(h)}
            print(f"  top {h[i]:6.1f}  " + "  ".join(f"{k}={v:.4g}" if isinstance(v, float) else f"{k}={v}"
                                                   for k, v in row.items() if k in
                                                   ("density", "grain_type", "age", "mk", "grain_size", "hardness")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
