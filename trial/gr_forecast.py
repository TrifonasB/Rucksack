# Rucksack — the Greek forecast job (docs/forecast-job.md): SNOWPACK at the 14 model ranges.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Step 1 of docs/forecast-job.md, section 2: the season run (section 4, the nightly run).

  Points (author, 2026-12-30): the ranges marked "model" in app/public/ranges.geojson, at their
    summit coordinates. Split at the treeline, 1,800 m. Upper point 2,200 m, or 150 m below a
    lower summit, rounded down to 50 m; lower point 1,600 m. Aspects N, E, S, W; 30 degrees (38 for
    Tirol). Setups as frozen: ECMWF, ICON-EU and Tirol (asg_mechanisms.VARIANTS).
  Season run: one continuous run from 1 October to the end of the day before yesterday (UTC), so
    Open-Meteo's newest past hours, which later model runs can still replace, are left to the
    forecast run. Weather from the Historical Forecast API, as in the tests. The run starts clean
    every time (exact: SNOWPACK is repeatable, test 8b) and writes each slope's state (.sno) at its
    end, for the forecast runs to start from. Profiles are cut to the last KEEP_DAYS days, which is
    all the signals read; the time series are not written.

Usage:  .venv/Scripts/python trial/gr_forecast.py season [--range vardousia] [--setup ecmwf_ifs_iswr_p1.2]
            [--to 2026-12-28] [--workers 4]
"""

import argparse
import glob
import json
import os
import shutil
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone

from openavy.config_writer import write_ini, write_sno
from openavy.smet_reader import Station

import asg_mechanisms as asg
from drift_run import run_watched
from vardousia_tirol import tirol_ini
from vardousia_trial import API, HOURLY, ROOT, patch_ini, write_smet

GR = os.path.join(ROOT, "runs", "gr")
RANGES = os.path.join(ROOT, "app", "public", "ranges.geojson")
SNOWPACK = r"C:\Program Files\Snowpack\bin\snowpack.exe"
SPLIT_M, LOW_M, HIGH_M, BELOW_SUMMIT_M = 1800, 1600, 2200, 150
ASPECTS = {a: asg.AZIMUTHS[a] for a in ("N", "E", "S", "W")}
KEEP_DAYS = 10  # profile days kept after a season run (M1d looks back 8 days from a reading)


def upper_m(summit_m: float) -> int:
    return int(min(HIGH_M, (summit_m - BELOW_SUMMIT_M) // 50 * 50))


def points() -> list[dict]:
    with open(RANGES, encoding="utf-8") as f:
        feats = json.load(f)["features"]
    out = []
    for ft in feats:
        p = ft["properties"]
        if not p.get("model"):
            continue
        lon, lat = p["summit"]
        out.append({"id": p["id"], "prefix": p["id"][:3].upper(), "lat": lat, "lon": lon,
                    "summit_m": p["summit_m"], "split_m": SPLIT_M,
                    "elevations": [LOW_M, upper_m(p["summit_m"])]})
    if len({p["prefix"] for p in out}) != len(out):
        raise SystemExit("two ranges share a station prefix")
    return out


def stations(p: dict):
    for z in p["elevations"]:
        for aspect, azi in ASPECTS.items():
            yield f"{p['prefix']}{z}{aspect}", z, aspect, azi


def season_span(today: date) -> tuple[date, date]:
    """1 October of the current season, and the season run's last day (the day before yesterday)."""
    season = asg.season_of(today)
    return date(season, 10, 1), today - timedelta(days=2)


# ---------------------------------------------------------------- weather

