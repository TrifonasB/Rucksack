# Rucksack — SNOWPACK trial on the Vardousia avalanche of 25 Dec 2025 (decision D-35).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Fetch Open-Meteo historical forecasts for the Vardousia accident slope, write SMET input,
generate SNOWPACK configurations with openavy, patch them per variant, and run SNOWPACK.

Variants (D-35):
  model   : icon_eu, ecmwf_ifs
  longwave: "iswr"  -> MeteoIO ALLSKY_LW (Omstedt) from shortwave clearness (openavy default)
            "cloud" -> ILWR computed here from cloud cover, temperature and humidity
                       (Brutsaert 1975 clear-sky emissivity, Unsworth & Monteith 1975 cloud term)
  rain    : THRESH_RAIN +1.2 C (SNOWPACK default) vs -0.5 C (Bellaire & Jamieson 2013)
Points  : 2,000 m and 2,300 m; flat plus N, E, S, W slopes at 30 degrees.

Usage:  .venv/Scripts/python trial/vardousia_trial.py [--snowpack PATH] [--fetch-only]
"""

import argparse
import configparser
import itertools
import json
import math
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import date

from openavy.config_writer import write_ini, write_sno
from openavy.smet_reader import Station

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN_DIR = os.path.join(ROOT, "runs", "vardousia-2025")
CACHE_DIR = os.path.join(RUN_DIR, "cache")

# Victims' location from the accident report: N 38 41.0645' E 022 08.6867' (2,220 m).
LAT = round(38 + 41.0645 / 60, 5)
LON = round(22 + 8.6867 / 60, 5)
ELEVATIONS = (2000, 2300)
ASPECTS = {"flat": (0.0, 0.0), "N": (0.0, 30.0), "E": (90.0, 30.0), "S": (180.0, 30.0), "W": (270.0, 30.0)}
START, END = "2025-10-01", "2025-12-27"
RUN_BEGIN = "2025-10-02T00:00"  # one day after the data starts: SNOWPACK reads PSUM one step back
MODELS = ("icon_eu", "ecmwf_ifs")
LONGWAVE = ("iswr", "cloud")
RAIN_THRESHOLDS = {"p1.2": "1.2", "m0.5": "-0.5"}

HOURLY = ("temperature_2m,relative_humidity_2m,soil_temperature_6cm,precipitation,"
          "wind_speed_10m,wind_direction_10m,shortwave_radiation,cloud_cover")
API = "https://historical-forecast-api.open-meteo.com/v1/forecast"
SIGMA = 5.670374419e-8  # Stefan-Boltzmann, W m-2 K-4


def fetch(model: str, elevation: int) -> dict:
    """Hourly Open-Meteo historical forecast for one model and elevation, cached on disk."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, f"{model}_{elevation}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    params = {
        "latitude": LAT, "longitude": LON, "elevation": elevation,
        "start_date": START, "end_date": END, "hourly": HOURLY, "models": model,
        "timezone": "UTC", "wind_speed_unit": "ms",
    }
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=120) as resp:
        data = json.load(resp)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    time.sleep(1)  # be gentle with the free API
    return data


def ilwr_from_cloud(ta_c: float, rh_pct: float, cloud_pct: float) -> float:
    """Incoming longwave (W m-2): Brutsaert (1975) clear-sky emissivity with the
    Unsworth & Monteith (1975) cloud correction, eps = (1 - 0.84 c) eps_cs + 0.84 c."""
    t = ta_c + 273.15
    es = 6.112 * math.exp(17.62 * ta_c / (243.12 + ta_c))  # hPa, Magnus over water
    e = es * rh_pct / 100.0
    eps_cs = 1.24 * (e / t) ** (1.0 / 7.0)
    c = max(0.0, min(1.0, cloud_pct / 100.0))
    eps = (1.0 - 0.84 * c) * eps_cs + 0.84 * c
    return eps * SIGMA * t ** 4


def tau_cld_from_cloud(cloud_pct: float) -> float:
    """Cloud transmissivity for MeteoIO's TAU_CLD field. MeteoIO 2.11 turns TAU_CLD back into a
    cloud fraction with Kasten's law, c = ((1 - tau) / 0.75) ** (1 / 3.4); this is its inverse,
    so the longwave generator receives exactly Open-Meteo's cloud fraction."""
    c = max(0.0, min(1.0, cloud_pct / 100.0))
    return 1.0 - 0.75 * c ** 3.4


def write_smet(path: str, station_id: str, elevation: int, slope_azi: float, slope_angle: float,
               data: dict, with_ilwr: bool, with_tau_cld: bool = False,
               lat: float = LAT, lon: float = LON) -> int:
    """Write one SMET input file; returns the number of hours with a missing value.
    lat/lon go in the header, where MeteoIO reads them for the sun's position."""
    h = data["hourly"]
    fields = (["timestamp", "TA", "RH", "TSG", "VW", "DW", "ISWR", "PSUM"] + (["ILWR"] if with_ilwr else [])
              + (["TAU_CLD"] if with_tau_cld else []))
    missing = 0
    rows = []
    for i, t in enumerate(h["time"]):
        ta, rh = h["temperature_2m"][i], h["relative_humidity_2m"][i]
        tsg, vw = h["soil_temperature_6cm"][i], h["wind_speed_10m"][i]
        dw, iswr = h["wind_direction_10m"][i], h["shortwave_radiation"][i]
        psum, cc = h["precipitation"][i], h["cloud_cover"][i]

        def f(v, fmt, conv=lambda x: x):
            nonlocal missing
            if v is None:
                missing += 1
                return "-999"
            return format(conv(v), fmt)

        vals = [t + ":00", f(ta, ".3f", lambda x: x + 273.15), f(rh, ".4f", lambda x: x / 100),
                f(tsg, ".3f", lambda x: x + 273.15) if tsg is not None else "273.150",
                f(vw, ".3f"), f(dw, ".0f"), f(iswr, ".0f"), f(psum, ".3f")]
        if with_ilwr:
            vals.append(f"{ilwr_from_cloud(ta, rh, cc):.1f}" if None not in (ta, rh, cc) else "-999")
        if with_tau_cld:
            vals.append(f(cc, ".4f", tau_cld_from_cloud))
        rows.append("\t".join(vals))
    header = (
        "SMET 1.1 ASCII\n[HEADER]\n"
        f"station_id = {station_id}\nstation_name = {station_id}\n"
        f"latitude = {lat}\nlongitude = {lon}\naltitude = {elevation:.1f}\n"
        f"slope_azi = {slope_azi:.1f}\nslope_angle = {slope_angle:.1f}\ncanopy = false\n"
        "nodata = -999\ntz = 0\n"
        f"fields = {' '.join(fields)}\n[DATA]\n"
    )
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(header + "\n".join(rows) + "\n")
    return missing


