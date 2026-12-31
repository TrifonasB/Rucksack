# Rucksack — European phase: packing, comparing and planning model runs on GitHub Actions.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
GitHub Actions runs the model; results from two machines may be mixed only if they are identical
(user, 2026-12-31: a test run first). Every profile is identified by a hash of its [DATA] section (the
header can name the machine); signals.json files are compared as data.

Two kinds of run:  drift     trial/eu_drift.py --no-finish   -> runs/eu/model-drift
                   perslope  trial/eu_round.py --per-slope   -> runs/eu/model-perslope (AVAPRO rerun:
                             SNOWPACK, signals with AVAPRO's flags, archived profiles; all on the runner)

  inputs   --season S --regions A B [--points F]   copy those regions' weather caches and points file into
                                                   ci/eu-input/ (committed; small jobs)
  data     --dest DIR                              copy the whole weather cache and the points files into
                                                   DIR (the eu-data branch; big jobs)
  unpack   [--src DIR]                             runner: put the inputs under runs/eu/ (default ci/eu-input)
  pack     --kind K --season S --regions A B       runner: collect the results, write manifest.json
  compare  DIR --kind K                            here: compare DIR's results with this PC's
  plan     --kind K --seasons S.. --jobs N         here: regions not yet done here, split into N jobs (JSON);
                                                   drift: the setups in RUCKSACK_DRIFT_SETUPS
  merge    DIR --kind K                            here: move downloaded results in (never over finished ones)

Usage:  .venv/Scripts/python trial/eu_ci.py compare ci-out --kind perslope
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

ROOTS = {"drift": os.path.join(er.EU, "model-drift"), "perslope": os.path.join(er.EU, "model-perslope")}
INPUT = os.path.join(er.ROOT, "ci", "eu-input")


def data_hash(path: str) -> tuple[str, int]:
    """sha256 of the lines after [DATA], and their count; reads .pro, .smet or their .xz."""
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
    return [p for p in er.points(a.season) if not a.regions or p["id"] in a.regions]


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


def cmd_data(a) -> None:
    n = 0
    for sub, pattern in (("cache", "*.json"), ("regions", "points-*.json")):
        os.makedirs(os.path.join(a.dest, sub), exist_ok=True)
        for path in glob.glob(os.path.join(er.EU, sub, pattern)):
            shutil.copy2(path, os.path.join(a.dest, sub, os.path.basename(path)))
            n += 1
    print(f"{n} files in {a.dest}")


def cmd_unpack(a) -> None:
    src = a.src or INPUT
    n = 0
    for sub in ("cache", "regions"):
        dst = os.path.join(er.EU, sub)
        os.makedirs(dst, exist_ok=True)
        for path in glob.glob(os.path.join(src, sub, "*")):
            shutil.copy2(path, os.path.join(dst, os.path.basename(path)))
            n += 1
    print(f"{n} input files in place")


def cmd_pack(a) -> None:
    root, man = ROOTS[a.kind], {}
    for p in regions(a):
        case = f"{p['id']}-{a.season}"
        for setup_dir in glob.glob(os.path.join(root, case, "*")):
            name = os.path.basename(setup_dir)
            dst = os.path.join(a.out, case, name)
            os.makedirs(os.path.join(dst, "output"), exist_ok=True)
            if os.path.exists(os.path.join(setup_dir, "done")):
                shutil.copy2(os.path.join(setup_dir, "done"), os.path.join(dst, "done"))
            for f in glob.glob(os.path.join(setup_dir, "output", "*")):
                base = os.path.basename(f)
                rel = f"{case}/{name}/{base}"
                if base.endswith(".pro") or base.endswith(".smet"):  # drift: raw profiles, xz them here
                    man[rel + ".xz"] = data_hash(f)
                    with open(f, "rb") as src, lzma.open(os.path.join(dst, "output", base + ".xz"), "wb",
                                                       preset=6) as out:
                        shutil.copyfileobj(src, out)
                elif base.endswith(".pro.xz") or base.endswith(".smet.xz"):  # perslope: archived already
                    man[rel] = data_hash(f)
                    shutil.copy2(f, os.path.join(dst, "output", base))
                elif base in ("signals.json", "drift.json") or (base.startswith("snowpack") and base.endswith(".log")):
                    shutil.copy2(f, os.path.join(dst, "output", base))
            for f in glob.glob(os.path.join(setup_dir, "runs", "*", "*")):  # drift runner's logs
                if os.path.basename(f) in ("done", "resets.json", "snowpack.log"):
                    run = os.path.basename(os.path.dirname(f))
                    os.makedirs(os.path.join(dst, "runs", run), exist_ok=True)
                    shutil.copy2(f, os.path.join(dst, "runs", run, os.path.basename(f)))
    with open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, indent=1, sort_keys=True)
    print(f"{len(man)} profiles packed in {a.out}")


def local_file(root: str, rel: str) -> str | None:
    case, name, base = rel.split("/")
    path = os.path.join(root, case, name, "output", base)
    if os.path.exists(path):
        return path
    raw = path[:-3] if path.endswith(".xz") else path
    return raw if os.path.exists(raw) else None


