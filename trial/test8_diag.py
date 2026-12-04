# Rucksack — test 8 diagnostics: why the chunked runs differ from test 7b.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Descriptive, written after test 8's acceptance check failed criterion 3 (2026-12-04). No pass criteria.

Splits the criterion 3 comparison (09:00 snow depth, test 8 against test 7b) by how clean each run is:
  clean    test 8: no reset, no day without drift;  test 7b: "v3 ok" with no drift-off hours
  other    every other run that finished in both
For each slope of the clean runs, the first day the depths differ by more than 0.5 cm, and how many
days that is after the last 7-day piece boundary (0 = the boundary day itself).

Usage:  .venv/Scripts/python trial/test8_diag.py
Writes runs/asg-drift-8/diag.md.
"""

import glob
import os
import sys
from collections import Counter
from datetime import date, datetime

from drift_run import PIECE_DAYS, ROOT, TESTS, hs_at_9

NEW, OLD = (os.path.join(ROOT, "runs", TESTS[t][0]) for t in ("8", "7b"))
TOL = 0.5


def status(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    agree = Counter()
    total = Counter()
    lag = Counter()
    firsts = []
    never = 0
    for done in sorted(glob.glob(os.path.join(NEW, "*-*", "*", "*", "done"))):
        base = os.path.dirname(done)
        rel = os.path.relpath(base, NEW)
        old_done = os.path.join(OLD, rel, "done")
        new_s = status(done)
        if not new_s.startswith("v4 ok") or not os.path.exists(old_done):
            continue
        old_s = status(old_done)
        if not old_s.startswith("v3 ok"):
            continue
        clean = "bare resets 0, 5 cm resets 0, days without drift 0" in new_s and old_s == "v3 ok"
        group = "clean" if clean else "other"
        season = int(rel.split(os.sep)[0].split("-")[1])
        start = date(season, 10, 2)
        sid = os.path.basename(base)
        for pro in sorted(glob.glob(os.path.join(base, "output", "slopes", sid, "*.pro"))):
            old_pro = os.path.join(OLD, rel, "output", "slopes", sid, os.path.basename(pro))
            if not os.path.exists(old_pro):
                continue
            a, b = hs_at_9(pro), hs_at_9(old_pro)
            days = sorted(a.keys() & b.keys(), key=lambda d: datetime.strptime(d, "%d.%m.%Y"))
            ok = [abs(a[d] - b[d]) <= TOL for d in days]
            agree[group] += sum(ok)
            total[group] += len(ok)
            if not clean:
                continue
            bad = [d for d, o in zip(days, ok) if not o]
            if not bad:
                never += 1
                continue
            d0 = datetime.strptime(bad[0], "%d.%m.%Y").date()
            k = (d0 - start).days % PIECE_DAYS
            lag[k] += 1
            firsts.append((d0.isoformat(), f"{rel}{os.sep}{os.path.basename(pro)}", a[bad[0]], b[bad[0]]))
    pc = lambda x, n: 100 * x / n if n else float("nan")
    L = ["# Test 8 diagnostics: chunked runs against test 7b", "",
         "Descriptive, after the acceptance check failed criterion 3. Script: trial/test8_diag.py.", "",
         "| Runs | Slope-days compared | Within 0.5 cm |", "|---|---|---|"]
    for g in ("clean", "other"):
        L.append(f"| {g} | {total[g]} | {pc(agree[g], total[g]):.2f} % |")
    L += ["", f"Clean slopes that never differ by more than 0.5 cm: {never} of {never + len(firsts)}", "",
          "First difference, days after the last piece boundary (0 = boundary day):", "",
          "| Days after boundary | Slopes |", "|---|---|"]
    L += [f"| {k} | {lag[k]} |" for k in range(PIECE_DAYS)]
    L += ["", "Earliest first differences (date, slope, test 8 cm, test 7b cm):", ""]
    L += [f"- {d} {p}: {x:.1f} vs {y:.1f}" for d, p, x, y in sorted(firsts)[:15]]
    out = os.path.join(NEW, "diag.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
