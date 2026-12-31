# Rucksack — the Greek forecast job (docs/forecast-job.md): SNOWPACK at the model ranges (all 43 since 2026-12-30).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Step 1 of docs/forecast-job.md, section 2: the season run (section 4, the nightly run).

  Points (author, 2026-12-30): the ranges marked "model" in app/public/ranges.geojson, at their
    summit coordinates. Upper point 2,200 m, or 150 m below a lower summit, rounded down to 50 m;
    lower point 1,600 m; a middle point at 1,800 m, the treeline, where the upper point is at least
    150 m above it (2026-12-30). One band per point (low, mid, high), each from halfway to the point
    below (band_edges). Aspects N, E, S, W; 30 degrees (38 for Tirol). Setups as frozen: ECMWF,
    ICON-EU and Tirol (asg_mechanisms.VARIANTS).
  Season run: one continuous run from 1 October to the end of the day before yesterday (UTC), so
    Open-Meteo's newest past hours, which later model runs can still replace, are left to the
    forecast run. Weather from the Historical Forecast API, as in the tests. The run starts clean
    every time (exact: SNOWPACK is repeatable, test 8b) and writes each slope's state (.sno) at its
    end, for the forecast runs to start from. Profiles are cut to the last KEEP_DAYS days, which is
    all the signals read; the time series are not written.

