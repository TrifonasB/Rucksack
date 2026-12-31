# Rucksack — European phase: repeat the drift small run's failed runs to see if they fail the same way.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
User, 2026-12-31: are the 3 ICON-EU crashes of the drift small run consistent? Each failed run is run
again twice, unchanged, in its own folder (runs/eu/model-drift-repeat/<n>/), so the small run's output
is untouched. Same crash date each time = deterministic (the input or the model state); different or
none = something in the machine (memory, timing). Only the done status and resets are kept.

With --widen: each failed run once with drift_run's level 4 (drift off from 1, then 3 days before the crash
day, restarting from that day's state), to see whether it gets past the crash.

Usage:  .venv/Scripts/python trial/eu_drift_repeat.py [--widen]
"""

import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

import eu_drift as ed
import eu_round as er

FAILED = (("ES-CT-RF", 2000), ("ES-CT-RF", 2300), ("ES-CT-PA", 2300))  # ICON-EU, rotation N/E/S/W
SEASON, SETUP, REPEATS = 2025, "icon_eu_iswr_p1.2", 2
ROOT = os.path.join(er.EU, "model-drift-repeat")


def one(rep: int, rid: str, z: int, widen: tuple = ()) -> str:
    import drift_run as dr
    dr.WIDEN_DAYS = widen
    p = next(x for x in er.points(SEASON) if x["id"] == rid)
    name, model, _lw, rain, _t = next(v for v in ed.setups(SEASON) if v[0] == SETUP)
    ed.MODEL_DRIFT = os.path.join(ROOT, str(rep))
    msg = ed.run_one(p, SEASON, name, model, rain, z, 0)
    out = os.path.join(ed.MODEL_DRIFT, f"{rid}-{SEASON}", name, "output")
    shutil.rmtree(out, ignore_errors=True)  # profiles not needed, only whether and where it breaks
    return f"repeat {rep}: {msg}"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--widen" in sys.argv:  # the level-4 fix: drift off from 1, then 3 days before the crash day
        jobs = [(1, rid, z, (1, 3)) for rid, z in FAILED]
    else:
        jobs = [(r, rid, z) for r in range(1, REPEATS + 1) for rid, z in FAILED]
    print(f"{len(jobs)} repeat runs", flush=True)
    with ProcessPoolExecutor(max_workers=len(jobs)) as ex:
        futs = [ex.submit(one, *j) for j in jobs]
        for f in as_completed(futs):
            try:
                print(f.result(), flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"RUNNER ERROR {type(e).__name__}: {e}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
