# Rucksack — European phase: which providers, regions and seasons the EAWS archive holds.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Scoping a holdout C (user, 2026-12-31). Reads one mid-January day per season from the EAWS archive
for a list of provider codes and keeps ONLY the region ids each provider covers: no danger level,
problem or text is stored or printed, so nothing about the bulletins' content is seen. The files are
not kept. Output: runs/eu/holdout-c/inventory.json and inventory.md, with each region marked as
already used (in a points file) or never scored.

Usage:  .venv/Scripts/python trial/eu_inventory.py
"""

import glob
import json
import os
import sys
import time
import urllib.error
import urllib.request

from eu_bulletins import ARCHIVE
from vardousia_trial import ROOT

EU = os.path.join(ROOT, "runs", "eu")
OUT = os.path.join(EU, "holdout-c")
PROVIDERS = ("AD", "AT-02", "AT-03", "AT-04", "AT-05", "AT-06", "AT-07", "AT-08", "CH", "CZ", "DE-BY", "ES", "ES-CT",
             "ES-CT-L", "FI", "FR", "GB", "IS", "IT-21", "IT-23", "IT-25", "IT-32-BZ", "IT-32-TN", "IT-34", "IT-36",
             "IT-57", "IT-MeteoMont", "NO", "PL", "PL-12", "RO", "SE", "SI", "SK", "UA")
DAYS = ("2018-01-15", "2019-01-15", "2020-01-15", "2021-01-15", "2022-01-15", "2023-01-15", "2024-01-15",
        "2025-01-15", "2026-01-15")


def regions(day: str, provider: str) -> list | None:
    url = ARCHIVE.format(d=day, p=provider)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                data = json.load(r)
            return sorted({x.get("regionID") for b in data.get("bulletins", []) for x in b.get("regions", [])
                           if x.get("regionID")})
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(10)
        except (OSError, json.JSONDecodeError):
            time.sleep(10)
    return None


def used_regions() -> set:
    out = set()
    for path in glob.glob(os.path.join(EU, "regions", "points-*.json")):
        with open(path, encoding="utf-8") as f:
            out |= {p["id"] for p in json.load(f)["points"]}
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    os.makedirs(OUT, exist_ok=True)
    inv = {}
    for p in PROVIDERS:
        for d in DAYS:
            r = regions(d, p)
            if r is not None:
                inv.setdefault(p, {})[d] = r
            time.sleep(0.3)
        print(p, {d: len(v) for d, v in inv.get(p, {}).items()} or "not in the archive", flush=True)
    used = used_regions()
    with open(os.path.join(OUT, "inventory.json"), "w", encoding="utf-8") as f:
        json.dump({"used": sorted(used), "providers": inv}, f, indent=1)
    lines = ["# EAWS archive inventory (region ids only; no bulletin content read)", "",
             "One day per season (15 January). Regions: count in the archive / of them never scored by us.", "",
             "| Provider | " + " | ".join(d[:4] + "-" + str(int(d[2:4]) + 1 if False else "") for d in DAYS) + " |",
             "|---|" + "---|" * len(DAYS)]
    lines[4] = "| Provider | " + " | ".join(f"{int(d[:4]) - 1}-{d[2:4]}" for d in DAYS) + " |"
    for p, by in inv.items():
        cells = []
        for d in DAYS:
            r = by.get(d)
            cells.append("-" if r is None else f"{len(r)} / {sum(x not in used for x in r)}")
        lines.append(f"| {p} | " + " | ".join(cells) + " |")
    with open(os.path.join(OUT, "inventory.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
