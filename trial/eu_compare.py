# Rucksack — European phase: compare two signals.json files (a runner check).
# Copyright (C) 2026 the Rucksack contributors
"""Usage: eu_compare.py A/signals.json B/signals.json

Reports, per signal, how many slope-days differ, which slopes, and the first days;
numbers are compared with a small tolerance, booleans exactly."""
import json
import sys
from collections import defaultdict


def same(a, b) -> bool:
    if isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        return a == b
    if a != a and b != b:  # both NaN
        return True
    return abs(a - b) <= 1e-6 * max(1.0, abs(a), abs(b))


def main() -> int:
    with open(sys.argv[1], encoding="utf-8") as f:
        a = json.load(f)
    with open(sys.argv[2], encoding="utf-8") as f:
        b = json.load(f)
    if set(a) != set(b):
        print("slopes only in A:", sorted(set(a) - set(b)), "only in B:", sorted(set(b) - set(a)))
    diffs = defaultdict(list)  # key -> [(sid, day, a, b)]
    days_total = 0
    for sid in sorted(set(a) & set(b)):
        da, db = a[sid], b[sid]
        for day in sorted(set(da) - set(db)):
            diffs["<day only in A>"].append((sid, day, None, None))
        for day in sorted(set(db) - set(da)):
            diffs["<day only in B>"].append((sid, day, None, None))
        for day in sorted(set(da) & set(db)):
            days_total += 1
            for k in sorted(set(da[day]) | set(db[day])):
                va, vb = da[day].get(k), db[day].get(k)
                if not same(va, vb):
                    diffs[k].append((sid, day, va, vb))
    print(f"{days_total} common slope-days")
    if not diffs:
        print("no differences")
        return 0
    for k, rows in sorted(diffs.items()):
        sids = sorted({r[0] for r in rows})
        print(f"{k}: {len(rows)} slope-days, slopes {', '.join(sids)}")
        for sid, day, va, vb in rows[:5]:
            print(f"    {sid} {day}: A={va!r} B={vb!r}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
