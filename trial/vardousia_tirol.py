# Rucksack — Vardousia trial, variants 9 and 10: AWSOME's Tirol setup (D-37 step 2, A-24).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Two more variants on the same data, dates and points as vardousia_trial.py, both ECMWF IFS:

  ecmwf_ifs_tirol_p1.2     The Tirol operational setup: SNOWPACK settings from AWSOME profsnow's
                           `nwp-pre.ini` (the "nwp-pre" flavor that recipes/tirol26.yaml uses),
                           longwave generated inside SNOWPACK from cloud cover (`cloudiness:
                           tau_cld`), slopes at 38 degrees.
  ecmwf_ifs_iswr_p1.2_s38  The best of the eight existing variants (ECMWF, longwave from shortwave
                           clearness, +1.2 C) with only the slope angle changed to 38 degrees, so a
                           difference can be pinned on the slope angle or on the rest of the setup.

Adaptations, all forced by the SNOWPACK 3.7.0 / MeteoIO 2.11 release or by private AWSOME code:
  - Cloud cover reaches SNOWPACK as TAU_CLD, which MeteoIO turns back into a cloud fraction with
    Kasten's law; we write the inverse, so the generator sees Open-Meteo's cloud fraction. How the
    Tirol chain converts its CLD to TAU_CLD lives in a module that isn't public.
  - The longwave generator (MeteoIO ALLSKY_LW, type Omstedt) is configured here; the template
    leaves it commented out and the private chain wires it. Omstedt is the type in that comment.
  - Resampling keys are rewritten from MeteoIO's newer ARGn syntax to 2.11's per-algorithm syntax.
  - The [Output] section is ours (hourly .pro and SMET time series, as the scoring scripts read);
    output settings don't change the simulation.
  - The Tirol inputs VW_MAX (gusts) is left out: it only feeds snow drift, which is off (A-11).
  - The flat point is kept, as in the other variants, for comparison.

Usage:  .venv/Scripts/python trial/vardousia_tirol.py [--snowpack PATH] [--test]
"""

import argparse
import configparser
import itertools
import os
import re
import subprocess
import sys
from datetime import date

from openavy.config_writer import write_ini, write_sno
from openavy.smet_reader import Station

from vardousia_trial import (ELEVATIONS, END, LAT, LON, ROOT, RUN_BEGIN, RUN_DIR, START,
                             fetch, patch_ini, write_smet)

MODEL = "ecmwf_ifs"
TIROL_ANGLE = 38.0
ASPECTS = {"flat": (0.0, 0.0), "N": (0.0, TIROL_ANGLE), "E": (90.0, TIROL_ANGLE),
           "S": (180.0, TIROL_ANGLE), "W": (270.0, TIROL_ANGLE)}
TEMPLATE = os.path.join(ROOT, "vendor", "awsome", "profsnow", "src", "profsnow", "snowpack",
                        "templates", "nwp-pre.ini")


def read_ini(path: str) -> configparser.ConfigParser:
    cfg = configparser.ConfigParser(delimiters=("=",), interpolation=None)  # keys contain "::"
    cfg.optionxform = str
    cfg.read(path, encoding="utf-8")
    return cfg


def resampling_for_meteoio_2_11(section: dict) -> dict:
    """Rewrite `X::ARGn::OPT` (newer MeteoIO) as `X::ALGORITHM::OPT` (2.11), where ALGORITHM is
    the value of `X::RESAMPLEn`."""
    out = {}
    for key, val in section.items():
        m = re.fullmatch(r"(\w+)::ARG(\d+)::(\w+)", key, flags=re.IGNORECASE)
        if m:
            algo = section[f"{m[1]}::RESAMPLE{m[2]}"]
            out[f"{m[1]}::{algo}::{m[3]}"] = val
        else:
            out[key] = val
    return out


def tirol_ini(ini_path: str, smet_dir: str, sno_dir: str, out_dir: str, reference_ini: str) -> None:
    """The Tirol settings file: profsnow's nwp-pre template with its placeholders filled in."""
    cfg = read_ini(TEMPLATE)
    ref = read_ini(reference_ini)  # an openavy-written ini from this variant, for coordinates and output
    for sec in ("INPUT", "OUTPUT"):
        cfg[sec]["COORDSYS"] = ref["Input"]["COORDSYS"]
        cfg[sec]["COORDPARAM"] = ref["Input"]["COORDPARAM"]
    cfg["INPUT"]["METEOPATH"] = smet_dir
    cfg["INPUT"]["SNOWPATH"] = sno_dir
    cfg["OUTPUT"] = dict(ref["Output"])  # ours: hourly output that the scoring scripts read
    cfg["OUTPUT"]["METEOPATH"] = out_dir
    cfg["SNOWPACKADVANCED"]["NUMBER_SLOPES"] = "1"
    cfg["SNOWPACKADVANCED"]["MEAS_INCOMING_LONGWAVE"] = "FALSE"  # profsnow: FALSE when no ILWR in SMET
    cfg["INTERPOLATIONS1D"] = resampling_for_meteoio_2_11(dict(cfg["INTERPOLATIONS1D"]))
    cfg["GENERATORS"]["ILWR::GENERATOR1"] = "ALLSKY_LW"
    cfg["GENERATORS"]["ILWR::ARG1::TYPE"] = "Omstedt"
    cfg["GENERATORS"]["ILWR::ARG1::USE_RSWR"] = "FALSE"  # the template's USE_OSWR, 2.11 name
    with open(ini_path, "w", encoding="utf-8") as f:
        cfg.write(f)


