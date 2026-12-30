# Rucksack — European phase: EAWS bulletin archive download and labels per region-day.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements docs/model-testing.md, "European phase method", section 4 (bulletin day, bands).
A round's test season must not be downloaded before its versions are frozen and committed:
--season refuses a season the round marks as test unless --unfreeze-test is given.

  Archive: https://static.avalanche.report/eaws_bulletins/YYYY-MM-DD/YYYY-MM-DD-<provider>.json
    (CAAML v6 JSON). Every day 30 Nov - 30 Apr is downloaded per provider; a missing file is
    recorded as missing.
  Bulletin day: a bulletin labels day D when 09:00 UTC on D falls inside its validTime; with
    several for one region, the latest publicationTime wins. Folders D-1 and D are searched.
    Where a provider splits the day into morning and afternoon bulletins, the one in force at
    14:00 UTC is added, so the day's highest rating counts (method: "morning or afternoon").
    Older problem names are mapped to v6 (wind_drifted_snow -> wind_slab).
  Output: runs/eu/bulletins/labels-<season>.json:
    {region id: {day: {"ratings": [[value, lower, upper, period]], "problems": [[type, lower,
     upper, [aspects], period]], "bulletins": [ids]}}}

Usage:  .venv/Scripts/python trial/eu_bulletins.py --season 2021 [--sample 2022-01-15]
"""

import argparse
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone

from vardousia_trial import ROOT

OUT = os.path.join(ROOT, "runs", "eu", "bulletins")
ARCHIVE = "https://static.avalanche.report/eaws_bulletins/{d}/{d}-{p}.json"
PROVIDERS = ("FR", "SI", "RO", "AD", "ES", "ES-CT", "ES-CT-L", "IT-57", "IT-MeteoMont")
# season -> role in the forward rounds (docs/model-testing.md, section 1); only development
# seasons may be read freely; a test season is opened once, after its round's freeze.
ROLE = {2021: "development", 2022: "test", 2023: "test", 2024: "test", 2025: "gold"}
# Sealed providers (2026-12-31): never read before their opening. Holdout C (the Carpathians) and the
# Alpine comparison (docs/model-testing.md); download() refuses them unless RUCKSACK_UNSEAL names them.
SEALED = ("SK", "PL", "PL-12", "CZ", "AT-02", "AT-03", "AT-04", "AT-05", "AT-06", "AT-07", "AT-08", "CH", "DE-BY",
          "IT-21", "IT-23", "IT-25", "IT-32-BZ", "IT-32-TN", "IT-34", "IT-36")


def download(day: date, provider: str, season: int):
    if provider in SEALED and provider not in os.environ.get("RUCKSACK_UNSEAL", "").split(","):
        raise PermissionError(f"{provider} is sealed (holdout C or the Alpine comparison); see docs/model-testing.md")
    folder = os.path.join(OUT, str(season), day.isoformat())
    path = os.path.join(folder, f"{provider}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    if os.path.exists(path + ".missing"):
        return None
    os.makedirs(folder, exist_ok=True)
    url = ARCHIVE.format(d=day.isoformat(), p=provider)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                data = json.load(resp)
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                open(path + ".missing", "w").close()
                return None
            if attempt == 4:
                raise
            time.sleep(20 * (attempt + 1))
        except (OSError, json.JSONDecodeError, http.client.HTTPException):  # incl. cut-off reads
            if attempt == 4:
                raise
            time.sleep(20 * (attempt + 1))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    time.sleep(0.2)
    return data


def ts(s: str | None) -> datetime | None:
    if not s:
        return None
    t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def bound(e: dict | None, key: str):
    v = (e or {}).get(key)
    return None if v in (None, "") else v


# Older converted bulletins (2021-22) use pre-v6 problem names; mapped to the v6 types.
PROBLEM_NAMES = {"wind_drifted_snow": "wind_slab", "old_snow": "persistent_weak_layers"}
# Morning and afternoon: some providers split the day into two bulletins (00-12 and 12-24 local);
# the method takes the higher of morning and afternoon, so the bulletins in force at both times count.
READ_AT = {"earlier": 9, "later": 14}  # hours UTC


def problem(x: dict) -> list:
    """[type, lower, upper, aspects, period]; v6 keeps elevation and aspects on the problem, the
    older conversions under problem.dangerRating (aspect, elevation)."""
    legacy = x.get("dangerRating") or {}
    elev = x.get("elevation") or legacy.get("elevation")
    aspects = x.get("aspects") or legacy.get("aspect") or legacy.get("aspects") or []
    t = x.get("problemType")
    return [PROBLEM_NAMES.get(t, t), bound(elev, "lowerBound"), bound(elev, "upperBound"), aspects,
            x.get("validTimePeriod", "all_day")]


def labels(season: int) -> dict:
    out: dict = {}
    first, last = date(season, 11, 30), date(season + 1, 4, 30)
    days = [first + timedelta(days=k) for k in range((last - first).days + 1)]
    files = {(d, p): download(d, p, season) for d in days for p in PROVIDERS}
    for d in days[1:]:
        best: dict = {}  # (region, part of day) -> (publication time, bulletin)
        for part, hour in READ_AT.items():
            at = datetime(d.year, d.month, d.day, hour, tzinfo=timezone.utc)
            for folder_day in (d - timedelta(days=1), d):
                for p in PROVIDERS:
                    for b in (files.get((folder_day, p)) or {}).get("bulletins", []):
                        vt = b.get("validTime") or {}
                        t0, t1 = ts(vt.get("startTime")), ts(vt.get("endTime"))
                        if t0 is None or t1 is None or not (t0 <= at < t1):
                            continue
                        pub = ts(b.get("publicationTime")) or t0
                        for r in b.get("regions", []):
                            key = (r.get("regionID"), part)
                            if key[0] and (key not in best or pub > best[key][0]):
                                best[key] = (pub, b)
        for (rid, part), (_pub, b) in best.items():
            entry = out.setdefault(rid, {}).setdefault(d.isoformat(), {"ratings": [], "problems": [],
                                                                       "bulletins": []})
            if b.get("bulletinID") in entry["bulletins"]:
                continue  # one bulletin valid all day: counted once
            entry["bulletins"].append(b.get("bulletinID"))
            for x in b.get("dangerRatings", []):
                entry["ratings"].append([x.get("mainValue"), bound(x.get("elevation"), "lowerBound"),
                                         bound(x.get("elevation"), "upperBound"),
                                         x.get("validTimePeriod") or part])
            for x in b.get("avalancheProblems", []):
                pr = problem(x)
                pr[4] = x.get("validTimePeriod") or part
                entry["problems"].append(pr)
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--sample", help="download one day (YYYY-MM-DD) of every provider and stop")
    ap.add_argument("--unfreeze-test", action="store_true",
                    help="open a test season: only after the round's versions are frozen and committed")
    a = ap.parse_args()
    if ROLE.get(a.season) != "development" and not a.unfreeze_test:
        print(f"season {a.season} is a {ROLE.get(a.season)} season: frozen until its round's freeze")
        return 2
    if a.sample:
        d = date.fromisoformat(a.sample)
        for p in PROVIDERS:
            data = download(d, p, a.season)
            print(p, "missing" if data is None else f"{len(data.get('bulletins', []))} bulletins")
        return 0
    lab = labels(a.season)
    with open(os.path.join(OUT, f"labels-{a.season}.json"), "w", encoding="utf-8") as f:
        json.dump(lab, f)
    n = sum(len(v) for v in lab.values())
    print(f"{len(lab)} regions, {n} region-days labelled")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