Steps 2-6: the forecast run (once a day for now, author 2026-12-30; section 4 allows every 3 hours).

  Weather: the season run's hours, then the Forecast API's hours after them (the settled hours since
    the season run, then the forecast), to the last reading day. The first hour from a model run not
    yet in the record is logged as the start of the forecast.
  Run: from each slope's saved state (no -b: SNOWPACK starts at the state's ProfileDate) to 15:00 UTC
    of the last reading day (AHEAD_DAYS after today), the end of the wet-snow reading. A model whose
    forecast ends sooner (ICON-EU, about 5 days) runs to its last whole day; later days rest on the
    other setups (setups_run in each band). Thrown away by the next run.
  Signals: as the tests (asg_mechanisms.profile_signals, eu_round.m1d, M3c as eu_round), read at
    09:00 UTC each day, on the season run's profiles followed by the forecast run's.
  Level: the v0 estimate (gr_level.py's table, gr_level_v0.json), always low confidence.
  Writer: one forecasts row per range and day, valid 06:00 to 06:00 Greek time, only with --write
    and the service key in the environment (RUCKSACK_SUPABASE_URL, RUCKSACK_SUPABASE_SERVICE_KEY).
  Problems (section 2, step 4, fixed before the first run): M5 or M5r new snow; M4 wind slab; A22,
    M6 or M1d persistent weak layers; M3c wet snow. A problem's aspects are the slopes it fired on in
    any setup; its confidence is low when only one setup fires. Each band also carries the headline
    ("danger can't be ruled out": M2, M5, M5r, M6, A22 or M3c on any slope in any setup).
  Log: runs/gr/log/<issued, UTC hour>/<range>.json, every signal and the problems (D-14).

Usage:  .venv/Scripts/python trial/gr_forecast.py season [--range vardousia] [--setup ecmwf_ifs_iswr_p1.2]
            [--to 2026-12-28] [--workers 4]
        .venv/Scripts/python trial/gr_forecast.py forecast [--range vardousia] [--setup ...] [--workers 4]
        .venv/Scripts/python trial/gr_forecast.py check [--write] [--today 2027-01-05]
"""

import argparse
import glob
import json
import math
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

from snowpacktools.snowpro import snowpro

import asg_mechanisms as asg
from drift_run import run_watched
from eu_round import TRACE, WARM_K, m1d, tmax_by_day
from vardousia_tirol import tirol_ini
from vardousia_trial import API, HOURLY, ROOT, patch_ini, write_smet

GR = os.path.join(ROOT, "runs", "gr")
RANGES = os.path.join(ROOT, "app", "public", "ranges.geojson")
SNOWPACK = r"C:\Program Files\Snowpack\bin\snowpack.exe"
LOW_M, HIGH_M, BELOW_SUMMIT_M = 1600, 2200, 150
# A middle point at the treeline (author, 2026-12-30: "another elevation at 1800m ... finer predictions"),
# where the upper point is at least MID_GAP_M above it (Vermio's 1,850 m upper point is not)
MID_M, MID_GAP_M = 1800, 150
# Low ranges (2026-12-30): where the upper point is under LOW_M + LOW_GAP_M, the low point is LOW_SPAN_M
# under it, not at LOW_M (range_points)
LOW_GAP_M, LOW_SPAN_M = 250, 600
ASPECTS = {a: asg.AZIMUTHS[a] for a in ("N", "E", "S", "W")}
KEEP_DAYS = 10  # profile days kept after a season run (M1d looks back 8 days from a reading)
AHEAD_API = "https://api.open-meteo.com/v1/forecast"
AHEAD_DAYS = 3  # readings today and the 3 days after (author, 2026-12-30: one evaluation a day, more days)
RULES = "gr-v1.2"  # signals -> problems, section 2 step 4; named in every forecast row
# gr-v1.2 (author, 2026-12-31: "in EAWS 1 is still danger ... I would expect danger free days or aspects
# and also danger 1"): a band where no problem fired in any setup took the table's "none" level, always 2.
# Now, on such a band (every slope of the band, every setup):
#   no rating ("no_snow"): no slope has QUIET_THIN_CM of snow or more (EU 2021-24: on region-days with
#     under 30 cm on every slope the bulletins said 1 on 117 of 136, 2 on 19, never 3; 2025-26: 1 on 4 of 4)
#   level 1 ("low"): under QUIET_HN72_CM of new snow in 72 h, no buried persistent weak layer (A22, M6),
#     under QUIET_HS_CM of snow (EU 2021-24: 16 % of the silent region-days; the bulletin said 1 on 72 %,
#     3 or more on 2.2 %; 2025-26 second look: 61 %, 3.6 %). The check was per region-day (all heights);
#     here it is per band. The app adds a field-test note to every 1 and every "no rating".
QUIET_HN72_CM, QUIET_HS_CM, QUIET_THIN_CM = 10.0, 100.0, 30.0
QUIET_WEAK = ("A22", "M6")
# gr-v1.1 (author, 2026-12-31: "go on with the recommendation"): M4 reads the free-air wind at the slope's
# height (FREE_MODEL; the 10 m wind read about a fifth of it). On it, no threshold separates wind-slab
# days from other days (EU 2024-25: 7.7 m/s fires on 47 % of wind-slab days and 31 % of the others, every
# variant about 1.5x; docs/model-testing.md, "Wind-slab threshold for the free-air wind"), but on
# wind-slab days it fires on the bulletin's aspects 6-12x as often as on the others. So M4 only names
# the wind-loaded slopes (a band's "loaded"): it is not a problem, not in the cell, not in the level.
# The weak layers' "loaded by wind" (weather_loaded) keeps the 10 m wind, as in gr-v1, so the level
# does not move with the free wind through them either.
INFO_ONLY = {"wind_slab"}
# gr-v1 (author, 2026-12-30: "when does a weak layer stop being a danger?"): a persistent weak layer
# (A22's persistent grain with punstable >= 0.77) counts only when it can be triggered and was loaded:
# PWL, see pwl_state. One that is there but not so is "dormant" (PWLd): shown, not raising the level.
# gr-v0 counted A22 and M6 anywhere, at any depth, loaded or not.
PROBLEMS = {"new_snow": ("M5", "M5r"), "wind_slab": ("M4",), "persistent_weak_layers": ("PWL", "M1d"),
            "wet_snow": ("M3c",)}
HEADLINE = ("M2", "M5", "M5r", "PWL", "M3c")
AGREE = {"persistent_weak_layers"}  # problems that count only when at least two setups fire them (gr-v1)
PWL_TOP_CM, PWL_BOTTOM_CM, PWL_DEEP_CM = 20.0, 94.0, 150.0  # its top this deep: the slab on it, the skier's
# reach (the app's pit rule, profile.js: 18-94 cm, with at least 20 cm of slab), deeper after a heavy load
LOAD_DAYS, LOAD_CM, DEEP_LOAD_CM = 7, 20.0, 50.0  # loaded: this much new snow on the slope in LOAD_DAYS
# days (DEEP_LOAD_CM for a layer below PWL_BOTTOM_CM), or wind loading (M4) or rain (>= 3 h) in them
LEVEL_TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gr_level_v0.json")  # gr_level.py


def cell_key(setups_per_problem: dict) -> str:
    """{problem: setups firing} -> the level table's cell: 'agreed problems[+1]', e.g.
    'new_snow,wind_slab+1' or 'none'. Agreed: fired by at least two setups; +1: another problem fired
    in one setup only."""
    agreed = sorted(k for k, n in setups_per_problem.items() if n >= 2)
    weak = any(n == 1 for n in setups_per_problem.values())
    return (",".join(agreed) or "none") + ("+1" if weak else "")


def count_key(key: str) -> str:
    base = key.removesuffix("+1")
    return f"{0 if base == 'none' else len(base.split(','))} agreed" + ("+1" if key.endswith("+1") else "")


def estimate(table: dict, key: str) -> int:
    """The level of the cell; a sparse cell falls back to its number of agreed problems, then to all."""
    for part, k in (("cells", key), ("by_count", count_key(key))):
        if k in table[part]:
            return table[part][k]["level"]
    return table["all"]["level"]


def upper_m(summit_m: float) -> int:
    return int(min(HIGH_M, (summit_m - BELOW_SUMMIT_M) // 50 * 50))


BAND_KEYS = ("low", "mid", "high")


def band_names(zs: list) -> list[str]:
    """The bands of a range's points, low to high: low and high, with mid between when there are three."""
    return ["low", "mid", "high"] if len(zs) == 3 else ["low", "high"]


def band_edges(zs: list) -> list[int | None]:
    """Where each band starts (None for the lowest): halfway between its point and the one below,
    rounded down to 50 m. A report or a map pixel belongs to the band its height falls in."""
    return [None] + [int((a + b) / 2 // 50 * 50) for a, b in zip(zs, zs[1:])]


def band_of(bands: dict, z: float) -> str:
    """The band a height falls in, from a forecasts row's bands (from_m; older rows: split_m)."""
    names = [b for b in ("low", "mid", "high") if b in bands]
    best = names[0]
    for b in names[1:]:
        start = bands[b].get("from_m", bands.get("split_m") if b == "high" else None)
        if start is not None and z >= start:
            best = b
    return best


def range_points(summit_m: float) -> list[int]:
    """A range's model heights, low to high, from the summit down (2026-12-30, all 43 ranges):
    the upper point BELOW_SUMMIT_M under the summit (at most HIGH_M); the low point at LOW_M where the
    upper one is at least LOW_GAP_M above it, else LOW_SPAN_M under the upper one (low ranges such as
    Pelion or Kerkini); a middle point at MID_M, or else halfway, where it is MID_GAP_M clear of both.
    The 14 first ranges keep their points (1600 m, 1800 m where it fits, the upper one)."""
    up = upper_m(summit_m)
    low = LOW_M if up - LOW_M >= LOW_GAP_M else int((up - LOW_SPAN_M) // 50 * 50)
    mid = MID_M if low + MID_GAP_M <= MID_M <= up - MID_GAP_M else int((low + up) / 2 // 50 * 50)
    return [low] + ([mid] if low + MID_GAP_M <= mid <= up - MID_GAP_M else []) + [up]


def points() -> list[dict]:
    with open(RANGES, encoding="utf-8") as f:
        feats = json.load(f)["features"]
    out = []
    for ft in feats:
        p = ft["properties"]
        if not p.get("model"):
            continue
        lon, lat = p["summit"]
        zs = range_points(p["summit_m"])
        # the station prefix: the id's first 3 letters, or the range's own "prefix" where two would clash
        out.append({"id": p["id"], "prefix": p.get("prefix") or p["id"][:3].upper(), "lat": lat, "lon": lon,
                    "summit_m": p["summit_m"], "split_m": band_edges(zs)[1], "elevations": zs})
    seen = {}
    for p in out:
        if p["prefix"] in seen:
            raise SystemExit(f"{p['id']} and {seen[p['prefix']]} share the station prefix {p['prefix']}: "
                             "give one a \"prefix\" in ranges.geojson")
        seen[p["prefix"]] = p["id"]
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

def fetch(p: dict, model: str, z: int, start: date, end: date, api: str = API,
          hourly: str = HOURLY, unit: str = "ms") -> dict:
    """Hourly weather at the range's summit coordinates for the band height, cached per request.
    A cached file for the same point and an earlier end is replaced (no stale copies kept).
    hourly and unit: other variables (the free wind, fetch_levels), with z 0 in the cache name."""
    cache = os.path.join(GR, "cache")
    os.makedirs(cache, exist_ok=True)
    kind = "past" if api == API else "ahead"
    stem = f"{p['id']}_{model}_{z}_{kind}_"
    # the Forecast API changes with every model run: its copies are kept for the hour only
    tag = "" if api == API else datetime.now(timezone.utc).strftime("_%Y%m%dT%H")
    path = os.path.join(cache, f"{stem}{start}_{end}{tag}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    params = {"latitude": p["lat"], "longitude": p["lon"], "elevation": z, "start_date": start.isoformat(),
              "end_date": end.isoformat(), "hourly": hourly, "models": model, "timezone": "UTC",
              "wind_speed_unit": unit}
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


def set_output(ini: str, state_dir: str | None) -> None:
    """Write each slope's state at the run's end into state_dir (None: no state); no time series."""
    import configparser
    cfg = configparser.ConfigParser(delimiters=("=",), interpolation=None)
    cfg.optionxform = str
    cfg.read(ini, encoding="utf-8")
    cfg["Output"]["SNOW_WRITE"] = "TRUE" if state_dir else "FALSE"
    if state_dir:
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
    if name == PROFILE_SETUP:  # the season chart's columns, before the profiles are trimmed
        cols = {sid: season_columns(os.path.join(dirs["output"], f"{sid}.pro"), last_day) for sid, *_x in stations(p)}
        with open(os.path.join(base, "season.json"), "w", encoding="utf-8") as f:
            json.dump(cols, f, separators=(",", ":"))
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


# ---------------------------------------------------------------- forecast run

def merge(past: dict, ahead: dict) -> tuple[dict, str | None]:
    """The past record, then the Forecast API's hours after its last hour. Also the first such hour."""
    hp, ha = past["hourly"], ahead["hourly"]
    last = hp["time"][-1]
    out = {k: list(v) for k, v in hp.items()}
    first = None
    for i, t in enumerate(ha["time"]):
        if t > last:
            first = first or t
            for k in out:
                out[k].append(ha[k][i])
    return {"hourly": out}, first


def run_forecast(p: dict, setup: tuple, weather: dict, run_end: datetime) -> str:
    name, model, lw, rain, tirol = setup
    src = season_dir(p, name)
    base = os.path.join(GR, "forecast", p["id"], name)
    shutil.rmtree(base, ignore_errors=True)
    dirs = {d: os.path.join(base, d) for d in ("smet", "sno", "ini", "output")}
    for d in dirs.values():
        os.makedirs(d)
    for f in glob.glob(os.path.join(src, "state", "*")):
        shutil.copy2(f, dirs["sno"])
    angle = 38.0 if tirol else 30.0
    ini = None
    for sid, z, _aspect, azi in stations(p):
        write_smet(os.path.join(dirs["smet"], f"{sid}.smet"), sid, z, azi, angle, weather[(model, z)],
                   with_ilwr=(lw == "cloud"), with_tau_cld=tirol, lat=p["lat"], lon=p["lon"])
        st = Station(sid, p["lat"], p["lon"], float(z), azi, angle, False)
        ini = write_ini(st, dirs["smet"], dirs["sno"], dirs["output"], dirs["ini"], wind_drift=False)
        patch_ini(ini, rain)
        set_output(ini, None)  # a forecast run's end state is never used
    run_ini = ini
    if tirol:
        run_ini = os.path.join(dirs["ini"], "tirol.ini")
        tirol_ini(run_ini, dirs["smet"], dirs["sno"], dirs["output"], ini)
    end = run_end.strftime("%Y-%m-%dT%H:%M")

    def run(extra: list, log: str) -> bool:
        rc = run_watched([SNOWPACK, "-e", end, "-c", run_ini] + extra, log, dirs["ini"])
        with open(log, encoding="utf-8", errors="replace") as lf:
            return rc == 0 and not any(ln.startswith("[E]") for ln in lf)

    if run([], os.path.join(dirs["output"], "snowpack.log")):
        return "ok"
    crashed = [sid for sid, *_x in stations(p)
               if not run(["-s", sid], os.path.join(dirs["output"], f"snowpack-{sid}.log"))]
    return f"stopped early on {', '.join(crashed)}" if crashed else "ok (per slope)"


# ---------------------------------------------------------------- expected snowpack (mock-ups 3.1, 3.2)

PROFILE_SETUP = "ecmwf_ifs_iswr_p1.2"  # the profiles shown: one setup, the first chosen (on Vardousia)
SWISS = {0: "PPgp", 1: "PP", 2: "DF", 3: "RG", 4: "FC", 5: "DH", 6: "SH", 7: "MF", 8: "IF", 9: "FCxr"}
HAND = ["F", "4F", "1F", "P", "K", "I"]


def iacs(code) -> tuple[str | None, str | None]:
    """SNOWPACK's Swiss grain code F1F2F3 -> IACS (Fierz et al. 2009) primary and secondary form."""
    c = int(code)
    if c == 772:
        return "MFcr", None
    f1, f2 = SWISS.get(c // 100), SWISS.get((c // 10) % 10)
    return f1, (f2 if f2 != f1 else None)


def hand(x) -> str | None:
    """SNOWPACK's hand-hardness index (1 F … 6 I) to the nearest half step, e.g. 2.5 -> '4F-1F'."""
    try:
        v = abs(float(x))  # .pro files write it negative (drawn to the left)
    except (TypeError, ValueError):
        return None
    if v != v or v == 0:
        return None
    v = min(6.0, max(1.0, round(v * 2) / 2))
    i = int(v)
    return HAND[i - 1] if v == i else f"{HAND[i - 1]}-{HAND[i]}"


def wetness(lwc: float) -> str:
    """Liquid water (% by volume) -> CAAML wetness class (Fierz et al. 2009, Table 3.4)."""
    return "D" if lwc < TRACE else "M" if lwc < 3 else "W" if lwc < 8 else "V" if lwc < 15 else "S"


def caaml_profile(p, when: datetime, pwl: list | None = None) -> dict | None:
    """One modelled profile as the app's CAAML shape: layers from the surface down (neighbouring
    elements with the same grain forms, hardness and wetness merged), temperatures at layer middles,
    and the persistent weak layers marked: "weak" when gr-v1 counts them (pwl, per element bottom up:
    pwl_state's flags), "dormant" when there but not counted. Without pwl, A22's (gr-v0)."""
    import numpy as np
    h = np.asarray(p.get("height", []), dtype=float) if p else np.array([])
    if h.size == 0:
        return {"hs": 0, "layers": [], "temps": []}
    n = h.size
    col = lambda k: np.asarray(p.get(k, [np.nan] * n), dtype=float)
    rho, temp, lwc, gs, hard = (col(k) for k in ("density", "temperature", "lwc", "grain size (mm)", "hand hardness"))
    codes = p["grain type (Swiss Code F1F2F3)"]
    _h, g, pu = asg.score(p)
    if pwl is not None and len(pwl) == n:
        weak = [f == "active" for f in pwl]
        dormant = [f == "dormant" for f in pwl]
    else:
        weak = [bool(asg.is_persistent(g[k]) and np.isfinite(pu[k]) and pu[k] >= asg.PU) for k in range(n)]
        dormant = [False] * n
    hs = float(h[-1])
    elems = []
    for i in range(n - 1, -1, -1):  # surface first
        bottom = h[i - 1] if i > 0 else 0.0
        f1, f2 = iacs(codes[i])
        elems.append({"top": hs - h[i], "th": h[i] - bottom, "f1": f1, "f2": f2, "hard": hand(hard[i]),
                      "wet": wetness(float(lwc[i]) if np.isfinite(lwc[i]) else 0.0), "weak": weak[i], "dormant": dormant[i],
                      "gs": float(gs[i]) if np.isfinite(gs[i]) else None,
                      "rho": float(rho[i]) if np.isfinite(rho[i]) else None,
                      "t": float(temp[i]) if np.isfinite(temp[i]) else None})
    merged = []
    for e in elems:
        m = merged[-1] if merged else None
        same = m and all(m[k] == e[k] for k in ("f1", "f2", "hard", "wet", "weak", "dormant")) and (
            m["gs"] is None or e["gs"] is None or abs(m["gs"] - e["gs"]) < 0.5)
        if not same:
            merged.append({**e, "parts": [e]})
            continue
        m["parts"].append(e)
        m["th"] += e["th"]
    layers, temps = [], []
    for m in merged:
        parts, th = m["parts"], m["th"]
        wavg = lambda k: (sum(x[k] * x["th"] for x in parts if x[k] is not None) / sum(x["th"] for x in parts if x[k] is not None)
                          if any(x[k] is not None for x in parts) else None)
        gsz, dens, t = wavg("gs"), wavg("rho"), wavg("t")
        layer = {"depthTop": round(m["top"], 1), "thickness": round(th, 1), "hardness": m["hard"],
                 "grainFormPrimary": m["f1"], "wetness": m["wet"]}
        if m["f2"]:
            layer["grainFormSecondary"] = m["f2"]
        if gsz is not None:
            layer["grainSize"] = {"avg": round(gsz, 1)}
        if dens is not None:
            layer["density"] = int(round(dens))
        if m["weak"]:
            layer["weak"] = True
        elif m["dormant"]:
            layer["dormant"] = True
        layers.append(layer)
        if t is not None:
            temps.append({"depth": round(m["top"] + th / 2, 1), "snowTemp": round(t, 1)})
    return {"hs": round(hs, 1), "layers": layers, "temps": temps}


# ---------------------------------------------------------------- the season chart (mock-up 3.3, 2026-12-30)

def season_columns(pro: str, last: date) -> dict:
    """{day: [hs, [[top cm, IACS primary grain, weak 0/1], ...]]}: each day's 09:00 UTC profile up to
    `last`, as columns from the ground up, neighbouring elements of the same grain and weakness merged."""
    import numpy as np
    try:
        profs = snowpro.read_pro(pro, res="3h")[0]
    except (IndexError, FileNotFoundError):
        return {}
    out = {}
    for when in sorted(profs):
        if when.hour != 9 or when.date() > last:
            continue
        p = profs[when]
        h = np.asarray(p.get("height", []), dtype=float) if p else np.array([])
        if h.size == 0:
            out[when.date().isoformat()] = [0, []]
            continue
        _h, g, pu = asg.score(p)
        codes = p["grain type (Swiss Code F1F2F3)"]
        col = []
        for i in range(h.size):  # ground up
            f1 = iacs(codes[i])[0] or "?"
            weak = int(bool(asg.is_persistent(g[i]) and np.isfinite(pu[i]) and pu[i] >= asg.PU))
            if col and col[-1][1] == f1 and col[-1][2] == weak:
                col[-1][0] = round(float(h[i]), 1)
            else:
                col.append([round(float(h[i]), 1), f1, weak])
        out[when.date().isoformat()] = [round(float(h[-1]), 1), col]
    return out


def daily_precip(data: dict, last: date) -> dict:
    """{day: [snow mm, rain mm]} from the hourly weather: snow at 1 °C or colder (SNOWPACK's threshold
    is near it), water equivalent; Greek day not needed, UTC days as the profiles."""
    hr = data["hourly"]
    out = {}
    for t, pr, ta in zip(hr["time"], hr["precipitation"], hr["temperature_2m"]):
        d = t[:10]
        if pr is None or ta is None or date.fromisoformat(d) > last:
            continue
        s = out.setdefault(d, [0.0, 0.0])
        s[0 if ta <= 1.0 else 1] += pr
    return {d: [round(a, 1), round(b, 1)] for d, (a, b) in out.items()}


def season_row(p: dict, weather: dict, model: str, issued: str, today: date) -> dict | None:
    """The model_seasons row (migration 0017): the profile setup's season columns of every slope, from
    the season run (kept in season.json before its profiles are trimmed) and the forecast run up to
    today, with each height's daily snow and rain."""
    path = os.path.join(season_dir(p, PROFILE_SETUP), "season.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        season = json.load(f)
    name = dict(zip(p["elevations"], band_names(p["elevations"])))
    slopes = []
    for sid, z, aspect, _azi in stations(p):
        cols = dict(season.get(sid, {}))
        cols.update(season_columns(os.path.join(GR, "forecast", p["id"], PROFILE_SETUP, "output", f"{sid}.pro"), today))
        if cols:
            slopes.append({"band": name[z], "height_m": z, "aspect": aspect, "days": dict(sorted(cols.items()))})
    if not slopes:
        return None
    return {"range_id": p["id"], "issued_at": issued, "setup": PROFILE_SETUP, "slopes": slopes,
            "precip": {str(z): daily_precip(weather[(p["id"], model, z)], today) for z in p["elevations"]}}


# ---------------------------------------------------------------- mountain weather

WEATHER_PAST_DAYS = 14  # hours kept before the run (author, 2026-12-30: "the past 10 days at least")
SNOW_AT_C = 1.0  # snow at 1 °C or colder, as daily_precip


def new_snow_density(ta: float) -> float:
    """Fresh-snow density (kg/m³) from the air temperature, Hedstrom & Pomeroy (1998):
    67.92 + 51.25 e^(T / 2.59), for T at or below 0 °C; its 0 °C value up to SNOW_AT_C."""
    return 67.92 + 51.25 * math.exp(min(ta, 0.0) / 2.59)


# The free wind (author, 2026-12-30: "why is it always so understated? ... a forecast of 8 Bft at
# 2000-3000 m"): the models' 10 m wind blows over their smoothed ground and its friction, so at a 2,200 m
# point it read 14 km/h on days the air at that height had 50 (Vardousia, 21 Dec; 90 at 3,000 m). The
# wind at the point's height in the free air, between two pressure levels, is what ridges and open
# slopes get. The 9 km IFS has no pressure levels on Open-Meteo; its 0.25° run has them.
FREE_MODEL = "ecmwf_ifs025"
FREE_LEVELS = (850, 700)  # about 1,500 and 3,000 m: every model height lies between them
FREE_HOURLY = ",".join(f"{v}_{lv}hPa" for lv in FREE_LEVELS for v in ("wind_speed", "wind_direction", "geopotential_height"))


def free_wind_at(free: dict, z: int) -> dict:
    """{hour: (km/h, direction °)}: the free wind at height z, the speed interpolated in height between
    the two levels (held at the nearer level outside them), the direction as the mean of their vectors."""
    h, out = free["hourly"], {}
    for i, t in enumerate(h["time"]):
        lv = [(h[f"geopotential_height_{x}hPa"][i], h[f"wind_speed_{x}hPa"][i], h[f"wind_direction_{x}hPa"][i])
              for x in FREE_LEVELS]
        if any(v is None for row in lv for v in row):
            continue
        (z1, s1, d1), (z2, s2, d2) = lv
        f = min(1.0, max(0.0, (z - z1) / (z2 - z1))) if z2 != z1 else 0.0
        u = (1 - f) * s1 * math.sin(math.radians(d1)) + f * s2 * math.sin(math.radians(d2))
        v = (1 - f) * s1 * math.cos(math.radians(d1)) + f * s2 * math.cos(math.radians(d2))
        out[t] = ((1 - f) * s1 + f * s2, math.degrees(math.atan2(u, v)) % 360)
    return out


def snow_cm(ta, pr):
    """New snow in cm from an hour's air temperature and precipitation; 0 for rain, None if unknown."""
    if ta is None or pr is None:
        return None
    return round(100 * pr / new_snow_density(ta), 1) if ta <= SNOW_AT_C else 0


def season_days(h: dict, fw: dict) -> dict:
    """The season, day by day (UTC days) from the first hour to the end of the forecast: s new snow cm,
    r rain mm, lo and hi air °C, w and wx the free wind's mean and strongest km/h, d its direction
    (speed-weighted), c cloud % (mean). Kept light (about 15 KB a range) for the season events."""
    acc: dict = {}
    for i, t in enumerate(h["time"]):
        ta, pr, c = h["temperature_2m"][i], h["precipitation"][i], h["cloud_cover"][i]
        x = acc.setdefault(t[:10], {"s": 0.0, "r": 0.0, "t": [], "c": [], "w": [], "u": 0.0, "v": 0.0})
        if ta is not None:
            x["t"].append(ta)
        if pr is not None and ta is not None:
            x["s" if ta <= SNOW_AT_C else "r"] += snow_cm(ta, pr) if ta <= SNOW_AT_C else pr
        if c is not None:
            x["c"].append(c)
        if t in fw:
            s, d = fw[t]
            x["w"].append(s)
            x["u"] += s * math.sin(math.radians(d))
            x["v"] += s * math.cos(math.radians(d))
    days = sorted(acc)
    col = lambda f: [f(acc[d]) for d in days]
    mean = lambda v: round(sum(v) / len(v)) if v else None
    return {"start": days[0] if days else None,
            "s": col(lambda x: round(x["s"], 1)), "r": col(lambda x: round(x["r"], 1)),
            "lo": col(lambda x: round(min(x["t"]), 1) if x["t"] else None),
            "hi": col(lambda x: round(max(x["t"]), 1) if x["t"] else None),
            "w": col(lambda x: mean(x["w"])), "wx": col(lambda x: round(max(x["w"])) if x["w"] else None),
            "d": col(lambda x: round(math.degrees(math.atan2(x["u"], x["v"])) % 360) if x["w"] else None),
            "c": col(lambda x: mean(x["c"]))}


def weather_row(p: dict, weather: dict, model: str, issued: str, now: datetime, free: dict | None) -> dict:
    """The model_weather row (migration 0018): each model height's hourly weather from WEATHER_PAST_DAYS
    before the run to the end of the forecast, the setup's weather model. Per height, hour by hour:
    t air °C, p precipitation mm, s new snow cm (snow water over the fresh-snow density; 0 for rain),
    w the free wind km/h at that height and d its direction ° (the 10 m wind where the free wind is
    missing; wind_src names which), c cloud %. None where the model has no value. With season
    (migration 0019): the season day by day, season_days."""
    first = now - timedelta(days=WEATHER_PAST_DAYS)
    heights, season, start = {}, {}, None
    r1 = lambda v: None if v is None else round(v, 1)
    r0 = lambda v: None if v is None else round(v)
    for z in p["elevations"]:
        h = weather[(p["id"], model, z)]["hourly"]
        fw = free_wind_at(free, z) if free else {}
        season[str(z)] = season_days(h, fw)
        idx = [i for i, t in enumerate(h["time"]) if datetime.fromisoformat(t) >= first]
        if not idx:
            continue
        start = start or h["time"][idx[0]]
        ten = lambda i: (None if h["wind_speed_10m"][i] is None else h["wind_speed_10m"][i] * 3.6, h["wind_direction_10m"][i])
        wind = [fw.get(h["time"][i]) or ten(i) for i in idx]
        heights[str(z)] = {
            "t": [r1(h["temperature_2m"][i]) for i in idx], "p": [r1(h["precipitation"][i]) for i in idx],
            "s": [snow_cm(h["temperature_2m"][i], h["precipitation"][i]) for i in idx],
            "w": [r0(s) for s, _d in wind], "d": [r0(d) for _s, d in wind],
            "c": [r0(h["cloud_cover"][i]) for i in idx],
        }
    return {"range_id": p["id"], "issued_at": issued, "model": model, "start": start + ":00Z" if start else None,
            "wind_src": f"free {FREE_MODEL} {FREE_LEVELS[0]}-{FREE_LEVELS[1]} hPa" if free else "10 m",
            "heights": heights, "season": season}


# ---------------------------------------------------------------- weak layers, gr-v1

def weather_loaded(wx: dict, when: datetime, azi: float) -> bool:
    """Wind loading on this slope (M4's rule) or rain (>= 3 h) in the LOAD_DAYS days before `when`
    (72-hour windows ending every 24 h)."""
    for k in range(LOAD_DAYS - 2):
        w = asg.weather_signals(wx, when - timedelta(days=k))
        lee = w["lee"]
        if (w["snow_mm"] >= asg.SNOW_MM and w["transport_hours"] >= asg.WIND_HOURS and lee is not None
                and abs((azi - lee + 180.0) % 360.0 - 180.0) <= asg.LEE_HALF):
            return True
        if w["rain_hours"] >= 3:
            return True
    return False


def pwl_state(p, when: datetime, loaded_by_weather: bool) -> dict:
    """{"active", "dormant", "load_cm", "flags"}: flags per element bottom up, "active" (a weak layer
    with its top PWL_TOP_CM to PWL_BOTTOM_CM deep, or to PWL_DEEP_CM after DEEP_LOAD_CM, loaded),
    "dormant" (a weak layer otherwise) or None."""
    import numpy as np
    out = {"active": False, "dormant": False, "load_cm": 0.0, "flags": []}
    if p is None or len(p.get("height", [])) == 0:
        return out
    h, g, pu = asg.score(p)
    hs = float(h[-1])
    from m1_crust import layers
    ls = layers(p, when)
    load = sum(l["bot"] - l["top"] for l in ls if not np.isnan(l["age"]) and l["age"] <= LOAD_DAYS)
    out["load_cm"] = round(load, 1)
    for k in range(len(h)):
        if not (asg.is_persistent(g[k]) and np.isfinite(pu[k]) and pu[k] >= asg.PU):
            out["flags"].append(None)
            continue
        depth = hs - float(h[k])  # its top, below the surface
        reach = PWL_BOTTOM_CM if load < DEEP_LOAD_CM else PWL_DEEP_CM
        active = PWL_TOP_CM <= depth <= reach and (load >= LOAD_CM or loaded_by_weather)
        out["flags"].append("active" if active else "dormant")
        out["active" if active else "dormant"] = True
        # the shallowest weak layer's top and grain, for the "why" page (only stored, not a rule)
        if out.get("depth") is None or depth < out["depth"]:
            out["depth"], out["grain"] = round(depth, 1), iacs(g[k])[0]
    return out


def with_free_wind(data: dict, fw: dict) -> dict:
    """The weather with the free wind (free_wind_at, km/h) in place of the 10 m wind, in m/s; the 10 m
    wind kept for hours the free wind lacks."""
    h = data["hourly"]
    ws, wd = list(h["wind_speed_10m"]), list(h["wind_direction_10m"])
    for i, t in enumerate(h["time"]):
        if t in fw:
            ws[i], wd[i] = fw[t][0] / 3.6, fw[t][1]
    return {"hourly": {**h, "wind_speed_10m": ws, "wind_direction_10m": wd}}


def slope_signals(p: dict, setup: str, sid: str, azi: float, data: dict, days: list[date],
                  profiles: dict | None = None, free: dict | None = None) -> dict:
    """Signals per reading day on the season profiles followed by the forecast run's. With `profiles`
    (a dict), each day's 09:00 profile is also put there in the app's shape. With `free` (the range's
    free-air wind), the signals read it in place of the 10 m wind (gr-v1.1), except weather_loaded."""
    profs = {}
    for pro in (os.path.join(season_dir(p, setup), "output", f"{sid}.pro"),
                os.path.join(GR, "forecast", p["id"], setup, "output", f"{sid}.pro")):
        if os.path.exists(pro):
            try:
                profs.update(snowpro.read_pro(pro, res="1h")[0])
            except IndexError:  # no profile in the file (a slope that stopped before the days kept)
                pass
    wx, tmax = asg.weather_index(data), tmax_by_day(data)
    z = next(z2 for sid2, z2, _a, _azi in stations(p) if sid2 == sid)
    wxf = asg.weather_index(with_free_wind(data, free_wind_at(free, z))) if free else wx
    out = {}
    for d in days:
        when = datetime(d.year, d.month, d.day, 9)
        ws = asg.weather_signals(wxf, when)
        s = asg.profile_signals(profs, when, ws, azi)
        if s is None:
            continue
        # the weather the wind and rain rules read, kept for the "why" page (stored, not a rule)
        s["wx"] = {"snow_mm": round(ws["snow_mm"], 1), "transport_hours": ws["transport_hours"],
                   "lee": None if ws["lee"] is None else round(ws["lee"]), "rain_hours": ws["rain_hours"]}
        st = pwl_state(profs.get(when), when, weather_loaded(wx, when, azi)) if s.get("snow") else None
        if st:
            s["PWL"], s["PWLd"], s["load7"] = st["active"], st["dormant"] and not st["active"], st["load_cm"]
            if st.get("depth") is not None:
                s["pwl_depth"], s["pwl_grain"] = st["depth"], st["grain"]
        if profiles is not None:
            profiles[d.isoformat()] = caaml_profile(profs.get(when), when, st["flags"] if st else None)
        if s.get("snow"):
            s["M1d"] = m1d(profs, when)
            prev = [tmax.get((d - timedelta(days=k)).isoformat()) for k in (1, 2, 3)]
            today = tmax.get(d.isoformat())
            s["M3c"] = bool(s["M3"] and today is not None and all(x is not None for x in prev)
                            and today >= sum(prev) / 3 + WARM_K)
            if today is not None and all(x is not None for x in prev):
                s["tmax"], s["tmax_prev"] = round(today, 1), round(sum(prev) / 3, 1)
        out[d.isoformat()] = s
    return out


def band_problems(sig: dict, p: dict, z: int, day: str, table: dict) -> dict:
    """{setup: {sid: {day: signals}}} -> one band's problems on one day."""
    fired: dict = {k: {} for k in PROBLEMS}
    dormant: dict = {}  # aspect -> setups with a weak layer there (counted or not)
    headline = False
    ran = set()
    for setup, slopes in sig.items():
        for sid, z2, aspect, _azi in stations(p):
            s = slopes.get(sid, {}).get(day)
            if z2 == z and s:
                ran.add(setup)
            if z2 != z or not s or not s.get("snow"):
                continue
            headline |= any(s.get(k) for k in HEADLINE)
            for ptype, keys in PROBLEMS.items():
                if any(s.get(k) for k in keys):
                    fired[ptype].setdefault(setup, set()).add(aspect)
            if s.get("PWLd") or s.get("PWL"):
                dormant.setdefault(aspect, set()).add(setup)
    problems, loaded = [], []
    for ptype, by_setup in fired.items():
        if not by_setup:
            continue
        if ptype in INFO_ONLY:  # gr-v1.1: the wind-loaded slopes, where two setups or more agree
            count = {a: sum(a in v for v in by_setup.values()) for a in ASPECTS}
            loaded = [a for a in ASPECTS if count[a] >= 2]
            continue
        if ptype in AGREE:  # gr-v1: only the aspects where two setups or more fire it
            count = {a: sum(a in v for v in by_setup.values()) for a in ASPECTS}
            aspects = {a for a, n in count.items() if n >= 2}
            if not aspects:
                continue
            by_setup = {k: v & aspects for k, v in by_setup.items() if v & aspects}
        else:
            aspects = set().union(*by_setup.values())
        problems.append({"type": ptype, "aspects": [a for a in ASPECTS if a in aspects],
                         "setups": len(by_setup), "confidence": "low" if len(by_setup) == 1 else "normal"})
    cell = cell_key({q["type"]: q["setups"] for q in problems})
    # Weak layers there but not counted (gr-v1): dormant, or active in one setup only
    counted = next((set(q["aspects"]) for q in problems if q["type"] == "persistent_weak_layers"), set())
    dormant_aspects = [a for a in ASPECTS if a in dormant and a not in counted]
    why = band_why(sig, p, z, day, table, fired, cell)
    danger, rating = estimate(table, cell), "table"
    quiet = quiet_band(sig, p, z, day) if not any(fired.values()) else None
    if quiet:
        danger, rating = (None, "no_snow") if quiet["thin"] else (1, "low") if quiet["low"] else (danger, rating)
        why["quiet"] = quiet
    why["rating"] = rating
    # the estimate is always drawn as low confidence (section 3)
    return {"height_m": z, "danger": danger, "rating": rating, "confidence": "low", "estimate": table["version"],
            "cell": cell, "setups_run": len(ran), "headline": headline, "problems": problems,
            "dormant": dormant_aspects, "loaded": loaded, "why": why}


def quiet_band(sig: dict, p: dict, z: int, day: str) -> dict | None:
    """gr-v1.2, on a band where no problem fired: the deepest snow, the most new snow in 72 h and a buried
    weak layer over every slope and setup of the band; thin: no rating, low: level 1."""
    vals = [s for slopes in sig.values() for sid, z2, _a, _azi in stations(p) if z2 == z
            for s in [slopes.get(sid, {}).get(day)] if s]
    if not vals:
        return None
    def num(v):  # numpy numbers too
        try:
            v = float(v)
        except (TypeError, ValueError):
            return 0.0
        return v if math.isfinite(v) else 0.0
    hs = max(num(s.get("hs")) if s.get("snow") else 0.0 for s in vals)
    hn72 = max(num(s.get("hn72")) for s in vals)
    weak = bool(any(s.get(k) for s in vals for k in QUIET_WEAK))  # numpy bools are not JSON
    hs, hn72 = float(hs), float(hn72)
    return {"hs_max": round(hs, 1), "hn72_max": round(hn72, 1), "weak_layer": weak, "thin": hs < QUIET_THIN_CM,
            "low": hn72 < QUIET_HN72_CM and not weak and hs < QUIET_HS_CM}


# ---------------------------------------------------------------- why this level (the app's "why" page)
# Only what the rules above decided and the values they read: the page shows them and applies nothing.
WHY_KEYS = ("hs", "hn24", "hn72", "hn12max", "lwc", "load7", "pwl_depth", "pwl_grain", "tmax", "tmax_prev", "wx")
WHY_FLAGS = tuple(k for keys in PROBLEMS.values() for k in keys) + ("PWLd",)


def level_source(table: dict, key: str) -> dict:
    """The level table entry estimate() used: its part (cells, by_count, all), key, level, n, levels."""
    for part, k in (("cells", key), ("by_count", count_key(key))):
        if k in table[part]:
            return {"part": part, "key": k, **table[part][k]}
    return {"part": "all", "key": "all", **table["all"]}


def band_why(sig: dict, p: dict, z: int, day: str, table: dict, fired: dict, cell: str) -> dict:
    """{"level": the table entry used, "runs": {problem: {aspect: setups that fired it}} before the
    agreement rule, "slopes": {aspect: {setup: the values read and the signals that fired}}}."""
    runs = {k: {a: sum(a in v for v in by.values()) for a in ASPECTS} for k, by in fired.items() if by}
    slopes: dict = {}
    for setup, by_sid in sig.items():
        for sid, z2, aspect, _azi in stations(p):
            s = by_sid.get(sid, {}).get(day)
            if z2 != z or not s:
                continue
            # NaN (ICON's runs have no liquid water) is not JSON: None
            clean = lambda v: None if isinstance(v, float) and not math.isfinite(v) else v
            slopes.setdefault(aspect, {})[setup] = {
                **{k: clean(s[k]) for k in WHY_KEYS if k in s}, "snow": bool(s.get("snow")),
                "fired": [k for k in WHY_FLAGS if s.get(k)]}
    return {"level": level_source(table, cell), "runs": runs, "slopes": slopes}


def rules_used(table: dict) -> dict:
    """The rule numbers this run used, sent with every forecast row so the app states them and never
    keeps its own (the author, 2026-12-30: everything must follow the model rules)."""
    return {"rules": RULES, "level_table": table["version"], "quantile": table["quantile"], "min_n": table["min_n"],
            "built_on": table["built_on"], "agree": 2,
            "hn_cm": asg.HN_CM, "hn12_cm": asg.HN12_CM, "snow_mm": asg.SNOW_MM, "wind_ms": asg.WIND_MS,
            "wind_hours": asg.WIND_HOURS, "lee_half": asg.LEE_HALF, "rain_t": asg.RAIN_T, "lwc_pct": asg.LWC_PCT,
            "lwc_depth_cm": asg.LWC_DEPTH, "warm_k": WARM_K, "pu": asg.PU, "load_days": LOAD_DAYS,
            "load_cm": LOAD_CM, "deep_load_cm": DEEP_LOAD_CM, "pwl_top_cm": PWL_TOP_CM,
            "pwl_bottom_cm": PWL_BOTTOM_CM, "pwl_deep_cm": PWL_DEEP_CM,
            "problems": {k: list(v) for k, v in PROBLEMS.items()}, "agree_problems": sorted(AGREE),
            "info_only": sorted(INFO_ONLY), "quiet_hn72_cm": QUIET_HN72_CM, "quiet_hs_cm": QUIET_HS_CM,
            "quiet_thin_cm": QUIET_THIN_CM, "quiet_weak": list(QUIET_WEAK), "wind": f"free {FREE_MODEL} {FREE_LEVELS[0]}-{FREE_LEVELS[1]} hPa"}


def forecast(a) -> int:
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0, tzinfo=None)
    today = now.date()
    days = [today + timedelta(days=k) for k in range(a.days + 1)]
    run_end = datetime.combine(days[-1], datetime.min.time()) + timedelta(hours=15)
    pts = [p for p in points() if a.range is None or p["id"] == a.range]
    setups = [v for v in asg.VARIANTS if a.setup is None or v[0] == a.setup]
    weather, first_ahead, season_end, model_end, free = {}, {}, {}, {}, {}
    season_status = {}
    for p in pts:
        for v in setups:
            done = os.path.join(season_dir(p, v[0]), "done.json")
            if not os.path.exists(done):
                raise SystemExit(f"{p['id']} {v[0]}: no season run")
            with open(done, encoding="utf-8") as f:
                info = json.load(f)
            season_status[(p["id"], v[0])] = info["status"]
            if not info["status"].startswith("ok"):
                print(f"{p['id']} {v[0]}: season run {info['status']}", flush=True)
            season_end[(p["id"], v[0])] = info["end"]
        for model in sorted({v[1] for v in setups}):
            ends = {season_end[(p["id"], v[0])] for v in setups if v[1] == model}
            if len(ends) != 1:
                raise SystemExit(f"{p['id']} {model}: setups' season runs end at different hours")
            last_day = datetime.fromisoformat(ends.pop()).date()
            start = date(asg.season_of(last_day), 10, 1)
            for z in p["elevations"]:
                past = fetch(p, model, z, start, last_day)
                ahead = fetch(p, model, z, last_day - timedelta(days=1), days[-1], api=AHEAD_API)
                data, first = merge(past, ahead)
                lc = last_complete(data)
                # a model whose forecast ends sooner (ICON-EU: about 5 days) runs to its last whole
                # reading day; later days rest on the other setups
                end = run_end
                while lc is not None and end > lc:
                    end -= timedelta(days=1)
                if lc is None or end.date() < today:
                    raise SystemExit(f"{p['id']} {model} {z} m: weather complete only to {lc}")
                key = (p["id"], model)
                model_end[key] = min(model_end.get(key, end), end)
                weather[(p["id"], model, z)] = data
                first_ahead[(p["id"], model, z)] = first
        # The free wind for the mountain weather (FREE_MODEL): one point a range, the season and the
        # forecast. A failure leaves the 10 m wind there and the job goes on
        try:
            free[p["id"]] = merge(fetch(p, FREE_MODEL, 0, start, last_day, hourly=FREE_HOURLY, unit="kmh"),
                                  fetch(p, FREE_MODEL, 0, last_day - timedelta(days=1), days[-1], api=AHEAD_API,
                                        hourly=FREE_HOURLY, unit="kmh"))[0]
        except Exception as e:
            print(f"{p['id']} free wind not fetched: {type(e).__name__}: {e}", flush=True)
    ends = sorted({f"{m} {e:%Y-%m-%d %H:%M}" for (_r, m), e in model_end.items()})
    print(f"weather ready: {len(pts)} ranges, runs to {', '.join(ends)} UTC", flush=True)
    jobs = [(p, v) for p in pts for v in setups]
    status = {}
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(run_forecast, p, v, {(m, z): w for (r, m, z), w in weather.items() if r == p["id"]},
                          model_end[(p["id"], v[1])]): (p, v) for p, v in jobs}
        for fu in as_completed(futs):
            p, v = futs[fu]
            try:
                status[(p["id"], v[0])] = fu.result()
            except Exception as e:  # report and go on
                status[(p["id"], v[0])] = f"RUNNER ERROR {type(e).__name__}: {e}"
            print(f"{p['id']} {v[0]}: {status[(p['id'], v[0])]}", flush=True)
    with open(LEVEL_TABLE, encoding="utf-8") as f:
        table = json.load(f)
    log_dir = os.path.join(GR, "log", now.strftime("%Y-%m-%dT%H"))
    os.makedirs(log_dir, exist_ok=True)
    rows, prof_rows, season_rows, weather_rows = [], [], [], []
    for p in pts:
        prof = {sid: {} for sid, *_x in stations(p)}
        sig = {v[0]: {sid: slope_signals(p, v[0], sid, azi, weather[(p["id"], v[1], z)], days,
                                         prof[sid] if v[0] == PROFILE_SETUP else None, free.get(p["id"]))
                      for sid, z, _a, azi in stations(p)} for v in setups}
        zs, names, edges = p["elevations"], band_names(p["elevations"]), band_edges(p["elevations"])
        result = {
            "range_id": p["id"], "issued_at": now.isoformat() + "Z", "rules": RULES,
            "setups": {v[0]: {"season_end": season_end[(p["id"], v[0])], "run": status[(p["id"], v[0])],
                              "run_end": model_end[(p["id"], v[1])].isoformat()} for v in setups},
            "forecast_from": {f"{m} {z}": t for (r, m, z), t in first_ahead.items() if r == p["id"]},
            "split_m": p["split_m"],
            "level_table": table["version"],
            "rules_used": {**rules_used(table), **({} if free.get(p["id"]) else {"wind": "10 m (free wind not fetched)"})},
            "days": {d.isoformat(): {b: {**band_problems(sig, p, z, d.isoformat(), table),
                                         **({"from_m": e} if e is not None else {})}
                                     for b, z, e in zip(names, zs, edges)} for d in days},
            "signals": sig,
        }
        result["snowline"] = snowlines(p, prof, [d.isoformat() for d in days])
        with open(os.path.join(log_dir, f"{p['id']}.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
        rows += rows_of(result)
        prof_rows += profile_rows(p, result, prof)
        prof_model = next((v[1] for v in setups if v[0] == PROFILE_SETUP), None)
        if prof_model:
            sr = season_row(p, weather, prof_model, result["issued_at"], today)
            if sr:
                season_rows.append(sr)
            wr = weather_row(p, weather, prof_model, result["issued_at"], now, free.get(p["id"]))
            if wr["heights"]:
                weather_rows.append(wr)
        for d in days:
            day = result["days"][d.isoformat()]
            text = "; ".join(f"{b} {day[b]['height_m']} m: " + (f"level {day[b]['danger']}, " if day[b]["danger"]
                                                                 else "no rating (thin snow), ") + (", ".join(
                f"{q['type']} {''.join(q['aspects'])} ({q['setups']})" for q in day[b]["problems"]) or "none")
                + (" [headline]" if day[b]["headline"] else "") for b in day)
            print(f"{p['id']} {d}: {text}", flush=True)
    with open(os.path.join(log_dir, "rows.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1)
    with open(os.path.join(log_dir, "profile-rows.json"), "w", encoding="utf-8") as f:
        json.dump(prof_rows, f)
    with open(os.path.join(log_dir, "season-rows.json"), "w", encoding="utf-8") as f:
        json.dump(season_rows, f, separators=(",", ":"))
    with open(os.path.join(log_dir, "weather-rows.json"), "w", encoding="utf-8") as f:
        json.dump(weather_rows, f, separators=(",", ":"))
    if a.write:
        if a.setup or a.range:
            raise SystemExit("a check run (--range or --setup) is never written")
        write_rows("forecasts", rows)
        write_rows("model_profiles", prof_rows)
        print(f"{len(rows)} forecasts and {len(prof_rows)} profile rows written", flush=True)
        if season_rows:  # one row a range, replaced every run (migration 0017)
            for sr in season_rows:
                upsert_rows("model_seasons", [sr], "range_id")
            print(f"{len(season_rows)} season rows written", flush=True)
        # The mountain weather (migration 0018): one row a range. Its own try, so a database without
        # the table yet does not stop the rest of the job
        # The season and wind_src columns come with migration 0019: without it, the rows go without them
        try:
            try:
                for wr in weather_rows:
                    upsert_rows("model_weather", [wr], "range_id")
            except Exception as e:
                print(f"weather rows with the season not written ({type(e).__name__}: {e}); without it", flush=True)
                for wr in weather_rows:
                    upsert_rows("model_weather", [{k: v for k, v in wr.items() if k not in ("season", "wind_src")}], "range_id")
            print(f"{len(weather_rows)} weather rows written", flush=True)
        except Exception as e:
            print(f"weather rows not written: {type(e).__name__}: {e}", flush=True)
    # The summary (2026-12-30: a setup that stops early must not pass unnoticed): every range-setup whose
    # season or forecast run was not clean, or whose bands ran on fewer setups than all
    print(summary(pts, setups, season_status, status, rows), flush=True)
    return 0


def summary(pts: list, setups: list, season_status: dict, status: dict, rows: list) -> str:
    bad = []
    for p in pts:
        for v in setups:
            s, f = season_status.get((p["id"], v[0]), "?"), status.get((p["id"], v[0]), "?")
            if not s.startswith("ok") or not f.startswith("ok"):
                bad.append(f"  {p['id']} {v[0]}: season {s}; forecast {f}")
    short = sorted({f"{r['range_id']} {r['valid_from'][:10]} {b} {r['bands'][b]['setups_run']} of {len(setups)}"
                    for r in rows for b in BAND_KEYS if b in r["bands"] and r["bands"][b]["setups_run"] < len(setups)})
    if not bad and not short:
        return f"SUMMARY: all {len(pts) * len(setups)} range-setups ok"
    return "\n".join([f"SUMMARY: {len(bad)} of {len(pts) * len(setups)} range-setups not clean"] + bad
                     + ([f"  bands on fewer setups: {len(short)}"] + [f"    {x}" for x in short[:40]] if short else []))


# ---------------------------------------------------------------- writer (step 5)

# The app already says "Test model, not a bulletin" above every forecast (i18n fcUnderTest): the row's
# note stays free for a remark on one run
NOTE_EL = NOTE_EN = None


def athens_6am(d: date) -> datetime:
    """06:00 in Greece on day d, in UTC (EET +2, EEST +3 from the last Sunday of March to the last of October)."""
    from zoneinfo import ZoneInfo
    return datetime(d.year, d.month, d.day, 6, tzinfo=ZoneInfo("Europe/Athens")).astimezone(timezone.utc)


def rows_of(result: dict) -> list[dict]:
    """One forecasts row per reading day, valid 06:00 to 06:00 Greek time (migration 0011's shape)."""
    rows = []
    for day, bands in result["days"].items():
        d = date.fromisoformat(day)
        keep = ("danger", "rating", "confidence", "estimate", "headline", "setups_run", "cell", "why")
        rows.append({
            "range_id": result["range_id"], "issued_at": result["issued_at"],
            "valid_from": athens_6am(d).isoformat(), "valid_to": athens_6am(d + timedelta(days=1)).isoformat(),
            "bands": {"split_m": result["split_m"], **{
                b: {**{k: bands[b][k] for k in keep}, "height_m": bands[b]["height_m"],
                    "setups_total": len(result["setups"]),
                    **({"from_m": bands[b]["from_m"]} if "from_m" in bands[b] else {}),
                    "dormant": bands[b].get("dormant", []), "loaded": bands[b].get("loaded", []),
                    "problems": [{"type": q["type"], "aspects": q["aspects"], "confidence": q["confidence"]}
                                 for q in bands[b]["problems"]]} for b in bands},
                **({"snowline": result["snowline"][day]} if day in result.get("snowline", {}) else {}),
                **({"rules": result["rules_used"]} if "rules_used" in result else {}),
                "setups": {k: v["run"] for k, v in result["setups"].items()}},
            "model": f"{result['rules']} {result['level_table']}; " + ", ".join(
                f"{k} to {v['season_end']}" for k, v in result["setups"].items()),
            "note_el": NOTE_EL, "note_en": NOTE_EN,
        })
    return rows


def profile_rows(p: dict, result: dict, prof: dict) -> list[dict]:
    """One model_profiles row per reading day (migration 0012): the slopes' profiles at 09:00 UTC
    (8 or 12: 4 aspects at each point)."""
    rows = []
    name = dict(zip(p["elevations"], band_names(p["elevations"])))
    for day in result["days"]:
        slopes = []
        for sid, z, aspect, _azi in stations(p):
            pr = prof.get(sid, {}).get(day)
            if pr is not None:
                slopes.append({"band": name[z], "height_m": z, "aspect": aspect, **pr})
        if slopes:
            rows.append({"range_id": p["id"], "issued_at": result["issued_at"], "valid_at": f"{day}T09:00:00Z",
                         "setup": PROFILE_SETUP, "model": f"{PROFILE_SETUP} to {result['setups'].get(PROFILE_SETUP, {}).get('season_end')}",
                         "split_m": p["split_m"], "slopes": slopes})
    return rows


# ---------------------------------------------------------------- snowline (the dark map, 2026-12-30)

SNOW_CM = 5  # snow on the ground from this depth (cm): the map's white starts here
SNOWLINE_BELOW_M = 600  # how far below the low point the line may be extrapolated


def aspect_line(z1: int, h1: float, z2: int, h2: float) -> int | None:
    """The height where the snow depth reaches SNOW_CM, from the depths at the low (z1) and high (z2)
    points of one aspect; None when neither point has snow. Below z1 the depths' gradient is carried
    down, at most SNOWLINE_BELOW_M; a slope with more snow low than high puts the line at z1."""
    if h1 < SNOW_CM and h2 < SNOW_CM:
        return None
    if h1 >= SNOW_CM and h2 < SNOW_CM:
        return z1
    if h1 < SNOW_CM:
        return round(z1 + (SNOW_CM - h1) / (h2 - h1) * (z2 - z1))
    grad = (h2 - h1) / (z2 - z1)
    z = z1 - (h1 - SNOW_CM) / grad if grad > 0 else z1 - SNOWLINE_BELOW_M
    return round(max(z, z1 - SNOWLINE_BELOW_M))


def column_line(col: list) -> int | None:
    """The line on one aspect from its points' depths, low to high [(z, hs)...]: between the first
    point without snow and the one above it, else from the lowest two (aspect_line)."""
    for (z1, h1), (z2, h2) in zip(col, col[1:]):
        if h1 < SNOW_CM <= h2:
            return aspect_line(z1, h1, z2, h2)
        if h1 >= SNOW_CM:  # snow from the lowest point up: extrapolate below it
            return aspect_line(z1, h1, z2, h2)
    return None  # no snow at any point


def snowlines(p: dict, prof: dict, days) -> dict:
    """Per reading day {"m": the range's line (median of the aspects, to 50 m) or None for no snow,
    "aspects": {N: m or None, ...}}, from the modelled snow depths; days without all points left out."""
    out = {}
    for day in days:
        aspects = {}
        for aspect in ASPECTS:
            col = [(z, prof.get(f"{p['prefix']}{z}{aspect}", {}).get(day)) for z in p["elevations"]]
            if all(pr is not None for _z, pr in col):
                aspects[aspect] = column_line([(z, pr["hs"]) for z, pr in col])
        if not aspects:
            continue
        found = sorted(v for v in aspects.values() if v is not None)
        # Most aspects bare: no snowline on the map (the snow is in patches at most)
        m = None if len(found) * 2 < len(aspects) else int(round(found[len(found) // 2] / 50) * 50)
        out[day] = {"m": m, "aspects": aspects}
    return out


def rest_url(url: str, path: str) -> str:
    """The REST address of a path; the variable may hold the project URL or the REST URL (.../rest/v1/)."""
    return url.strip().rstrip("/").removesuffix("/rest/v1") + "/rest/v1/" + path


def supabase_open(req: urllib.request.Request) -> bytes:
    """Send a request; on an HTTP error stop with Supabase's own explanation (the key is never printed)."""
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:500]
        raise SystemExit(f"Supabase answered {e.code} to {req.get_method()} {req.full_url.split('?')[0]}: {body}")


def write_rows(table: str, rows: list[dict]) -> None:
    """POST to Supabase with the service key, from the environment only (never in the repository)."""
    url, key = os.environ.get("RUCKSACK_SUPABASE_URL"), os.environ.get("RUCKSACK_SUPABASE_SERVICE_KEY")
    if not url or not key:
        raise SystemExit("set RUCKSACK_SUPABASE_URL and RUCKSACK_SUPABASE_SERVICE_KEY to write")
    if not rows:
        return
    req = urllib.request.Request(rest_url(url, table), data=json.dumps(rows).encode("utf-8"),
                                 method="POST", headers={"apikey": key, "Authorization": f"Bearer {key}",
                                                         "Content-Type": "application/json",
                                                         "Prefer": "return=minimal"})
    supabase_open(req)


def supabase_get(path: str) -> list:
    """GET from Supabase's REST API with the service key (environment only)."""
    url, key = os.environ.get("RUCKSACK_SUPABASE_URL"), os.environ.get("RUCKSACK_SUPABASE_SERVICE_KEY")
    if not url or not key:
        raise SystemExit("set RUCKSACK_SUPABASE_URL and RUCKSACK_SUPABASE_SERVICE_KEY to check")
    req = urllib.request.Request(rest_url(url, path),
                                 headers={"apikey": key, "Authorization": f"Bearer {key}"})
    return json.loads(supabase_open(req).decode("utf-8"))


# ---------------------------------------------------------------- daily evaluation (section 3)

CHECK_DAYS = 7  # days rewritten each night: late reports still count
SEEN = ("whumpf", "cracks", "recent_avalanches", "remote_trigger")  # app/src/lib/signs.js SEEN


def in_ring(lon: float, lat: float, ring: list) -> bool:
    inside, j = False, len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][:2]
        xj, yj = ring[j][:2]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def range_of(feats: list, lat: float, lon: float) -> str | None:
    """The model range a point lies in (as app/src/lib/ranges.js inRange)."""
    for ft in feats:
        g = ft["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        if any(in_ring(lon, lat, p[0]) for p in polys):
            return ft["properties"]["id"]
    return None


def forecast_day(iso: str) -> date:
    """The forecast day a time belongs to: 06:00 to 06:00 Greek time (rows_of)."""
    from zoneinfo import ZoneInfo
    t = datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Athens"))
    return (t - timedelta(hours=6)).date()


def check_rows(forecasts: list, reports: list, feats: list, today: date) -> list[dict]:
    """forecast_checks rows (migration 0013) for the last CHECK_DAYS days before today."""
    from zoneinfo import ZoneInfo
    first = today - timedelta(days=CHECK_DAYS)
    # The latest forecast per range, day and lead
    best = {}
    for f in forecasts:
        day = forecast_day(f["valid_from"])
        issued = datetime.fromisoformat(f["issued_at"].replace("Z", "+00:00")).astimezone(ZoneInfo("Europe/Athens")).date()
        lead = (day - issued).days
        if not (first <= day < today) or not 0 <= lead <= 3:
            continue
        k = (f["range_id"], day, lead)
        if k not in best or f["issued_at"] > best[k]["issued_at"]:
            best[k] = f
    # Reports per range and day; each forecast puts them in its own bands (no elevation: every band)
    seen = {}
    for o in reports:
        if o.get("lat") is None or o.get("lon") is None:
            continue
        rid = range_of(feats, float(o["lat"]), float(o["lon"]))
        if rid:
            seen.setdefault((rid, forecast_day(o["observed_at"])), []).append(o)
    rows = []
    for (rid, day, lead), f in sorted(best.items()):
        bands = f["bands"]
        for band in [b for b in ("low", "mid", "high") if b in bands]:
            b = bands[band]
            obs = [o for o in seen.get((rid, day), [])
                   if o.get("elevation_m") is None or band_of(bands, float(o["elevation_m"])) == band]
            ops = [o["assessment"] for o in obs if isinstance(o.get("assessment"), dict)]
            rows.append({
                "range_id": rid, "day": day.isoformat(), "band": band, "lead_days": lead,
                "model_level": b.get("danger"), "model_problems": sorted({q["type"] for q in b.get("problems", [])}),
                "model": f.get("model"), "reports": len(obs),
                "opinion_levels": [a["danger"] for a in ops if isinstance(a.get("danger"), int)],
                "opinion_problems": sorted({p for a in ops for p in (a.get("problems") or [])}),
                "seen_signs": sum(1 for o in obs if set(o.get("signs") or []) & set(SEEN)),
                "avalanche_reports": sum(1 for o in obs if o.get("avalanches")),
                "pits": sum(1 for o in obs if o.get("kind") == "pit"),
                "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            })
    return rows


def score(rows: list[dict]) -> list[str]:
    """Plain counts for the log: the model's level against the testers' (the median opinion) per lead."""
    out = []
    for lead in sorted({r["lead_days"] for r in rows}):
        pairs = []
        for r in rows:
            if r["lead_days"] == lead and r["model_level"] and r["opinion_levels"]:
                ops = sorted(r["opinion_levels"])
                pairs.append((r["model_level"], ops[len(ops) // 2]))
        if not pairs:
            out.append(f"lead {lead}: no expert opinions yet")
            continue
        n = len(pairs)
        exact = sum(m == o for m, o in pairs)
        near = sum(abs(m - o) <= 1 for m, o in pairs)
        low = sum(m < o for m, o in pairs)
        out.append(f"lead {lead}: {n} band-days with opinions, same level {exact} ({100 * exact // n} %), "
                   f"within one {near}, model lower {low}, higher {n - exact - low}")
    return out


def check(a) -> int:
    with open(RANGES, encoding="utf-8") as f:
        feats = [ft for ft in json.load(f)["features"] if ft["properties"].get("model")]
    today = datetime.now(timezone.utc).date() if not a.today else date.fromisoformat(a.today)
    since = athens_6am(today - timedelta(days=CHECK_DAYS)).isoformat()
    until = athens_6am(today).isoformat()
    q = urllib.parse.quote
    forecasts = supabase_get(f"forecasts?select=range_id,issued_at,valid_from,bands,model"
                             f"&valid_from=gte.{q(since)}&valid_from=lt.{q(until)}&limit=5000")
    reports = supabase_get(f"published_observations?select=lat,lon,observed_at,elevation_m,kind,assessment,signs,avalanches"
                           f"&observed_at=gte.{q(since)}&observed_at=lt.{q(until)}&limit=5000")
    rows = check_rows(forecasts, reports, feats, today)
    print(f"check: {len(forecasts)} forecasts, {len(reports)} reports, {len(rows)} rows "
          f"for {today - timedelta(days=CHECK_DAYS)} to {today - timedelta(days=1)}", flush=True)
    for line in score(rows):
        print(line, flush=True)
    if a.write and rows:
        upsert_rows("forecast_checks", rows, "range_id,day,band,lead_days")
        print(f"{len(rows)} check rows written", flush=True)
    return 0


def model_snowlines(forecasts: list, today: date) -> dict:
    """Range id -> bands.snowline of today's latest forecast (rows without one are left out)."""
    best = {}
    for f in forecasts:
        line = (f.get("bands") or {}).get("snowline")
        if line is None or forecast_day(f["valid_from"]) != today:
            continue
        if f["range_id"] not in best or f["issued_at"] > best[f["range_id"]][0]:
            best[f["range_id"]] = (f["issued_at"], line)
    return {k: v[1] for k, v in best.items()}


def snow(a) -> int:
    """Today's snowline map (gr_snow.py): the satellite everywhere, corrected by the model in the ranges."""
    import gr_snow
    with open(RANGES, encoding="utf-8") as f:
        feats = json.load(f)["features"]
    from zoneinfo import ZoneInfo
    today = date.fromisoformat(a.today) if a.today else (datetime.now(ZoneInfo("Europe/Athens")) - timedelta(hours=6)).date()
    model = {}
    if not a.no_model:
        q = urllib.parse.quote
        since = athens_6am(today).isoformat()
        model = model_snowlines(supabase_get(f"forecasts?select=range_id,issued_at,valid_from,bands"
                                             f"&valid_from=eq.{q(since)}&limit=1000"), today)
    row = gr_snow.build(feats, model, today)
    print(f"snow {today}: satellite days {row['sources']['days'] or 'none'}, model lines for {len(model)} ranges", flush=True)
    for rid, r in sorted(row["ranges"].items()):
        print(f"  {rid:12s} model {r['model']}, satellite {r['sat']} (confidence {r['conf']}) -> {r['m']}", flush=True)
    log_dir = os.path.join(GR, "log", "snow")
    os.makedirs(log_dir, exist_ok=True)
    with open(os.path.join(log_dir, f"{today}.json"), "w", encoding="utf-8") as f:
        json.dump(row, f)
    if a.write:
        upsert_rows("snowlines", [{**row, "issued_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}], "day")
        print("snowline row written", flush=True)
    return 0


def upsert_rows(table: str, rows: list[dict], on_conflict: str) -> None:
    """Insert or update by key; only the columns sent change (bulletin_level, typed by hand, stays)."""
    url, key = os.environ["RUCKSACK_SUPABASE_URL"], os.environ["RUCKSACK_SUPABASE_SERVICE_KEY"]
    req = urllib.request.Request(rest_url(url, f"{table}?on_conflict={on_conflict}"),
                                 data=json.dumps(rows).encode("utf-8"), method="POST",
                                 headers={"apikey": key, "Authorization": f"Bearer {key}",
                                          "Content-Type": "application/json",
                                          "Prefer": "resolution=merge-duplicates,return=minimal"})
    supabase_open(req)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("season", help="the nightly season run, from 1 October, state written at its end")
    s.add_argument("--range", help="one range id (a check run)")
    s.add_argument("--setup", help="one setup name (a check run)")
    s.add_argument("--to", help="last day of the run (default: the day before yesterday, UTC)")
    s.add_argument("--workers", type=int, default=4)
    fc = sub.add_parser("forecast", help="from the season run's state through tomorrow, signals and problems")
    fc.add_argument("--range", help="one range id (a check run)")
    fc.add_argument("--setup", help="one setup name (a check run)")
    fc.add_argument("--workers", type=int, default=4)
    fc.add_argument("--days", type=int, default=AHEAD_DAYS, help="days ahead after today")
    fc.add_argument("--write", action="store_true", help="write the rows to Supabase (else only to the log)")
    sub.add_parser("points", help="list the points")
    ck = sub.add_parser("check", help="the daily evaluation: the last 7 days' forecasts beside the reports")
    ck.add_argument("--write", action="store_true", help="write the rows to forecast_checks (else only print)")
    ck.add_argument("--today", help="as if run on this day (YYYY-MM-DD)")
    sn = sub.add_parser("snow", help="today's snowline map: satellite snow cover, corrected by the model in the ranges")
    sn.add_argument("--write", action="store_true", help="write the row to snowlines (else only the log)")
    sn.add_argument("--today", help="as if run on this day (YYYY-MM-DD)")
    sn.add_argument("--no-model", action="store_true", help="the satellite alone (no Supabase key needed)")
    a = ap.parse_args()
    if a.cmd == "snow":
        return snow(a)
    if a.cmd == "forecast":
        return forecast(a)
    if a.cmd == "check":
        return check(a)
    if a.cmd == "points":
        for p in points():
            print(f"{p['id']:10s} {p['prefix']} summit {p['summit_m']} m: points {p['elevations']}, split {p['split_m']}")
        return 0
    return season(a)


if __name__ == "__main__":
    raise SystemExit(main())
