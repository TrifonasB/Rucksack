# Rucksack — European phase: SNOWPACK with snow drift on the free-air wind.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "European drift round, small run first" (fixed 2026-12-31, before
any drift run). The Greek drift runner (drift_run.py, v5: restart only where a run breaks, test 7c's
+1.2 C switch) at the European points:

  per region, season, setup (ECMWF and ICON-EU, iswr +1.2 C; no Tirol) and band: two runs, a flat
  station plus 4 virtual slopes at 30 degrees with erosion and redistribution on (N/E/S/W, and
  NE/SE/SW/NW with the drift direction turned by -45 degrees). Drift wind: the free-air wind at the
  band's height (ECMWF IFS 0.25 deg, 850-700 hPa) as VW_DRIFT and DW; the 10 m wind drives the energy
  balance. The slopes' profiles are moved to <model-drift>/<region>-<season>/<setup>/output/<sid>.pro
  under the round's slope ids, so eu_round.signals computes the usual signals on them, and the drift
  surplus against the run without drift (runs/eu/model-perslope) is written to drift.json:
    WSf  >= 10 cm more snow <= 3 days old;  WSo  >= 20 cm more snow <= 14 days old.

Usage:  .venv/Scripts/python trial/eu_drift.py --season 2025 --regions SI-3 SI-6 ES-CT-PA ES-CT-RF [--workers 4]
        .venv/Scripts/python trial/eu_drift.py --season 2025 --regions ... --accept   (runner criteria)
        ... --inputs-only (fetch the weather caches only); --finish-only (signals and surplus after a cloud merge)
  RUCKSACK_DRIFT_SETUPS  setups to run (default both; the full round: ecmwf_ifs_iswr_p1.2)
  RUCKSACK_DRIFT_BASELINE  the run without drift (default runs/eu/model-perslope)
"""

import argparse
import glob
import json
import os
import shutil
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, datetime, timedelta

from openavy.config_writer import _write_sno_file, slope_sno_dir, write_ini
from openavy.smet_reader import Station

import asg_mechanisms as asg
import drift_run as dr
import eu_round as er
from eu_wind_check import free_at, free_data
from vardousia_trial import patch_ini

MODEL_DRIFT = os.path.join(er.EU, "model-drift")
# The run without drift; the unseen regions' (holdout B) is runs/eu/model-holdout.
BASELINE = os.environ.get("RUCKSACK_DRIFT_BASELINE") or os.path.join(er.EU, "model-perslope")
# The full round runs ECMWF only (user, 2026-12-31): RUCKSACK_DRIFT_SETUPS=ecmwf_ifs_iswr_p1.2. An environment
# variable, so the worker processes (fresh on Windows) see it too.
SETUPS = tuple((os.environ.get("RUCKSACK_DRIFT_SETUPS") or "ecmwf_ifs_iswr_p1.2 icon_eu_iswr_p1.2").split())
ROTATIONS = {0: ("N", "E", "S", "W"), 45: ("NE", "SE", "SW", "NW")}
ANGLE = 30.0


def setups(season: int) -> list:
    return [v for v in er.variants(season) if v[0] in SETUPS]


def free_series(p: dict, season: int, z: int) -> tuple[dict, dict]:
    data = free_data(p, season)
    times = {datetime.fromisoformat(t): j for j, t in enumerate(data["hourly"]["time"])}
    ws, wd = free_at(data, z, times)
    return ({t: ws[j] for t, j in times.items()}, {t: wd[j] for t, j in times.items()})


def run_dir(p: dict, season: int, name: str, sid: str) -> str:
    return os.path.join(MODEL_DRIFT, f"{p['id']}-{season}", name, "runs", sid)


def run_one(p: dict, season: int, name: str, model: str, rain: str, z: int, rot: int) -> str:
    """One drift run (flat + 4 virtual slopes), test 7c-v5's runner."""
    dr.configure("7c-W2-v5")  # v5 runner, +1.2 C switch (workers are fresh processes on Windows)
    sid = f"{p['prefix']}{z}{'R' if rot else ''}"
    base = run_dir(p, season, name, sid)
    done = os.path.join(base, "done")
    if os.path.exists(done):
        with open(done, encoding="utf-8") as f:
            return f"{p['id']} {name} {sid}: already run ({f.read().strip()})"
    smet_dir, sno_dir, ini_dir, out_dir = (os.path.join(base, d) for d in ("smet", "sno", "ini", "output"))
    for d in (smet_dir, sno_dir, ini_dir, out_dir):
        os.makedirs(d, exist_ok=True)
    start, end_day = asg.span(season)
    ws, wd = free_series(p, season, z)
    station = Station(sid, p["lat"], p["lon"], float(z), 0.0, ANGLE, False)
    ini = write_ini(station, smet_dir, sno_dir, out_dir, ini_dir, wind_drift=True)
    folder = slope_sno_dir(sno_dir, sid)
    os.makedirs(folder, exist_ok=True)
    for old in glob.glob(os.path.join(folder, "*.haz")) + glob.glob(os.path.join(out_dir, "slopes", sid, "*.pro")):
        os.remove(old)
    d0 = date.fromisoformat(start)
    _write_sno_file(os.path.join(folder, f"{sid}.sno"), station, sid, 0.0, 0.0, d0)
    for k, aspect in enumerate(ROTATIONS[rot], start=1):
        _write_sno_file(os.path.join(folder, f"{sid}{k}.sno"), station, f"{sid}{k}", ANGLE, dr.AZI[aspect], d0)
    patch_ini(ini, rain)
    import configparser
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
    data = er.fetch(p, season, model, z)
    slopes = [(os.path.join(folder, f"{sid}.sno"), sid, 0.0, 0.0)] + [
        (os.path.join(folder, f"{sid}{k}.sno"), f"{sid}{k}", ANGLE, dr.AZI[a]) for k, a in enumerate(ROTATIONS[rot], 1)]
    smet = lambda calm: dr.drift_smet(os.path.join(smet_dir, f"{sid}.smet"), sid, z, data, ws, wd, rot,  # noqa: E731
                                      p["lat"], p["lon"], frozenset(calm))
    begin = datetime.fromisoformat((d0 + timedelta(days=1)).isoformat() + "T00:00")
    status, log = dr.run_on_break(base, ini, ini_dir, os.path.join(out_dir, "slopes", sid), slopes, station, smet,
                                  begin, datetime.fromisoformat(f"{end_day}T23:00"))
    with open(os.path.join(base, "resets.json"), "w", encoding="utf-8") as f:
        json.dump(log, f, indent=1)
    # the slopes' profiles under the round's slope ids, so eu_round.signals reads them
    out = os.path.join(MODEL_DRIFT, f"{p['id']}-{season}", name, "output")
    os.makedirs(out, exist_ok=True)
    for k, aspect in enumerate(ROTATIONS[rot], start=1):
        src = os.path.join(out_dir, "slopes", sid, f"{sid}{k}.pro")
        if os.path.exists(src):
            os.replace(src, os.path.join(out, f"{p['prefix']}{z}{aspect}.pro"))
    for d in (smet_dir, sno_dir, ini_dir, out_dir):  # inputs and the flat station: not kept
        shutil.rmtree(d, ignore_errors=True)
    with open(done, "w", encoding="utf-8") as f:
        f.write(f"{dr.RUN_VERSION} {status}\n")
    return f"{p['id']} {name} {sid}: {status}"