def fetch(p: dict, model: str, z: int, start: date, end: date, api: str = API) -> dict:
    """Hourly weather at the range's summit coordinates for the band height, cached per request.
    A cached file for the same point and an earlier end is replaced (no stale copies kept)."""
    cache = os.path.join(GR, "cache")
    os.makedirs(cache, exist_ok=True)
    kind = "past" if api == API else "ahead"
    stem = f"{p['id']}_{model}_{z}_{kind}_"
    path = os.path.join(cache, f"{stem}{start}_{end}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    params = {"latitude": p["lat"], "longitude": p["lon"], "elevation": z, "start_date": start.isoformat(),
              "end_date": end.isoformat(), "hourly": HOURLY, "models": model, "timezone": "UTC",
              "wind_speed_unit": "ms"}
    for attempt in range(6):
        try:
            with urllib.request.urlopen(api + "?" + urllib.parse.urlencode(params), timeout=180) as resp:
                data = json.load(resp)
            break
        except OSError as e:  # rate limits (429) and dropped connections: wait and retry
            if (isinstance(e, urllib.error.HTTPError) and e.code != 429) or attempt == 5:
                raise
            print(f"{type(e).__name__} at {p['id']} {model} {z} m: waiting", flush=True)
            time.sleep(70)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, path)
    for old in glob.glob(os.path.join(cache, stem + "*.json")):
        if old != path:
            os.remove(old)
    time.sleep(1)  # be gentle with the free API
    return data


def last_complete(data: dict) -> datetime | None:
    """The last hour with every value the SMET needs."""
    h = data["hourly"]
    keys = ("temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m",
            "wind_direction_10m", "shortwave_radiation", "cloud_cover")
    for i in range(len(h["time"]) - 1, -1, -1):
        if all(h[k][i] is not None for k in keys):
            return datetime.fromisoformat(h["time"][i])
    return None


# ---------------------------------------------------------------- season run

def season_dir(p: dict, setup: str) -> str:
    return os.path.join(GR, "season", p["id"], setup)


def trim_pro(path: str, keep_from: datetime) -> None:
    """Keep a .pro file's header and its profiles from `keep_from` on."""
    tmp = path + ".tmp"
    with open(path, encoding="utf-8", errors="replace") as src, open(tmp, "w", encoding="utf-8", newline="\n") as dst:
        in_data = keep = False
        for ln in src:
            if not in_data:
                dst.write(ln)
                in_data = ln.startswith("[DATA]")
                continue
            if ln.startswith("0500,"):
                keep = datetime.strptime(ln[5:].strip(), "%d.%m.%Y %H:%M:%S") >= keep_from
            if keep:
                dst.write(ln)
    os.replace(tmp, path)


def set_output(ini: str, state_dir: str) -> None:
    """Write each slope's state at the run's end into state_dir; no time series."""
    import configparser
    cfg = configparser.ConfigParser(delimiters=("=",), interpolation=None)
    cfg.optionxform = str
    cfg.read(ini, encoding="utf-8")
    cfg["Output"]["SNOW_WRITE"] = "TRUE"
    cfg["Output"]["SNOWPATH"] = state_dir
    cfg["Output"]["TS_WRITE"] = "FALSE"
    with open(ini, "w", encoding="utf-8") as f:
        cfg.write(f)


