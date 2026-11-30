# Rucksack — run AVAPRO (AWSOME snowpacktools) on the Vardousia SNOWPACK trial (D-35, A-15).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
For every variant and slope, run AVAPRO's weak-layer search and avalanche-problem assignment
on the SNOWPACK output (.pro profiles + .smet time series), using AVAPRO's default thresholds
(avapro_template.ini), and print the problems it assigns for 20–27 Dec 2025.

Problem flags per day (1 = present), from snowpacktools.avapro.post_process_aps:
  nap  = non-persistent slab problem (new snow / wind slab)       napex_sele
  pap  = persistent weak-layer problem                             papex_sele
  dap  = deep persistent problem (an older persistent layer)       dapex_isrel_red
  wap  = wet-snow problem                                          wapex_sele
  "trig" variants = the problem also passes AVAPRO's human-triggering criteria.

Usage:  .venv/Scripts/python trial/vardousia_avapro.py [--variants a,b] [--stations VAR2300N,VAR2300E]
"""

import argparse
import configparser
import contextlib
import glob
import io
import os
import sys

import pandas as pd

from snowpacktools.avapro import find_aps, post_process_aps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN_DIR = os.path.join(ROOT, "runs", "vardousia-2025")
TEMPLATE = os.path.join(ROOT, "vendor", "awsome", "snowpacktools", "snowpacktools", "avapro",
                        "config-files", "avapro_template.ini")
DAYS = pd.date_range("2025-12-20", "2025-12-27", freq="D")


def avapro_config(snp_dir: str, out_dir: str) -> configparser.ConfigParser:
    cfg = configparser.ConfigParser()
    cfg.read(TEMPLATE)
    a = cfg["AVAPRO"]
    a["SNP_DIR"] = snp_dir
    a["OUTPUT_DIR"] = out_dir
    a["DATE_OPERA"] = "2025-12-27"
    a["initilization_type"] = "station"   # simulation started from bare ground, not a profile
    a["season_start"] = "2025-10-02"
    a["season_end"] = "2025-12-28"
    return cfg


def flag(row, col) -> int:
    v = row.get(col)
    try:
        return int(v == 1)
    except (TypeError, ValueError):
        return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", default="")
    ap.add_argument("--stations", default="")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()
    want_v = set(filter(None, args.variants.split(",")))
    want_s = set(filter(None, args.stations.split(",")))

    rows = []
    for variant_dir in sorted(glob.glob(os.path.join(RUN_DIR, "*_*_*"))):
        variant = os.path.basename(variant_dir)
        if want_v and variant not in want_v:
            continue
        out_dir = os.path.join(variant_dir, "output")
        cfg = avapro_config(out_dir, os.path.join(variant_dir, "avapro"))
        for pro in sorted(glob.glob(os.path.join(out_dir, "*.pro"))):
            sid = os.path.splitext(os.path.basename(pro))[0]
            if want_s and sid not in want_s:
                continue
            smet = os.path.join(out_dir, sid + ".smet")
            if not os.path.exists(smet):
                print(f"{variant} {sid}: no time-series .smet (TS_WRITE off?)")
                continue
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    _df_met, df_p, _meta = find_aps.find_aps(cfg, pro, smet)
                    df_p = post_process_aps.assign_aps(df_p, cfg)
            except Exception as e:  # report and continue with the next slope
                print(f"{variant} {sid}: AVAPRO failed: {type(e).__name__}: {e}")
                if args.verbose:
                    print(buf.getvalue())
                continue
            df_p["dy"] = pd.to_datetime(df_p["dy"])
            for d in DAYS:
                sel = df_p[df_p["dy"].dt.normalize() == d]
                if sel.empty:
                    continue
                r = sel.iloc[0].to_dict()
                rows.append({
                    "variant": variant, "station": sid, "day": d.strftime("%m-%d"),
                    "nap": flag(r, "napex_sele"), "pap": flag(r, "papex_sele"),
                    "dap": flag(r, "dapex_isrel_red"), "wap": flag(r, "wapex_sele"),
                    "pap_trig": flag(r, "papex_sele_trigger"), "nap_trig": flag(r, "napex_sele_trigger"),
                })

    if not rows:
        print("no results")
        return 1
    df = pd.DataFrame(rows)

    def label(g):
        out = []
        for _, r in g.iterrows():
            probs = [p for p in ("nap", "pap", "dap", "wap") if r[p]]
            trig = "*" if (r["pap_trig"] or r["nap_trig"]) else ""
            out.append((",".join(probs) or "-") + trig)
        return " | ".join(out)

    print("Problems per day 20–27 Dec (nap new/wind slab, pap persistent, dap deep persistent, "
          "wap wet; * = passes human-triggering criteria)")
    print(" " * 34 + " | ".join(d.strftime("%d") for d in DAYS))
    for (variant, sid), g in df.groupby(["variant", "station"], sort=True):
        print(f"{variant:21s} {sid:11s}  {label(g)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
