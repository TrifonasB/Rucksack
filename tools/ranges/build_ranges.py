# Rucksack — draw outlines of the mountain ranges (D-09 and the map's extra ranges) from the Copernicus GLO-30 elevation model (O-28).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
For each range: the connected area above THRESHOLD_M around its summit, at about 150 m resolution.
Ground that joins neighbouring ranges above the threshold goes to the nearest seed; nothing farther
than MAX_RADIUS_KM from the seed. Elevation: Mapterhorn Terrarium tiles (Copernicus GLO-30 for Greece).

Writes app/public/ranges.geojson. The outlines are a first draft for the author to correct.

Usage:  .venv/Scripts/python tools/ranges/build_ranges.py
"""

import io
import json
import math
import os
import sys
import urllib.request

import numpy as np
import contourpy
from PIL import Image
from scipy import ndimage
from shapely.geometry import Polygon, mapping
from shapely.ops import polylabel, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "app", "public", "ranges.geojson")
CACHE = os.path.join(ROOT, "runs", "ranges-cache")
DEM_URL = "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp"
Z = 9                 # 512 px tiles: ~150 m pixels at Greek latitudes
THRESHOLD_M = 1200    # O-28
MAX_RADIUS_KM = 25
SIMPLIFY_DEG = 0.002  # ~200 m
USER_AGENT = "Rucksack-ranges/0.1 (+https://github.com/TrifonasB/Rucksack)"

# id, Greek, English, seed (lat, lon) near the main summit, known summit height (m) to check the seed.
# The first 14 are the model's ranges (D-09); the rest are shown on the map too (O-28, added 2026-12-02).
# Seeds of the added ranges are approximate: the script snaps to the highest point within 5 km and warns
# when that differs from the known height by more than HEIGHT_TOLERANCE_M.
RANGES = [
    ("olympus", "Όλυμπος", "Olympus", 40.085, 22.358, 2918),
    ("voras", "Καϊμάκτσαλαν / Βόρας", "Kaimaktsalan / Voras", 40.93, 21.81, 2524),
    ("vermio", "Βέρμιο", "Vermio", 40.6275, 21.9375, 2065),  # seed moved 2026-12-02 (en.wikipedia range coordinates)
    ("falakro", "Φαλακρό", "Falakro", 41.28, 24.08, 2232),
    ("smolikas", "Σμόλικας", "Smolikas", 40.087, 20.920, 2637),
    ("tymfi", "Τύμφη", "Tymfi", 39.98, 20.83, 2497),
    ("vasilitsa", "Βασιλίτσα", "Vasilitsa", 40.04, 21.08, 2249),
    ("tzoumerka", "Τζουμέρκα", "Tzoumerka", 39.43, 21.15, 2429),
    ("vardousia", "Βαρδούσια", "Vardousia", 38.684, 22.145, 2495),
    ("giona", "Γκιώνα", "Giona", 38.60, 22.27, 2510),
    ("parnassos", "Παρνασσός", "Parnassos", 38.536, 22.623, 2457),
    ("chelmos", "Χελμός", "Chelmos", 37.98, 22.20, 2355),
    ("taygetos", "Ταΰγετος", "Taygetos", 36.95, 22.36, 2407),
    ("lefkaori", "Λευκά Όρη", "Lefka Ori", 35.29, 24.06, 2453),
    # --- added for the map (not yet in the model, D-09) ---
    ("orvilos", "Όρβηλος", "Orvilos", 41.39, 23.60, 2212),
    ("kerkini", "Κερκίνη (Μπέλλες)", "Kerkini (Belles)", 41.3386, 22.9275, 2029),  # en.wikipedia (Belasica)
    # en.wikipedia gives only the range's centre (low ground): search 15 km for the summit
    ("menoikio", "Μενοίκιο", "Menoikio", 41.10, 23.80, 1963, 15),
    ("vrontous", "Βροντούς (Λαϊλιάς)", "Vrontous (Lailias)", 41.27, 23.62, 1849),
    ("pangaio", "Παγγαίο", "Pangaio", 40.92, 24.06, 1956),
    ("tzena", "Τζένα", "Tzena", 41.12, 22.17, 2182),
    ("varnountas", "Βαρνούντας", "Varnountas", 40.83, 21.20, 2334),
    ("vitsi", "Βίτσι", "Vitsi", 40.65, 21.38, 2128),
    ("askio", "Άσκιο", "Askio", 40.40, 21.55, 2111),
    ("grammos", "Γράμμος", "Grammos", 40.35, 20.78, 2520),
    ("pieria", "Πιέρια", "Pieria", 40.235, 22.1775, 2193),  # en.wikipedia (Pierian Mountains)
    ("ossa", "Όσσα (Κίσσαβος)", "Ossa (Kissavos)", 39.81, 22.67, 1978),
    ("pelion", "Πήλιο", "Pelion", 39.42, 23.05, 1624),
    ("mitsikeli", "Μιτσικέλι", "Mitsikeli", 39.73, 20.88, 1810),
    ("lakmos", "Λάκμος (Περιστέρι)", "Lakmos (Peristeri)", 39.67, 21.12, 2295),
    ("koziakas", "Κόζιακας", "Koziakas", 39.55, 21.48, 1901),
    ("agrafa", "Άγραφα", "Agrafa", 39.17, 21.65, 2184),
    ("velouchi", "Βελούχι (Τυμφρηστός)", "Velouchi (Tymfristos)", 38.95, 21.80, 2315),
    ("kaliakouda", "Καλιακούδα", "Kaliakouda", 38.80, 21.77, 2101),
    ("oiti", "Οίτη", "Oiti", 38.80, 22.27, 2152),
    ("elikonas", "Ελικώνας", "Elikonas", 38.33, 22.85, 1748),
    ("dirfys", "Δίρφυς", "Dirfys", 38.62, 23.84, 1743),
    ("panachaiko", "Παναχαϊκό", "Panachaiko", 38.20, 21.90, 1926),
    ("erymanthos", "Ερύμανθος", "Erymanthos", 37.97, 21.80, 2224),
    ("ziria", "Ζήρεια (Κυλλήνη)", "Ziria (Kyllini)", 37.92, 22.40, 2376),
    ("mainalo", "Μαίναλο", "Mainalo", 37.65, 22.27, 1981),
    ("parnonas", "Πάρνωνας", "Parnonas", 37.27, 22.62, 1935),
    ("psiloritis", "Ψηλορείτης", "Psiloritis", 35.23, 24.77, 2456),
    ("dikti", "Δίκτη", "Dikti", 35.12, 25.47, 2148),
]
MODEL_RANGES = 14  # the first 14 entries (D-09)
HEIGHT_TOLERANCE_M = 120


def tile_xy(lat, lon, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def tile_lat(y, z):
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / 2 ** z))))


def fetch(z, x, y):
    path = os.path.join(CACHE, f"{z}-{x}-{y}.webp")
    if not os.path.exists(path):
        req = urllib.request.Request(DEM_URL.format(z=z, x=x, y=y), headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        os.makedirs(CACHE, exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
    img = np.asarray(Image.open(path).convert("RGB"), dtype=np.float64)
    return img[..., 0] * 256 + img[..., 1] + img[..., 2] / 256 - 32768


def mosaic(lat0, lat1, lon0, lon1):
    x0, y0 = tile_xy(lat1, lon0, Z)
    x1, y1 = tile_xy(lat0, lon1, Z)
    xs = range(int(x0), int(x1) + 1)
    ys = range(int(y0), int(y1) + 1)
    rows = [np.hstack([fetch(Z, x, y) for x in xs]) for y in ys]
    return np.vstack(rows), xs.start, ys.start


def main() -> int:
    lats = [r[3] for r in RANGES]
    lons = [r[4] for r in RANGES]
    assert len(RANGES) < 127, "nearest-seed index is int8"
    pad = 0.5
    print("fetching elevation tiles (cached in runs/ranges-cache)…")
    dem, tx0, ty0 = mosaic(min(lats) - pad, max(lats) + pad, min(lons) - pad, max(lons) + pad)
    size = 512
    h, w = dem.shape
    # Pixel centre coordinates
    px_x = tx0 + (np.arange(w) + 0.5) / size
    px_y = ty0 + (np.arange(h) + 0.5) / size
    lon_of = px_x / 2 ** Z * 360 - 180
    lat_of = np.array([tile_lat(y, Z) for y in px_y])

    above = dem >= THRESHOLD_M
    labels, _ = ndimage.label(above)

    # Seed pixel: highest point within 5 km of the given seed
    seeds = []
    for rid, el, en, lat, lon, known, *opt in RANGES:
        search_km = opt[0] if opt else 5
        r = int(np.argmin(np.abs(lat_of - lat)))
        c = int(np.argmin(np.abs(lon_of - lon)))
        k = max(1, int(search_km * 1000 / (40075016.7 * math.cos(math.radians(lat)) / 2 ** Z / size)))
        win = dem[max(r - k, 0): r + k + 1, max(c - k, 0): c + k + 1]
        dr, dc = np.unravel_index(np.argmax(win), win.shape)
        sr, sc = max(r - k, 0) + dr, max(c - k, 0) + dc
        seeds.append((rid, el, en, sr, sc, float(dem[sr, sc])))
        if not above[sr, sc]:
            print(f"warning: {en} seed is below {THRESHOLD_M} m", file=sys.stderr)
        # ~150 m pixels smooth summits down, so the model's top is usually a little below the known height
        if abs(float(dem[sr, sc]) - known) > HEIGHT_TOLERANCE_M:
            print(f"warning: {en}: highest point near the seed is {dem[sr, sc]:.0f} m, known summit {known} m "
                  "- check the seed", file=sys.stderr)

    # Distance to a seed (km, equirectangular — fine at this scale), float32 to keep memory small
    lat_grid = lat_of[:, None].astype(np.float32)
    lon_grid = lon_of[None, :].astype(np.float32)
    coslat = np.cos(np.radians(lat_grid)).astype(np.float32)

    def dist_to(sr, sc):
        return np.hypot((lat_grid - np.float32(lat_of[sr])) * 111.32,
                        (lon_grid - np.float32(lon_of[sc])) * 111.32 * coslat)

    best = np.full(dem.shape, np.inf, dtype=np.float32)
    nearest = np.full(dem.shape, -1, dtype=np.int8)
    for i, (_, _, _, sr, sc, _) in enumerate(seeds):
        d = dist_to(sr, sc)
        closer = d < best
        best[closer] = d[closer]
        nearest[closer] = i

    features = []
    for i, (rid, el, en, sr, sc, top) in enumerate(seeds):
        comp = labels == labels[sr, sc]
        mask = comp & (nearest == i) & (dist_to(sr, sc) <= MAX_RADIUS_KM)
        # Keep only the part connected to the seed after the split
        lab2, _ = ndimage.label(mask)
        mask = lab2 == lab2[sr, sc]
        mask = ndimage.binary_closing(mask, iterations=2) & comp
        gen = contourpy.contour_generator(z=mask.astype(float))
        polys = []
        for line in gen.lines(0.5):
            if len(line) < 4:
                continue
            ring = [(float(np.interp(c, np.arange(w), lon_of)), float(np.interp(r, np.arange(h), lat_of)))
                    for c, r in line]
            p = Polygon(ring).buffer(0)
            if p.area > 0:
                polys.append(p)
        if not polys:
            print(f"warning: no outline for {en}", file=sys.stderr)
            continue
        # Outer shells only: drop holes and slivers, keep pieces above 2 km²-ish
        shape = unary_union([Polygon(p.exterior) for g in polys for p in getattr(g, "geoms", [g])])
        shape = shape.simplify(SIMPLIFY_DEG, preserve_topology=True)
        km2 = shape.area * 111.32 * 111.32 * math.cos(math.radians(lat_of[sr]))
        # Label point: inside the largest piece, as far from its edge as possible
        largest = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
        lp = polylabel(largest, tolerance=0.002)
        features.append({
            "type": "Feature",
            "properties": {"id": rid, "name_el": el, "name_en": en, "threshold_m": THRESHOLD_M,
                           "summit_m": round(top), "area_km2": round(km2), "draft": True,
                           "model": i < MODEL_RANGES, "label": [round(lp.x, 5), round(lp.y, 5)]},
            "geometry": mapping(shape),
        })
        print(f"{en:22s} summit {top:5.0f} m  area {km2:6.0f} km²")

    fc = {
        "type": "FeatureCollection",
        "name": "rucksack-ranges",
        "description": (f"Draft outlines (O-28): area above {THRESHOLD_M} m connected to each summit, "
                        f"split by nearest summit, capped at {MAX_RADIUS_KM} km. Copernicus GLO-30 via Mapterhorn. "
                        "To be corrected by the author."),
        "features": features,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(fc, f, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {OUT} ({os.path.getsize(OUT) // 1024} KB, {len(features)} ranges)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