def cmd_compare(a) -> int:
    root = ROOTS[a.kind]
    with open(os.path.join(a.dir, "manifest.json"), encoding="utf-8") as f:
        theirs = json.load(f)
    same = diff = missing = 0
    for rel, (h, n) in sorted(theirs.items()):
        mine = local_file(root, rel)
        if mine is None:
            print(f"{rel}: not on this PC")
            missing += 1
            continue
        h2, n2 = data_hash(mine)
        if h2 == h:
            same += 1
        else:
            diff += 1
            print(f"{rel}: DIFFERENT ({n} data lines there, {n2} here)")
    print(f"profiles: identical {same}, different {diff}, not on this PC {missing}, of {len(theirs)}")
    s_same = s_diff = 0
    for path in glob.glob(os.path.join(a.dir, "*", "*", "output", "signals.json")):
        case, name = path.replace("\\", "/").split("/")[-4:-2]
        mine = os.path.join(root, case, name, "output", "signals.json")
        if not os.path.exists(mine):
            continue
        with open(path, encoding="utf-8") as f1, open(mine, encoding="utf-8") as f2:
            x, y = json.load(f1), json.load(f2)
        if same_json(x, y):
            s_same += 1
        else:
            s_diff += 1
            keys = sorted({k for sid in set(x) | set(y) for d in set(x.get(sid, {})) | set(y.get(sid, {}))
                           for k in set((x.get(sid, {}).get(d) or {})) | set((y.get(sid, {}).get(d) or {}))
                           if not same_json((x.get(sid, {}).get(d) or {}).get(k), (y.get(sid, {}).get(d) or {}).get(k))})
            print(f"{case}/{name}/signals.json: DIFFERENT in {', '.join(keys[:12])}")
    if s_same or s_diff:
        print(f"signals: identical {s_same}, different {s_diff}")
    return 0 if diff == 0 and missing == 0 and s_diff == 0 else 1


def cmd_diff(a) -> None:
    """The first differing data lines of one profile (DIR's copy against this PC's), and how many differ."""
    root = ROOTS[a.kind]
    theirs = os.path.join(a.dir, *a.file.split("/")[:2], "output", a.file.split("/")[2])
    mine = local_file(root, a.file)

    def data(path):
        opener = lzma.open if path.endswith(".xz") else open
        with opener(path, "rt", encoding="utf-8", errors="replace") as f:
            seen = False
            for ln in f:
                if seen:
                    yield ln.rstrip("\r\n")
                elif ln.startswith("[DATA]"):
                    seen = True

    n = shown = 0
    for k, (x, y) in enumerate(zip(data(theirs), data(mine))):
        if x != y:
            n += 1
            if shown < a.show:
                shown += 1
                xs, ys = x.split(","), y.split(",")
                cols = [j for j in range(min(len(xs), len(ys))) if xs[j] != ys[j]]
                print(f"line {k}: code {xs[0]}; {len(cols)} of {len(xs)} values differ; first: "
                      + "; ".join(f"{xs[j]} vs {ys[j]}" for j in cols[:4]))
    print(f"{n} data lines differ")


# GitHub runs 20 jobs at once for the whole account: our model runs use at most 15, and 5 stay free for
# deployments and other workflows (user, 2026-12-31: "Use 15/5 slots").
OUR_SLOTS = 15


def same_json(x, y) -> bool:
    """Equal as written to the file: a missing value (NaN) equals a missing value, which == says it doesn't."""
    return json.dumps(x, sort_keys=True) == json.dumps(y, sort_keys=True)


def cmd_sigdiff(a) -> None:
    """Per signal key: slope-days that differ between DIR's signals.json files and this PC's, with examples."""
    root = ROOTS[a.kind]
    for path in sorted(glob.glob(os.path.join(a.dir, "*", "*", "output", "signals.json"))):
        case, name = path.replace("\\", "/").split("/")[-4:-2]
        with open(path, encoding="utf-8") as f1, open(os.path.join(root, case, name, "output", "signals.json"),
                                                      encoding="utf-8") as f2:
            x, y = json.load(f1), json.load(f2)
        n_days, per_key, ex = 0, {}, {}
        for sid in sorted(set(x) | set(y)):
            for d in sorted(set(x.get(sid, {})) | set(y.get(sid, {}))):
                n_days += 1
                xd, yd = x.get(sid, {}).get(d) or {}, y.get(sid, {}).get(d) or {}
                for k in set(xd) | set(yd):
                    if not same_json(xd.get(k), yd.get(k)):
                        per_key[k] = per_key.get(k, 0) + 1
                        ex.setdefault(k, []).append(f"{sid} {d}: {xd.get(k)!r} vs {yd.get(k)!r}")
        print(f"{case}/{name}: {n_days} slope-days")
        for k, n in sorted(per_key.items()):
            print(f"  {k}: {n} slope-days differ; e.g. " + " | ".join(ex[k][:a.show]))


