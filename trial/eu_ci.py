# Rucksack — European phase: packing and comparing SNOWPACK output run on GitHub Actions.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
GitHub Actions runs only SNOWPACK (eu_drift.py --no-finish); signals, drift surplus and scoring stay on
this PC. Results from two machines may be mixed only if they are identical (user, 2026-12-31: a test run
first), so every profile is identified by a hash of its [DATA] section (the header can name the machine).

  inputs   --season S --regions A B [--points F]   copy the weather caches and points file the runs need
                                                   into ci/eu-input/ (committed, so the runner has them)
  unpack                                           runner: put ci/eu-input/ back under runs/eu/
  pack     --season S --regions A B [--out DIR]    runner: xz the drift profiles, keep done/resets files,
                                                   write manifest.json (profile -> hash of its data)
  compare  DIR --season S --regions A B           here: hash this PC's profiles and compare with DIR

Usage:  .venv/Scripts/python trial/eu_ci.py compare ci-out --season 2025 --regions SI-3
"""

import argparse
import glob
import hashlib
import json
import lzma
import os
import shutil
import sys

import eu_round as er

DRIFT = os.path.join(er.EU, "model-drift")
INPUT = os.path.join(er.ROOT, "ci", "eu-input")


def data_hash(path: str) -> tuple[str, int]:
    """sha256 of the lines after [DATA], and their count; reads .pro or .pro.xz."""
    opener = lzma.open if path.endswith(".xz") else open
    h, n, seen = hashlib.sha256(), 0, False
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        for ln in f:
            if seen:
                h.update(ln.rstrip("\r\n").encode())
                n += 1
            elif ln.startswith("[DATA]"):
                seen = True
    return h.hexdigest(), n


def regions(a) -> list:
    if a.points:
        os.environ["RUCKSACK_EU_POINTS"] = a.points
    return [p for p in er.points(a.season) if p["id"] in a.regions]


def cmd_inputs(a) -> None:
    os.makedirs(os.path.join(INPUT, "cache"), exist_ok=True)
    os.makedirs(os.path.join(INPUT, "regions"), exist_ok=True)
    name = a.points or f"points-{a.season}.json"
    shutil.copy2(os.path.join(er.EU, "regions", name), os.path.join(INPUT, "regions", name))
    n = 0
    for p in regions(a):
        for path in glob.glob(os.path.join(er.EU, "cache", f"{p['id']}_{a.season}_*.json")):
            shutil.copy2(path, os.path.join(INPUT, "cache", os.path.basename(path)))
            n += 1
    print(f"{n} cache files and {name} in {INPUT}")


def cmd_unpack(_a) -> None:
    for sub in ("cache", "regions"):
        dst = os.path.join(er.EU, sub)
        os.makedirs(dst, exist_ok=True)
        for path in glob.glob(os.path.join(INPUT, sub, "*")):
            shutil.copy2(path, os.path.join(dst, os.path.basename(path)))
    print("inputs in place")


def cmd_pack(a) -> None:
    man = {}
    for p in regions(a):
        case = f"{p['id']}-{a.season}"
        for setup_dir in glob.glob(os.path.join(DRIFT, case, "*")):
            name = os.path.basename(setup_dir)
            dst = os.path.join(a.out, case, name)
            os.makedirs(dst, exist_ok=True)
            for pro in glob.glob(os.path.join(setup_dir, "output", "*.pro")):
                rel = f"{case}/{name}/{os.path.basename(pro)}"
                man[rel] = data_hash(pro)
                with open(pro, "rb") as src, lzma.open(os.path.join(dst, os.path.basename(pro) + ".xz"), "wb",
                                                     preset=6) as out:
                    shutil.copyfileobj(src, out)
            for f in glob.glob(os.path.join(setup_dir, "runs", "*", "*")):
                if os.path.basename(f) in ("done", "resets.json", "snowpack.log"):
                    run = os.path.basename(os.path.dirname(f))
                    os.makedirs(os.path.join(dst, "runs", run), exist_ok=True)
                    shutil.copy2(f, os.path.join(dst, "runs", run, os.path.basename(f)))
    with open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, indent=1, sort_keys=True)
    print(f"{len(man)} profiles packed in {a.out}")


def cmd_compare(a) -> int:
    with open(os.path.join(a.dir, "manifest.json"), encoding="utf-8") as f:
        theirs = json.load(f)
    same = diff = missing = 0
    for rel, (h, n) in sorted(theirs.items()):
        case, name, pro = rel.split("/")
        mine = os.path.join(DRIFT, case, name, "output", pro)
        mine = mine if os.path.exists(mine) else mine + ".xz"
        if not os.path.exists(mine):
            print(f"{rel}: not on this PC")
            missing += 1
            continue
        h2, n2 = data_hash(mine)
        if h2 == h:
            same += 1
        else:
            diff += 1
            print(f"{rel}: DIFFERENT ({n} data lines there, {n2} here)")
    print(f"identical {same}, different {diff}, not on this PC {missing}, of {len(theirs)}")
    return 0 if diff == 0 and missing == 0 else 1


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("inputs", "unpack", "pack", "compare"))
    ap.add_argument("dir", nargs="?")
    ap.add_argument("--season", type=int)
    ap.add_argument("--regions", nargs="*", default=[])
    ap.add_argument("--points")
    ap.add_argument("--out", default="ci-out")
    a = ap.parse_args()
    if a.cmd == "compare":
        return cmd_compare(a)
    {"inputs": cmd_inputs, "unpack": cmd_unpack, "pack": cmd_pack}[a.cmd](a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
