# Rucksack — read the SNOWPACK trial output for Vardousia (decision D-35).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
For every variant and slope, print the simulated snow profile on the morning of the accident
(2025-12-25 09:00 UTC) from the top down, and check the pass test of D-35:
  - an ice layer or melt-freeze crust in the old snow,
  - faceted grains (FC, DH, FCxr) next to it,
  - 20-30 cm of new snow on top from 24 Dec.

Grain types use the Swiss code F1F2F3 written by SNOWPACK: first digit 1 PP, 2 DF, 3 RG, 4 FC,
5 DH, 6 SH, 7 MF, 8 IF (ice), 9 FCxr; a melt-freeze crust is 772 (MFcr).

Usage:  .venv/Scripts/python trial/vardousia_report.py [--when 2025-12-25T09:00] [--detail VARIANT/STATION]
"""

import argparse
import glob
import os
import sys
from datetime import datetime

from snowpacktools.snowpro import snowpro

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN_DIR = os.path.join(ROOT, "runs", "vardousia-2025")

NAMES = {1: "PP", 2: "DF", 3: "RG", 4: "FC", 5: "DH", 6: "SH", 7: "MF", 8: "IF", 9: "FCxr"}


def grain_name(code: float) -> str:
    c = int(code)
    if c == 772:
        return "MFcr"
    return NAMES.get(c // 100, str(c))


def is_crust(code: float) -> bool:
    c = int(code)
    return c == 772 or c // 100 == 8


def is_facet(code: float) -> bool:
    return int(code) // 100 in (4, 5, 9)


def profile_at(pro_path: str, when: datetime):
    profs, _ = snowpro.read_pro(pro_path, res="1h")
    if when in profs:
        return profs[when]
    earlier = [t for t in profs if t <= when]
    return profs[max(earlier)] if earlier else None


def layers_top_down(p):
    """Return [(depth_top_cm, thickness_cm, density, grain, hardness, tgrad)] from the surface down."""
    h = p.get("height", [])
    if len(h) == 0:
        return []
    out = []
    n = len(h)
    for i in range(n - 1, -1, -1):
        top = h[i]
        bottom = h[i - 1] if i > 0 else 0.0
        out.append((
            round(h[-1] - top, 1), round(top - bottom, 1),
            round(float(p["density"][i])), grain_name(p["grain type (Swiss Code F1F2F3)"][i]),
            round(float(p["hand hardness"][i]), 1) if "hand hardness" in p else None,
            round(float(p["temperature gradient (K m-1)"][i]), 1) if "temperature gradient (K m-1)" in p else None,
        ))
    return out


def check(p) -> dict:
    """Pass-test ingredients for one profile."""
    h = p.get("height", [])
    if len(h) == 0:
        return {"hs": 0.0, "crust": False, "facets_near_crust": False, "summary": "no snow"}
    codes = p["grain type (Swiss Code F1F2F3)"]
    crust_idx = [i for i, c in enumerate(codes) if is_crust(c)]
    near = any(is_facet(codes[j]) for i in crust_idx for j in (i - 1, i + 1) if 0 <= j < len(codes))
    seq = []
    for c in codes[::-1]:
        g = grain_name(c)
        if not seq or seq[-1] != g:
            seq.append(g)
    return {"hs": round(float(h[-1]), 1), "crust": bool(crust_idx), "facets_near_crust": near,
            "summary": " / ".join(seq)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--when", default="2025-12-25T09:00")
    ap.add_argument("--detail", help="VARIANT/STATION, e.g. icon_eu_iswr_m0.5/VAR2300E")
    args = ap.parse_args()
    when = datetime.fromisoformat(args.when)

    if args.detail:
        variant, sid = args.detail.split("/")
        p = profile_at(os.path.join(RUN_DIR, variant, "output", f"{sid}.pro"), when)
        print(f"{variant} {sid} at {when} (top down): depth_cm thick_cm rho grain hardness tgrad_K/m")
        for row in layers_top_down(p):
            print("  ", *row)
        return 0

    print(f"Profiles at {when} UTC.  HS = snow depth (cm).  crust = ice/MFcr present.  "
          f"facets = FC/DH/FCxr directly next to a crust.")
    for variant_dir in sorted(glob.glob(os.path.join(RUN_DIR, "*_*_*"))):
        variant = os.path.basename(variant_dir)
        for pro in sorted(glob.glob(os.path.join(variant_dir, "output", "*.pro"))):
            sid = os.path.splitext(os.path.basename(pro))[0]
            p = profile_at(pro, when)
            if p is None:
                print(f"{variant:24s} {sid:11s} no profile")
                continue
            c = check(p)
            flag = "PASS-SHAPE" if c["crust"] and c["facets_near_crust"] else ""
            print(f"{variant:24s} {sid:11s} HS={c['hs']:6.1f} crust={str(c['crust']):5s} "
                  f"facets={str(c['facets_near_crust']):5s} {flag:10s} {c['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
