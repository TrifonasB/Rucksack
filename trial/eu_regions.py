# Rucksack — European phase: comparison regions and one model point per micro-region.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
Implements the harness rules of docs/model-testing.md, "European phase method", section 4
(fixed 2026-12-10, before any bulletin was read). Reads no bulletin.

  Regions: EAWS micro-regions of the Greece-like providers, as valid on 1 Jan of the season:
    FR-64 ... FR-74 (Pyrenees) and FR-40, FR-41 (Corsica); every micro-region of SI, RO, AD, ES,
    ES-CT and ES-CT-L; IT-57 and IT-MeteoMont micro-regions whose centre is south of 44.5 N and
    east of 8.5 E (Apennines and islands).
  Point: the highest terrain inside the region, sampled on a ~4 km grid with Open-Meteo's
    elevation API (Copernicus 90 m). Region left out if the highest sample is below 2,000 m.
    Slopes at 2,000 m, and at 2,300 m where the highest sample reaches 2,300 m.

Usage:  .venv/Scripts/python trial/eu_regions.py --season 2021
Output: runs/eu/regions/points-<season>.json (and the downloaded region files and elevation
        samples, cached under runs/eu/regions/).
"""

import argparse
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import date

from shapely.geometry import Point, shape

from vardousia_trial import ROOT

OUT = os.path.join(ROOT, "runs", "eu", "regions")
REGIONS_URL = "https://gitlab.com/eaws/eaws-regions/-/raw/master/public/micro-regions/{p}_micro-regions.geojson.json"
ELEV_API = "https://api.open-meteo.com/v1/elevation"
PROVIDERS = ("FR", "SI", "RO", "AD", "ES", "ES-CT", "ES-CT-L", "IT-57", "IT-MeteoMont")
FR_KEEP = {f"FR-{n}" for n in range(64, 75)} | {"FR-40", "FR-41"}
IT_MAX_LAT, IT_MIN_LON = 44.5, 8.5
GRID_KM, MIN_Z, HIGH_Z = 4.0, 2000, 2300  # 4 km: the elevation API's free daily limit (2026-12-10)


def get_json(url: str, cache: str):
    if os.path.exists(cache):
        with open(cache, encoding="utf-8") as f:
            return json.load(f)
    for attempt in range(6):
        try:
            with urllib.request.urlopen(url, timeout=120) as resp:
                data = json.load(resp)
            break
        except OSError:  # includes HTTP 429 (rate limit): wait past the minute window
            if attempt == 5:
                raise
            time.sleep(65 * (attempt + 1))
    tmp = cache + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, cache)
    return data


def valid_on(props: dict, day: str) -> bool:
    start, end = props.get("start_date"), props.get("end_date")
    return (not start or start[:10] <= day) and (not end or end[:10] > day)


def keep(provider: str, rid: str, geom) -> bool:
    if provider == "FR":
        return rid in FR_KEEP
    if provider.startswith("IT"):
        c = geom.centroid
        return c.y < IT_MAX_LAT and c.x > IT_MIN_LON
    return True


def regions(season: int) -> list[tuple[str, str, object]]:
    day = f"{season + 1}-01-01"
    out = []
    for p in PROVIDERS:
        data = get_json(REGIONS_URL.format(p=p), os.path.join(OUT, f"{p}_micro-regions.geojson.json"))
        for feat in data["features"]:
            props = feat.get("properties") or {}
            rid = props.get("id")
            if not rid or feat.get("geometry") is None or not valid_on(props, day):
                continue
            geom = shape(feat["geometry"])
            if keep(p, rid, geom):
                out.append((p, rid, geom))
    return out


def grid(geom) -> list[tuple[float, float]]:
    minx, miny, maxx, maxy = geom.bounds
    dlat = GRID_KM / 111.0
    dlon = GRID_KM / (111.0 * math.cos(math.radians((miny + maxy) / 2)))
    pts = []
    y = miny + dlat / 2
    while y < maxy:
        x = minx + dlon / 2
        while x < maxx:
            if geom.contains(Point(x, y)):
                pts.append((round(y, 4), round(x, 4)))
            x += dlon
        y += dlat
    if not pts:  # a region smaller than the grid: its representative point
        c = geom.representative_point()
        pts = [(round(c.y, 4), round(c.x, 4))]
    return pts


def elevations(rid: str, pts: list) -> list[float]:
    cache = os.path.join(OUT, "elev", f"{rid}-{GRID_KM:g}km.json")
    if os.path.exists(cache):
        with open(cache, encoding="utf-8") as f:
            return json.load(f)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    z = []
    for i in range(0, len(pts), 100):
        chunk = pts[i:i + 100]
        q = urllib.parse.urlencode({"latitude": ",".join(str(a) for a, _b in chunk),
                                    "longitude": ",".join(str(b) for _a, b in chunk)})
        data = get_json(f"{ELEV_API}?{q}", cache + f".part{i}")
        z += data["elevation"]
        os.remove(cache + f".part{i}")
        time.sleep(13)  # each coordinate counts toward the free limit (600 a minute): 100 per request
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(z, f)
    return z


def holdout(season: int) -> int:
    with open(os.path.join(OUT, f"points-{season}.json"), encoding="utf-8") as f:
        left = json.load(f)["left_out"]
    geoms = {rid: (prov, geom) for prov, rid, geom in regions(season)}
    points = []
    for r in sorted(left, key=lambda q: q["id"]):
        top = r["max_z"]
        if top is None or not 1800 <= top < MIN_Z:
            continue
        pts = grid(geoms[r["id"]][1])
        z = elevations(r["id"], pts)  # cached by the main run
        k = max(range(len(z)), key=lambda i: z[i] if z[i] is not None else -1e9)
        band = int(top // 100 * 100)
        points.append({"id": r["id"], "provider": r["provider"], "lat": pts[k][0], "lon": pts[k][1],
                       "max_z": round(top), "elevations": [band], "samples": len(pts)})
        print(f"{r['id']:24s} top {top:6.0f} m, band {band} m", flush=True)
    out = {"season": season, "valid_on": f"{season + 1}-01-01", "made": date.today().isoformat(),
           "holdout": "B, docs/model-testing.md (fixed 2026-12-30)", "points": points, "left_out": []}
    with open(os.path.join(OUT, f"points-{season}-holdout.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"\n{len(points)} holdout regions")
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, required=True)
    ap.add_argument("--holdout", action="store_true",
                    help="holdout B (docs/model-testing.md, fixed 2026-12-30): from points-<season>.json, the "
                         "regions left out whose highest sample is 1,800-1,999 m, one band rounded down to 100 m, "
                         "written to points-<season>-holdout.json")
    a = ap.parse_args()
    if a.holdout:
        return holdout(a.season)
    os.makedirs(OUT, exist_ok=True)
    points, left_out = [], []
    for provider, rid, geom in regions(a.season):
        pts = grid(geom)
        z = elevations(rid, pts)
        k = max(range(len(z)), key=lambda i: z[i] if z[i] is not None else -1e9)
        top = z[k]
        if top is None or top < MIN_Z:
            left_out.append({"id": rid, "provider": provider, "max_z": top})
            continue
        points.append({"id": rid, "provider": provider, "lat": pts[k][0], "lon": pts[k][1], "max_z": round(top),
                       "elevations": [MIN_Z, HIGH_Z] if top >= HIGH_Z else [MIN_Z], "samples": len(pts)})
        print(f"{rid:24s} {provider:13s} top {top:6.0f} m at {pts[k][0]:.3f},{pts[k][1]:.3f} ({len(pts)} samples)",
              flush=True)
    out = {"season": a.season, "valid_on": f"{a.season + 1}-01-01", "made": date.today().isoformat(),
           "points": points, "left_out": left_out}
    with open(os.path.join(OUT, f"points-{a.season}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    by = {}
    for p in points:
        by[p["provider"]] = by.get(p["provider"], 0) + 1
    print(f"\n{len(points)} regions kept, {len(left_out)} left out (< {MIN_Z} m). Per provider: {by}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