def patch_ini(path: str, rain_threshold: str) -> None:
    """Apply the variant's rain/snow threshold to an openavy-generated .ini, and adapt the
    settings openavy writes for MeteoIO master to the MeteoIO 2.11 bundled with SNOWPACK 3.7.0."""
    cfg = configparser.ConfigParser(delimiters=("=",))  # MeteoIO keys contain "::"
    cfg.optionxform = str
    cfg.read(path, encoding="utf-8")
    cfg["SnowpackAdvanced"]["THRESH_RAIN"] = rain_threshold
    # MeteoIO 2.11 has no SUPPR "duplicates" time filter.
    for key in ("TIME::filter1", "TIME::arg1::type"):
        cfg["Filters"].pop(key, None)
    # Hourly time-series output (HN24, wind_trans24, HS_mod, MS_Water, SWE, VW_drift), which AVAPRO reads.
    cfg["Output"]["TS_WRITE"] = "TRUE"
    cfg["Output"]["TS_FORMAT"] = "SMET"  # 3.7.0 defaults to the older .met format
    cfg["Output"]["TS_START"] = "0"
    cfg["Output"]["TS_DAYS_BETWEEN"] = "4.1666e-2"
    # MeteoIO 2.11 uses the older ACCUMULATE syntax (openavy's "mac" variant).
    cfg["Interpolations1D"] = {
        "ENABLE_RESAMPLING": "TRUE",
        "WINDOW_SIZE": "43200",
        "PSUM::RESAMPLE1": "ACCUMULATE",
        "PSUM::ACCUMULATE::MAX_GAP_SIZE": "43200",
        "PSUM::ACCUMULATE::PERIOD": "3600",
    }
    with open(path, "w", encoding="utf-8") as f:
        cfg.write(f)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snowpack", default=r"C:\Program Files\Snowpack\bin\snowpack.exe")
    ap.add_argument("--fetch-only", action="store_true")
    ap.add_argument("--test", action="store_true", help="one variant, one slope, 3 days")
    args = ap.parse_args()

    data = {(m, z): fetch(m, z) for m in MODELS for z in ELEVATIONS}
    for (m, z), d in data.items():
        h = d["hourly"]
        print(f"fetched {m} {z} m: {len(h['time'])} hours, "
              f"model grid elevation {d.get('elevation')} m")
    if args.fetch_only:
        return 0

    failures = 0
    for model, lw, (rain_key, rain_val) in itertools.product(MODELS, LONGWAVE, RAIN_THRESHOLDS.items()):
        variant = f"{model}_{lw}_{rain_key}"
        base = os.path.join(RUN_DIR, variant)
        smet_dir, sno_dir, ini_dir, out_dir = (os.path.join(base, d) for d in ("smet", "sno", "ini", "output"))
        for d in (smet_dir, sno_dir, ini_dir, out_dir):
            os.makedirs(d, exist_ok=True)
        # One SMET + .sno per slope; SNOWPACK then runs every station in METEOPATH in one go.
        ini = None
        missing = 0
        for z, (aspect, (azi, angle)) in itertools.product(ELEVATIONS, ASPECTS.items()):
            sid = f"VAR{z}{aspect}"
            missing += write_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, z, azi, angle,
                                  data[(model, z)], with_ilwr=(lw == "cloud"))
            station = Station(sid, LAT, LON, float(z), azi, angle, False)
            ini = write_ini(station, smet_dir, sno_dir, out_dir, ini_dir, wind_drift=False)
            write_sno(station, sno_dir, date.fromisoformat(START))
            patch_ini(ini, rain_val)
        end = "2025-10-03T23:00" if args.test else f"{END}T23:00"
        cmd = [args.snowpack, "-b", RUN_BEGIN, "-e", end, "-c", ini]
        log = os.path.join(out_dir, "snowpack.log")
        with open(log, "w", encoding="utf-8") as lf:
            # stdin closed: on Windows SNOWPACK waits for a keypress after an error.
            rc = subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                cwd=ini_dir, timeout=1800).returncode
        with open(log, encoding="utf-8", errors="replace") as lf:
            errors = [ln.strip() for ln in lf if ln.startswith("[E]")]
        status = "ok" if rc == 0 and not errors else f"FAILED (exit {rc}, {len(errors)} errors, see {log})"
        failures += status != "ok"
        print(f"{variant:24s} missing values={missing:5d}  {status}", flush=True)
        for e in errors[:3]:
            print("    ", e, flush=True)
        if args.test:
            return 1 if failures else 0
    print(f"done, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
