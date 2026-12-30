# Rucksack — European phase: wind slab read from the French bulletins' text.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "French wind-slab labels" (fixed 2026-12-31, before any label is
read into a score). Météo-France's archived bulletins have no structured problems; wind slab is read
from avalancheActivity.comment by a fixed word list; aspects are the bulletin's avalanche-prone
aspects (all problems). Output: runs/eu/bulletins/labels-fr-ws-<season>.json
  {region id: {day: {"wind_slab": bool, "aspects": [...], "words": [...]}}}
and, with --sample, runs/eu/fr-windslab-sample.md: 30 region-days with a match and 30 without (seed 1),
with the comment, for the hand check.

Usage:  .venv/Scripts/python trial/eu_fr_windslab.py --season 2024 2025 [--sample]
"""

import argparse
import json
import os
import random
import re
import sys
import unicodedata
from datetime import date, datetime, timedelta, timezone

from eu_bulletins import OUT, ts

WORDS = {"plaque a vent": r"plaques? a vent", "neige ventee": r"neiges? ventees?", "sous le vent": r"sous le vent",
         "a l'abri du vent": r"a l.abri du vent", "accumulation": r"accumulations?", "congere": r"congeres?",
         "transport": r"transport", "soufflee": r"souffle(e|es|s)?\b"}


# v2 (fixed after v1 failed its hand check, before v2's sample): "plaque(s)" and a wind word in one sentence
WIND_V2 = r"\bvent\b|\bventee?s?\b|foehn|souffl|transport|accumul|congeres?|chasse-neige"
VERSION = "v1"


def words_v2(f: str) -> list:
    out = []
    for s in re.split(r"[.!?\n;:]+", f):
        if re.search(r"\bplaques?\b", s):
            out += [m.group(0) for m in re.finditer(WIND_V2, s)]
    return sorted(set(out))


def fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def read(day: date, season: int):
    path = os.path.join(OUT, str(season), day.isoformat(), "FR.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("bulletins", [])


def labels(season: int) -> tuple[dict, dict]:
    out, text = {}, {}
    first, last = date(season, 12, 1), date(season + 1, 4, 30)
    for k in range((last - first).days + 1):
        d = first + timedelta(days=k)
        at = datetime(d.year, d.month, d.day, 9, tzinfo=timezone.utc)
        best = {}
        for b in read(d - timedelta(days=1), season) + read(d, season):
            vt = b.get("validTime") or {}
            t0, t1 = ts(vt.get("startTime")), ts(vt.get("endTime"))
            if t0 is None or t1 is None or not (t0 <= at < t1):
                continue
            pub = ts(b.get("publicationTime")) or t0
            for r in b.get("regions", []):
                rid = r.get("regionID")
                if rid and (rid not in best or pub > best[rid][0]):
                    best[rid] = (pub, b)
        for rid, (_p, b) in best.items():
            comment = (b.get("avalancheActivity") or {}).get("comment") or ""
            f = fold(comment)
            words = words_v2(f) if VERSION == "v2" else [w for w, rx in WORDS.items() if re.search(rx, f)]
            asp = (((b.get("customData") or {}).get("MeteoFrance") or {}).get("avalancheProneLocation") or {}).get("aspects") or []
            out.setdefault(rid, {})[d.isoformat()] = {"wind_slab": bool(words), "aspects": asp, "words": words}
            text[(rid, d.isoformat())] = comment
    return out, text


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, nargs="+", default=[2024, 2025])
    ap.add_argument("--sample", action="store_true")
    ap.add_argument("--version", choices=("v1", "v2"), default="v2")
    a = ap.parse_args()
    global VERSION
    VERSION = a.version
    seed = 1 if VERSION == "v1" else 2
    texts = {}
    for s in a.season:
        lab, text = labels(s)
        with open(os.path.join(OUT, f"labels-fr-ws-{s}.json"), "w", encoding="utf-8") as f:
            json.dump(lab, f)
        n = sum(len(v) for v in lab.values())
        ws = sum(e["wind_slab"] for v in lab.values() for e in v.values())
        print(f"{s}-{(s + 1) % 100:02d}: {len(lab)} regions, {n} region-days, wind slab on {ws} ({100 * ws / max(1, n):.0f} %)")
        texts.update({(s, *k): (v, lab[k[0]][k[1]]) for k, v in text.items()})
    if a.sample:
        read_before = set()
        if seed == 2:  # exclude the region-days read in v1's sample (seed 1, drawn from v1's split)
            old = {}
            for s in a.season:
                VERSION = "v1"
                lab1, _t = labels(s)
                old.update({(s, r, d): e["wind_slab"] for r, v in lab1.items() for d, e in v.items()})
            VERSION = "v2"
            r1 = random.Random(1)
            y1 = sorted(k for k, w in old.items() if w)
            n1 = sorted(k for k, w in old.items() if not w)
            read_before = set(r1.sample(y1, 30)) | set(r1.sample(n1, 30))
        rng = random.Random(seed)
        yes = sorted(k for k, (_t, e) in texts.items() if e["wind_slab"] and k not in read_before)
        no = sorted(k for k, (_t, e) in texts.items() if not e["wind_slab"] and k not in read_before)
        lines = [f"# French wind-slab labels {VERSION}: hand-check sample (seed {seed})", ""]
        for title, keys in (("With a match", rng.sample(yes, 30)), ("Without a match", rng.sample(no, 30))):
            lines += [f"## {title}", ""]
            for k, key in enumerate(keys, 1):
                t, e = texts[key]
                lines.append(f"{k}. **{key[1]} {key[2]}** words {e['words']} aspects {e['aspects']}: "
                             + " ".join(t.split())[:900])
            lines.append("")
        name = "fr-windslab-sample.md" if VERSION == "v1" else "fr-windslab-sample-v2.md"
        with open(os.path.join(OUT, "..", name), "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