def run_season(p: dict, setup: tuple, start: date, last_day: date, weather: dict) -> str:
    name, model, lw, rain, tirol = setup
    base = season_dir(p, name)
    shutil.rmtree(base, ignore_errors=True)  # clean every night: the run is from 1 October
    dirs = {d: os.path.join(base, d) for d in ("smet", "sno", "ini", "output", "state")}
    for d in dirs.values():
        os.makedirs(d)
    angle = 38.0 if tirol else 30.0
    ini, missing = None, 0
    for sid, z, _aspect, azi in stations(p):
        missing += write_smet(os.path.join(dirs["smet"], f"{sid}.smet"), sid, z, azi, angle, weather[(model, z)],
                              with_ilwr=(lw == "cloud"), with_tau_cld=tirol, lat=p["lat"], lon=p["lon"])
        st = Station(sid, p["lat"], p["lon"], float(z), azi, angle, False)
        ini = write_ini(st, dirs["smet"], dirs["sno"], dirs["output"], dirs["ini"], wind_drift=False)
        write_sno(st, dirs["sno"], start)
        patch_ini(ini, rain)
        set_output(ini, dirs["state"])
    run_ini = ini
    if tirol:
        run_ini = os.path.join(dirs["ini"], "tirol.ini")
        tirol_ini(run_ini, dirs["smet"], dirs["sno"], dirs["output"], ini)
    begin = (start + timedelta(days=1)).isoformat() + "T00:00"
    end = f"{last_day.isoformat()}T23:00"
    t0 = time.monotonic()

    def run(extra: list, log: str) -> bool:
        rc = run_watched([SNOWPACK, "-b", begin, "-e", end, "-c", run_ini] + extra, log, dirs["ini"])
        with open(log, encoding="utf-8", errors="replace") as lf:
            return rc == 0 and not any(ln.startswith("[E]") for ln in lf)

    if run([], os.path.join(dirs["output"], "snowpack.log")):
        status = "ok"
    else:  # one slope's error stops the others (test 6): rerun slope by slope
        crashed = [sid for sid, *_x in stations(p)
                   if not run(["-s", sid], os.path.join(dirs["output"], f"snowpack-{sid}.log"))]
        status = f"stopped early on {', '.join(crashed)}" if crashed else "ok (per slope)"
    keep_from = datetime.combine(last_day, datetime.min.time()) - timedelta(days=KEEP_DAYS - 1)
    for pro in glob.glob(os.path.join(dirs["output"], "*.pro")):
        trim_pro(pro, keep_from)
    for haz in glob.glob(os.path.join(dirs["output"], "*.haz")):
        os.remove(haz)
    states = len(glob.glob(os.path.join(dirs["state"], "*.sno")))
    info = {"status": status, "start": start.isoformat(), "end": end, "missing": missing, "states": states,
            "minutes": round((time.monotonic() - t0) / 60, 1),
            "finished": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with open(os.path.join(base, "done.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1)
    return f"{p['id']} {name}: {status}, {states} states, {missing} missing values, {info['minutes']} min"


def season(a) -> int:
    today = datetime.now(timezone.utc).date()
    start, last_day = season_span(today)
    if a.to:
        last_day = date.fromisoformat(a.to)
    pts = [p for p in points() if a.range is None or p["id"] == a.range]
    setups = [v for v in asg.VARIANTS if a.setup is None or v[0] == a.setup]
    if not pts or not setups:
        raise SystemExit("no such range or setup")
    weather = {}
    for p in pts:  # weather first, one request at a time (the free API's limits)
        for model in sorted({v[1] for v in setups}):
            for z in p["elevations"]:
                d = fetch(p, model, z, start, last_day)
                lc = last_complete(d)
                if lc is None or lc < datetime.combine(last_day, datetime.min.time()) + timedelta(hours=23):
                    raise SystemExit(f"{p['id']} {model} {z} m: weather complete only to {lc}")
                weather[(p["id"], model, z)] = d
    print(f"weather ready: {len(pts)} ranges, {start} to {last_day}", flush=True)
    if sys.platform == "win32":  # no idle standby during the runs (test 8c)
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    jobs = [(p, v) for p in pts for v in setups]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(run_season, p, v, start, last_day,
                          {(m, z): w for (r, m, z), w in weather.items() if r == p["id"]}): (p, v) for p, v in jobs}
        for k, fu in enumerate(as_completed(futs), start=1):
            try:
                line = fu.result()
            except Exception as e:  # report and go on
                p, v = futs[fu]
                tb = "".join(traceback.format_exception(e)).rstrip().replace("\n", "\n    ")
                line = f"{p['id']} {v[0]}: RUNNER ERROR {type(e).__name__}: {e}\n    {tb}"
            print(f"[{k}/{len(jobs)}] {line}", flush=True)
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("season", help="the nightly season run, from 1 October, state written at its end")
    s.add_argument("--range", help="one range id (a check run)")
    s.add_argument("--setup", help="one setup name (a check run)")
    s.add_argument("--to", help="last day of the run (default: the day before yesterday, UTC)")
    s.add_argument("--workers", type=int, default=4)
    sub.add_parser("points", help="list the points")
    a = ap.parse_args()
    if a.cmd == "points":
        for p in points():
            print(f"{p['id']:10s} {p['prefix']} summit {p['summit_m']} m: points {p['elevations']}, split {p['split_m']}")
        return 0
    return season(a)


if __name__ == "__main__":
    raise SystemExit(main())