def fresh_by_day(pro: str, days: list) -> dict:
    from snowpacktools.snowpro import snowpro
    profs = snowpro.read_pro(pro, res="1h")[0]
    out = {}
    for d in days:
        when = datetime(d.year, d.month, d.day, 9)
        q = profs.get(when)
        if q is not None:
            out[d.isoformat()] = (dr.fresh(q, when, dr.F3), dr.fresh(q, when, dr.F14), len(q.get("height", [])) > 0)
    return out


def finish(p: dict, season: int, name: str) -> str:
    """Signals, drift surplus and archive for one region-setup once its runs are done."""
    os.environ["RUCKSACK_EU_MODEL"] = MODEL_DRIFT
    base = os.path.join(MODEL_DRIFT, f"{p['id']}-{season}", name)
    sids = [f"{p['prefix']}{z}{'R' if rot else ''}" for z in p["elevations"] for rot in ROTATIONS]
    if not all(os.path.exists(os.path.join(base, "runs", s, "done")) for s in sids):
        return f"{p['id']} {name}: runs not finished"
    restart = {}
    for s in sids:
        with open(os.path.join(base, "runs", s, "resets.json"), encoding="utf-8") as f:
            br = json.load(f).get("breaks") or []
        restart[s] = min((b[1] for b in br), default=None)
    with open(os.path.join(base, "done"), "w", encoding="utf-8") as f:
        f.write("drift v5\n")
    er.signals(p, season, only=name)
    target = os.path.join(base, "output", "drift.json")
    if not os.path.exists(target):
        start, end = asg.span(season)
        days = [date.fromisoformat(start) + timedelta(days=k) for k in range(2, 300)]
        days = [d for d in days if d <= date.fromisoformat(end)]
        result = {}
        for sid, z, aspect, _azi in er.stations(p):
            pd = os.path.join(base, "output", f"{sid}.pro")
            pb = os.path.join(BASELINE, f"{p['id']}-{season}", name, "output", f"{sid}.pro")
            had = os.path.exists(pb)
            if not (er.unpack(pd) and er.unpack(pb)):
                continue
            a, b = fresh_by_day(pd, days), fresh_by_day(pb, days)
            if not had:
                os.remove(pb)  # the baseline stays archived (.xz) only
            rs = restart.get(f"{p['prefix']}{z}{'R' if aspect in ROTATIONS[45] else ''}")
            per = {}
            for d, (f3, f14, snow) in a.items():
                g3, g14, _s = b.get(d, (0.0, 0.0, False))
                per[d] = {"s3": round(f3 - g3, 1), "s14": round(f14 - g14, 1), "WSf": snow and f3 - g3 >= dr.F3_CM,
                          "WSo": snow and f14 - g14 >= dr.F14_CM, "restarted": rs is not None and d >= rs}
            result[sid] = per
        with open(target + ".tmp", "w", encoding="utf-8") as f:
            json.dump(result, f, default=lambda o: o.item() if hasattr(o, "item") else str(o))
        os.replace(target + ".tmp", target)
    er.archive(p, season, name)
    return f"{p['id']} {name}: signals and drift surplus written"


