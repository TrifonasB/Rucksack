# Rucksack — why do the drift runs break? Snow depth on each slope at the last profile before the break.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Descriptive. For every failed drift run (done file contains FAILED, or drift was switched off after a
crash), read the last profile written to each slope's .pro (code 0501 = element heights, cm) and report
the snow depth and element count per slope, and the hours before the break.

Usage:  .venv/Scripts/python trial/crash_diag.py [--root runs/asg-drift]
"""

import argparse
import glob
import os
import sys
from datetime import datetime

from vardousia_trial import ROOT


def last_profile(pro: str) -> tuple[datetime | None, float, int]:
    """(time, snow depth cm, elements) of the last profile in a .pro file."""
    with open(pro, "rb") as f:
        f.seek(0, os.SEEK_END)
        f.seek(max(0, f.tell() - 400_000))
        tail = f.read().decode("utf-8", errors="replace").splitlines()
    t, hs, n = None, 0.0, 0
    for ln in tail:
        if ln.startswith("0500,") and ln[5:6].isdigit():
            t, hs, n = datetime.strptime(ln[5:].strip(), "%d.%m.%Y %H:%M:%S"), 0.0, 0
        elif ln.startswith("0501,") and t is not None:
            v = ln.split(",")[1:]
            n = int(float(v[0])) if v else 0
            hs = float(v[-1]) if n > 0 else 0.0
    return t, hs, n


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.join(ROOT, "runs", "asg-drift"))
    a = ap.parse_args()
    rows = []
    for done in glob.glob(os.path.join(a.root, "*-*", "*", "*", "done")):
        with open(done, encoding="utf-8") as f:
            status = f.read().strip()
        if "FAILED" not in status:
            continue
        base = os.path.dirname(done)
        sid = os.path.basename(base)
        slopes = []
        for pro in sorted(glob.glob(os.path.join(base, "output", "slopes", sid, "*.pro"))):
            t, hs, n = last_profile(pro)
            slopes.append((os.path.basename(pro)[len(sid):-4] or "flat", t, hs, n))
        rel = os.path.relpath(base, a.root)
        kind = "error" if "exit 1)" in status else "silent"
        t_end = min((s[1] for s in slopes if s[1]), default=None)
        thin = min((s[2] for s in slopes if s[0] != "flat"), default=float("nan"))
        rows.append((rel, kind, t_end, thin, slopes, status.split(":")[1][:60] if kind == "error" else ""))
    print("| Run | Kind | Last profile | Thinnest slope (cm) | Slopes 1-4: HS cm (elements) | Error |")
    print("|---|---|---|---|---|---|")
    for rel, kind, t_end, thin, slopes, err in sorted(rows):
        sl = ", ".join(f"{k}: {hs:.1f} ({n})" for k, _t, hs, n in slopes if k != "flat")
        print(f"| {rel} | {kind} | {t_end:%Y-%m-%d %H} | {thin:.1f} | {sl} | {err.strip()} |"
              if t_end else f"| {rel} | {kind} | – | – | {sl} | {err.strip()} |")
    thin = [r[3] for r in rows]
    for lim in (1, 2, 5, 10):
        print(f"\nthinnest slope < {lim} cm: {sum(1 for x in thin if x < lim)} of {len(thin)}", end="")
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