def setup_names(kind: str, season: int) -> list:
    if kind == "drift":  # the drift runner's setups (RUCKSACK_DRIFT_SETUPS; the full round: ECMWF only)
        import eu_drift as ed
        return [v[0] for v in ed.setups(season)]
    return [v[0] for v in er.variants(season)]


def done_here(root: str, case: str, season: int, kind: str = "perslope") -> bool:
    names = setup_names(kind, season)
    return all(os.path.exists(os.path.join(root, case, n, "done")) and
               os.path.exists(os.path.join(root, case, n, "output", "signals.json")) for n in names)


def cmd_plan(a) -> None:
    """Jobs as "<season> <id> <id> ..." strings: region-seasons not done here, heaviest first, spread so each
    job gets about the same number of slope runs (bands x setups); plus a control job (user, 2026-12-31: one
    region finished here in every batch, whose signals must come out identical, or the batch isn't used)."""
    root, todo = ROOTS[a.kind], []
    runs_per_band = 2 if a.kind == "drift" else 1  # drift: two runs per band (the two slope rotations)
    for s in a.seasons:
        a.season = s
        for p in regions(a):
            if not done_here(root, f"{p['id']}-{s}", s, a.kind):
                todo.append((len(p["elevations"]) * len(setup_names(a.kind, s)) * runs_per_band, s, p["id"]))
    todo.sort(reverse=True)
    # One season per job (eu_round runs one season at a time), so each season gets its share of the jobs
    # by work, and within a season the regions are spread so every job's 4 cores stay busy.
    total = sum(w for w, *_ in todo) or 1
    out = []
    for s in sorted({s for _w, s, _r in todo}):
        items = [(w, rid) for w, ss, rid in todo if ss == s]
        n = max(1, min(len(items), round(a.jobs * sum(w for w, _ in items) / total)))
        load, ids = [0] * n, [[] for _ in range(n)]
        for w, rid in items:
            k = load.index(min(load))
            load[k] += w
            ids[k].append(rid)
        tag = f"{s}@{a.points}" if a.points else f"{s}"  # "<season>@<points file>" for another points file
        out += [f"{tag} " + " ".join(x) for x in ids]
    if a.control:
        out.append(a.control.replace(":", " "))
    if a.gh:  # the input object for `gh workflow run eu-perslope.yml (or eu-drift.yml) --json < FILE`
        with open(a.gh, "w", encoding="utf-8") as f:
            json.dump({"jobs": json.dumps(out), "workers": "4", "label": a.label,
                       "max_parallel": str(max(1, min(len(out), OUR_SLOTS - a.busy)))}, f)
    print(json.dumps(out))
    print(f"{len(todo)} region-seasons in {len(out)} jobs (control: {a.control or 'none'})", file=sys.stderr)


def cmd_merge(a) -> None:
    root, moved, kept = ROOTS[a.kind], 0, 0
    for setup_dir in glob.glob(os.path.join(a.dir, "*", "*")):
        if not os.path.isdir(setup_dir):
            continue
        case, name = setup_dir.replace("\\", "/").split("/")[-2:]
        dst = os.path.join(root, case, name)
        if os.path.exists(os.path.join(dst, "done")) and os.path.exists(os.path.join(dst, "output", "signals.json")):
            kept += 1
            continue  # finished here already: never overwritten
        shutil.rmtree(dst, ignore_errors=True)  # a half-finished local attempt
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(setup_dir, dst)
        moved += 1
    print(f"merged {moved} region-setups into {root}; {kept} already finished here, left as they were")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("inputs", "data", "unpack", "pack", "compare", "plan", "merge", "diff", "sigdiff"))
    ap.add_argument("dir", nargs="?")
    ap.add_argument("file", nargs="?", help="diff: case/setup/file, as compare prints it")
    ap.add_argument("--show", type=int, default=8)
    ap.add_argument("--kind", choices=tuple(ROOTS), default="drift")
    ap.add_argument("--season", type=int)
    ap.add_argument("--regions", nargs="*", default=[])
    ap.add_argument("--points")
    ap.add_argument("--out", default="ci-out")
    ap.add_argument("--dest")
    ap.add_argument("--src")
    ap.add_argument("--jobs", type=int, default=20)
    ap.add_argument("--seasons", type=int, nargs="*", default=[])
    ap.add_argument("--gh", help="plan: also write the workflow's input object to this file")
    ap.add_argument("--label", default="perslope")
    ap.add_argument("--busy", type=int, default=0,
                    help="plan: our cloud jobs already running in other runs; OUR_SLOTS minus these")
    ap.add_argument("--control", help="plan: a region-season finished here, as SEASON:ID (e.g. 2021:RO-1)")
    a = ap.parse_args()
    if a.cmd == "compare":
        return cmd_compare(a)
    {"inputs": cmd_inputs, "data": cmd_data, "unpack": cmd_unpack, "pack": cmd_pack, "plan": cmd_plan,
     "merge": cmd_merge, "diff": cmd_diff, "sigdiff": cmd_sigdiff}[a.cmd](a)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