def accept(pts: list, season: int) -> str:
    runs = ok = calm = run_days = 0
    failed = []
    for p in pts:
        for name, *_r in setups(season):
            for done in glob.glob(os.path.join(MODEL_DRIFT, f"{p['id']}-{season}", name, "runs", "*", "done")):
                runs += 1
                with open(done, encoding="utf-8") as f:
                    s = f.read().strip()
                ok += s.startswith("v5 ok")
                if not s.startswith("v5 ok"):
                    failed.append(f"{p['id']} {name} {os.path.basename(os.path.dirname(done))}: {s}")
                with open(os.path.join(os.path.dirname(done), "resets.json"), encoding="utf-8") as f:
                    calm += len(json.load(f)["calm_days"])
                start, end = asg.span(season)
                run_days += (date.fromisoformat(end) - date.fromisoformat(start)).days
    pc = lambda a, b: 100 * a / b if b else float("nan")  # noqa: E731
    return (f"Runs complete: {ok} of {runs} ({pc(ok, runs):.0f} %, needs >= 95 %); days without drift {calm} of "
            f"{run_days} ({pc(calm, run_days):.2f} %, needs <= 1 %)." + ("\nFailed: " + "; ".join(failed) if failed else ""))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--regions", nargs="*")
    ap.add_argument("--points", help="points file under runs/eu/regions (unseen regions)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--accept", action="store_true")
    ap.add_argument("--no-finish", action="store_true",
                    help="SNOWPACK runs only (GitHub Actions); signals and drift surplus are computed here later")
    ap.add_argument("--inputs-only", action="store_true",
                    help="fetch the weather caches (free air and the setups' models) and stop")
    ap.add_argument("--finish-only", action="store_true",
                    help="signals and drift surplus for region-setups whose runs are all done (after a cloud merge)")
    a = ap.parse_args()
    if a.points:
        os.environ["RUCKSACK_EU_POINTS"] = a.points
    os.environ["RUCKSACK_EU_MODEL"] = MODEL_DRIFT
    pts = [p for p in er.points(a.season) if not a.regions or p["id"] in a.regions]
    if a.accept:
        print(accept(pts, a.season))
        return 0
    for p in pts:  # inputs first, one request at a time
        free_data(p, a.season)
        for _n, model, *_r in setups(a.season):
            for z in p["elevations"]:
                er.fetch(p, a.season, model, z)
    if a.inputs_only:
        print(f"inputs in place for {len(pts)} regions", flush=True)
        return 0
    if a.finish_only:
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            futs = {ex.submit(finish, p, a.season, name): p for p in pts for name, *_r in setups(a.season)}
            for fu in as_completed(futs):
                try:
                    print(fu.result(), flush=True)
                except Exception as e:
                    print(f"{futs[fu]['id']}: FINISH ERROR {type(e).__name__}: {e}\n{traceback.format_exc()}", flush=True)
        print(accept(pts, a.season), flush=True)
        return 0
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)
    jobs = [(p, a.season, name, model, rain, z, rot) for p in pts for name, model, _lw, rain, _t in setups(a.season)
            for z in p["elevations"] for rot in ROTATIONS]
    print(f"{len(jobs)} drift runs, {a.workers} workers", flush=True)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(run_one, *j): j for j in jobs}
        for k, fu in enumerate(as_completed(futs), start=1):
            try:
                line = fu.result()
            except Exception as e:
                line = f"{futs[fu][0]['id']} {futs[fu][2]}: RUNNER ERROR {type(e).__name__}: {e}\n" + traceback.format_exc()
            print(f"[{k}/{len(jobs)}] {line}", flush=True)
        if a.no_finish:
            return 0
        futs = {ex.submit(finish, p, a.season, name): p for p in pts for name, *_r in setups(a.season)}
        for fu in as_completed(futs):
            try:
                print(fu.result(), flush=True)
            except Exception as e:
                print(f"{futs[fu]['id']}: FINISH ERROR {type(e).__name__}: {e}\n{traceback.format_exc()}", flush=True)
    print(accept(pts, a.season), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