def run_snowpack(snowpack: str, ini: str, out_dir: str, end: str,
                 begin: str = RUN_BEGIN) -> tuple[int, list[str]]:
    cmd = [snowpack, "-b", begin, "-e", end, "-c", ini]
    log = os.path.join(out_dir, "snowpack.log")
    with open(log, "w", encoding="utf-8") as lf:
        # stdin closed: on Windows SNOWPACK waits for a keypress after an error.
        rc = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                            cwd=os.path.dirname(ini), timeout=3600).returncode
    with open(log, encoding="utf-8", errors="replace") as lf:
        errors = [ln.strip() for ln in lf if ln.startswith("[E]")]
    return rc, errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snowpack", default=r"C:\Program Files\Snowpack\bin\snowpack.exe")
    ap.add_argument("--test", action="store_true", help="3 days only")
    args = ap.parse_args()

    data = {z: fetch(MODEL, z) for z in ELEVATIONS}  # cached by vardousia_trial.py
    end = "2025-10-03T23:00" if args.test else f"{END}T23:00"
    failures = 0
    for variant, tirol in (("ecmwf_ifs_tirol_p1.2", True), ("ecmwf_ifs_iswr_p1.2_s38", False)):
        base = os.path.join(RUN_DIR, variant)
        smet_dir, sno_dir, ini_dir, out_dir = (os.path.join(base, d) for d in ("smet", "sno", "ini", "output"))
        for d in (smet_dir, sno_dir, ini_dir, out_dir):
            os.makedirs(d, exist_ok=True)
        missing = 0
        ini = None
        for z, (aspect, (azi, angle)) in itertools.product(ELEVATIONS, ASPECTS.items()):
            sid = f"VAR{z}{aspect}"
            missing += write_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, z, azi, angle,
                                  data[z], with_ilwr=False, with_tau_cld=tirol)
            station = Station(sid, LAT, LON, float(z), azi, angle, False)
            ini = write_ini(station, smet_dir, sno_dir, out_dir, ini_dir, wind_drift=False)
            write_sno(station, sno_dir, date.fromisoformat(START))
            patch_ini(ini, "1.2")
        if tirol:
            run_ini = os.path.join(ini_dir, "tirol.ini")
            tirol_ini(run_ini, smet_dir, sno_dir, out_dir, ini)
        else:
            run_ini = ini
        rc, errors = run_snowpack(args.snowpack, run_ini, out_dir, end)
        status = "ok" if rc == 0 and not errors else f"FAILED (exit {rc}, {len(errors)} errors)"
        failures += status != "ok"
        print(f"{variant:24s} missing values={missing:5d}  {status}", flush=True)
        for e in errors[:5]:
            print("    ", e, flush=True)
    print(f"done, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
