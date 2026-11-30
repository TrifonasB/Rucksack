# Rucksack — Swiss layer-instability model (punstable) on the Vardousia trial (D-37, A-22, A-23).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
For every variant and slope, compute Punstable (Mayer et al. 2022; AWSOME `punstable`) for each
simulated layer on the accident morning, and flag persistent weak layers the way AWSOME's `pwl`
does with the punstable method: persistent grain type (SH, DH, FC, FCxr) AND punstable >= 0.77,
searched through the whole profile (candidate rule A-22), not only at the old snow surface.

Usage:  .venv/Scripts/python trial/vardousia_punstable.py [--when 2025-12-25T09:00] [--detail VARIANT/STATION]
"""

import argparse
import glob
import os
import sys
from datetime import datetime

import numpy as np
from punstable import feature_matrix, predict
from snowpacktools.snowpro import snowpro

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN_DIR = os.path.join(ROOT, "runs", "vardousia-2025")
THRESHOLD = 0.77  # Mayer et al. 2022 / AWSOME pwl default
PERSISTENT = {4, 5, 6, 9}  # FC, DH, SH, FCxr (first digit of the Swiss grain code)
NAMES = {1: "PP", 2: "DF", 3: "RG", 4: "FC", 5: "DH", 6: "SH", 7: "MF", 8: "IF", 9: "FCxr"}

KEYS = {
    "height": "height", "density": "density", "grain_size": "grain size (mm)",
    "grain_type": "grain type (Swiss Code F1F2F3)", "shear": "snow shear strength (kPa)",
    "vdr": "viscous deformation rate", "sph": "sphericity (1)",
}


def gname(code) -> str:
    c = int(code)
    return "MFcr" if c == 772 else NAMES.get(c // 100, str(c))


def profile_at(pro_path, when):
    profs, _m, _h = snowpro.read_pro(pro_path, res="1h")
    if when in profs:
        return profs[when]
    earlier = [t for t in profs if t <= when]
    return profs[max(earlier)] if earlier else None


def score(p):
    """Return (heights_top_cm, grain_codes, punstable) bottom-to-top, or None if no snow/missing vars."""
    if p is None or len(p.get("height", [])) == 0:
        return None
    missing = [k for k, v in KEYS.items() if v not in p]
    if missing:
        raise KeyError(f"profile lacks {missing}")
    arr = {k: np.asarray(p[v], dtype=float)[None, :] for k, v in KEYS.items()}
    feats = feature_matrix(arr["height"], arr["density"], arr["grain_size"], arr["grain_type"],
                           arr["shear"], arr["vdr"], arr["sph"])
    pu = predict(feats)
    return arr["height"][0], arr["grain_type"][0], pu


def weak_layers(h, g, pu):
    """Persistent grain + punstable >= threshold; returns list of (depth_cm, grain, punstable)."""
    top = h[-1]
    out = []
    for i in range(len(h) - 1, -1, -1):
        if int(g[i]) // 100 in PERSISTENT and np.isfinite(pu[i]) and pu[i] >= THRESHOLD:
            out.append((round(top - h[i], 1), gname(g[i]), round(float(pu[i]), 2)))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--when", default="2025-12-25T09:00")
    ap.add_argument("--detail")
    args = ap.parse_args()
    when = datetime.fromisoformat(args.when)

    if args.detail:
        variant, sid = args.detail.split("/")
        s = score(profile_at(os.path.join(RUN_DIR, variant, "output", f"{sid}.pro"), when))
        if s is None:
            print("no snow")
            return 0
        h, g, pu = s
        print(f"{variant} {sid} at {when}: depth_cm grain punstable (top down)")
        for i in range(len(h) - 1, -1, -1):
            mark = "  <-- weak" if int(g[i]) // 100 in PERSISTENT and pu[i] >= THRESHOLD else ""
            print(f"   {h[-1] - h[i]:5.1f} {gname(g[i]):5s} {pu[i]:.2f}{mark}")
        return 0

    print(f"Persistent weak layers at {when} UTC: persistent grain AND punstable >= {THRESHOLD}, "
          f"whole profile. Listed as depth(cm):grain:punstable, top first.")
    for variant_dir in sorted(glob.glob(os.path.join(RUN_DIR, "*_*_*"))):
        variant = os.path.basename(variant_dir)
        for pro in sorted(glob.glob(os.path.join(variant_dir, "output", "*.pro"))):
            sid = os.path.splitext(os.path.basename(pro))[0]
            s = score(profile_at(pro, when))
            if s is None:
                print(f"{variant:21s} {sid:11s} no snow")
                continue
            h, g, pu = s
            wl = weak_layers(h, g, pu)
            best = np.nanmax(pu) if np.isfinite(pu).any() else float("nan")
            shown = ", ".join(f"{d}:{gr}:{p}" for d, gr, p in wl[:4])
            print(f"{variant:21s} {sid:11s} max={best:.2f} PWL={'YES' if wl else 'no ':3s} {shown}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
