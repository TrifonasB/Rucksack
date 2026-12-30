# Rucksack — draw outlines of the mountain ranges (D-09 and the map's extra ranges) from the Copernicus GLO-30 elevation model (O-28).
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
For each range: the connected area above THRESHOLD_M around its summit, worked out at about 75 m
resolution. The edge is the THRESHOLD_M contour itself, traced on the zoom-12 tiles the map's contour
lines come from (~19 m), so it runs along the slope and lines up with the map when zoomed in (author,
2026-12-30). Ground that joins neighbouring ranges above the threshold is split along valleys and
saddles (a flood down from each summit), not by straight lines. Ground farther than MAX_RADIUS_KM from
the summit floods as "other mountains", so a big range ends in a valley before that distance, not on
a circle (the script lists those ranges). Elevation: Mapterhorn Terrarium tiles (Copernicus GLO-30).

Writes app/public/ranges.geojson. The outlines are a first draft for the author to correct.

Usage:  .venv/Scripts/python tools/ranges/build_ranges.py
"""

import io
import json
import math
import os
import sys
import urllib.error
import urllib.request

import numpy as np
import contourpy
from PIL import Image
from scipy import ndimage
from shapely import set_precision
from shapely.geometry import Polygon, mapping
from shapely.ops import polylabel, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "app", "public", "ranges.geojson")
CACHE = os.path.join(ROOT, "runs", "ranges-cache")
DEM_URL = "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp"
Z = 10                # 512 px tiles: ~75 m pixels at Greek latitudes
THRESHOLD_M = 1200    # O-28
MAX_RADIUS_KM = 25
WINDOW_KM = 55        # heights read around each summit: its range plus neighbouring summits for the split
SMOOTH_PX = 1         # Gaussian smoothing of the coarse heights used for the split (not for the outline)
TRACE_Z = 12          # the outline is traced on the map's own contour tiles (~19 m pixels)
SIMPLIFY_DEG = 0.0001  # ~10 m: drops points, stays on the map's contour line when zoomed in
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
MODEL_RANGES = len(RANGES)  # the first 14 (D-09) until 2026-12-30, every range since (forecast job, task 5)
# The forecast job's station prefix where the id's first 3 letters would clash with another range's
PREFIX = {"varnountas": "VNT", "panachaiko": "PCH", "parnonas": "PRN"}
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
    sea = path + ".sea"
    if os.path.exists(sea):
        return np.zeros((512, 512), dtype=np.float32)
    if not os.path.exists(path):
        req = urllib.request.Request(DEM_URL.format(z=z, x=x, y=y), headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            os.makedirs(CACHE, exist_ok=True)
            open(sea, "w").close()  # Mapterhorn has no tiles over open sea
            return np.zeros((512, 512), dtype=np.float32)
        os.makedirs(CACHE, exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
    img = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)
    return img[..., 0] * 256 + img[..., 1] + img[..., 2] / 256 - 32768


def mosaic(lat0, lat1, lon0, lon1, z=None):
    z = z or Z
    x0, y0 = tile_xy(lat1, lon0, z)
    x1, y1 = tile_xy(lat0, lon1, z)
    xs = range(int(x0), int(x1) + 1)
    ys = range(int(y0), int(y1) + 1)
    rows = [np.hstack([fetch(z, x, y) for x in xs]) for y in ys]
    return np.vstack(rows), xs.start, ys.start


def grid(dem, tx0, ty0, z):
    h, w = dem.shape
    lon_of = (tx0 + (np.arange(w) + 0.5) / 512) / 2 ** z * 360 - 180
    lat_of = np.array([tile_lat(ty0 + (r + 0.5) / 512, z) for r in range(h)])
    return lon_of, lat_of


def window(lat, lon, km):
    """Heights around (lat, lon), ±km, with each pixel's centre longitude and latitude."""
    dlat = km / 111.32
    dlon = km / (111.32 * math.cos(math.radians(lat)))
    dem, tx0, ty0 = mosaic(lat - dlat, lat + dlat, lon - dlon, lon + dlon)
    return (dem, *grid(dem, tx0, ty0, Z))


FLOOD_STEP_M = 50


FAR = 32000  # label of "other mountains": ground beyond MAX_RADIUS_KM from the range's summit


def flood(dem, comp, markers, far):
    """Split high ground between summits: going down in FLOOD_STEP_M levels, ground newly above the level
    goes to the nearest summit's area it is connected to at that level. Neighbouring ranges therefore
    meet where their slopes meet (valleys and saddles), not on straight lines. Ground in `far` floods as
    one more area (FAR) from its own high points, so a range that reaches MAX_RADIUS_KM ends in the last
    valley before it, not on a circle. Returns labels (0 = none)."""
    rows, cols = np.nonzero(comp)
    r0, r1, c0, c1 = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    d, m, f = dem[r0:r1, c0:c1], comp[r0:r1, c0:c1], far[r0:r1, c0:c1]
    lab = np.zeros(d.shape, dtype=np.int16)
    for r, c, k in markers:
        lab[r - r0, c - c0] = k
    top = float(d[m].max())
    for level in np.arange(top - FLOOD_STEP_M, THRESHOLD_M - FLOOD_STEP_M, -FLOOD_STEP_M):
        m_l = m & (d >= max(level, THRESHOLD_M))
        lab[m_l & f & (lab == 0)] = FAR
        cl, _ = ndimage.label(m_l)
        known = lab > 0
        _, (ir, ic) = ndimage.distance_transform_edt(~known, return_indices=True)
        take = m_l & ~known & (cl[ir, ic] == cl)
        lab[take] = lab[ir, ic][take]
    out = np.zeros(dem.shape, dtype=np.int16)
    out[r0:r1, c0:c1] = lab
    return out


def pixel(lat_of, lon_of, lat, lon):
    return int(np.argmin(np.abs(lat_of - lat))), int(np.argmin(np.abs(lon_of - lon)))


def main() -> int:
    print("fetching elevation tiles (cached in runs/ranges-cache)…")
    # 1. Summits: the highest point within the search distance of each given seed
    seeds = []
    for rid, el, en, lat, lon, known, *opt in RANGES:
        search_km = opt[0] if opt else 5
        dem, lon_of, lat_of = window(lat, lon, search_km + 1)
        r, c = pixel(lat_of, lon_of, lat, lon)
        k = max(1, int(search_km * 1000 / (40075016.7 * math.cos(math.radians(lat)) / 2 ** Z / 512)))
        win = dem[max(r - k, 0): r + k + 1, max(c - k, 0): c + k + 1]
        dr, dc = np.unravel_index(np.argmax(win), win.shape)
        sr, sc = max(r - k, 0) + dr, max(c - k, 0) + dc
        top = float(dem[sr, sc])
        seeds.append((rid, el, en, float(lat_of[sr]), float(lon_of[sc]), top))
        if top < THRESHOLD_M:
            print(f"warning: {en} seed is below {THRESHOLD_M} m", file=sys.stderr)
        if abs(top - known) > HEIGHT_TOLERANCE_M:
            print(f"warning: {en}: highest point near the seed is {top:.0f} m, known summit {known} m "
                  "- check the seed", file=sys.stderr)

    # 2. Each range in its own window, with every summit in that window as a watershed marker
    features, capped = [], []
    for i, (rid, el, en, slat, slon, top) in enumerate(seeds):
        dem, lon_of, lat_of = window(slat, slon, WINDOW_KM)
        dem = ndimage.gaussian_filter(dem, SMOOTH_PX)
        h, w = dem.shape
        sr, sc = pixel(lat_of, lon_of, slat, slon)
        above = dem >= THRESHOLD_M
        labels, _ = ndimage.label(above)
        if not above[sr, sc]:
            print(f"warning: no ground above {THRESHOLD_M} m at {en}'s summit", file=sys.stderr)
            continue
        comp = labels == labels[sr, sc]

        # Flood from the summits downhill: joined ranges meet along valleys and saddles
        markers = []
        for j, (_, _, _, la, lo, _) in enumerate(seeds):
            if lat_of[-1] <= la <= lat_of[0] and lon_of[0] <= lo <= lon_of[-1]:
                r, c = pixel(lat_of, lon_of, la, lo)
                if comp[r, c]:
                    markers.append((r, c, j + 1))
        lat_g = lat_of[:, None].astype(np.float32)
        lon_g = lon_of[None, :].astype(np.float32)
        dist = np.hypot((lat_g - slat) * 111.32, (lon_g - slon) * 111.32 * np.cos(np.radians(lat_g)))
        basins = flood(dem, comp, markers, comp & (dist > MAX_RADIUS_KM))
        region = comp & (basins == i + 1)
        if (basins == FAR).any() and ndimage.binary_dilation(region, iterations=2)[basins == FAR].any():
            capped.append(en)  # it meets "other mountains" beyond the limit somewhere
        lab2, _ = ndimage.label(region)
        region = lab2 == lab2[sr, sc]

        # The edge: the contour itself where the range ends on its own; a smoothed line where it was split
        # from a neighbour (or cut by the distance limit). Growing the region a few pixels into lower ground
        # (not into a neighbour) keeps the split line out of the way of the contour.
        grown = ndimage.binary_dilation(region, iterations=3) & (region | ~comp)
        split = (ndimage.gaussian_filter(grown.astype(np.float32), 1.5) - 0.5) * 400

        # Trace on the zoom-12 tiles the map draws its contours from (raw heights, ~19 m pixels), so the
        # outline lies on the map's own 1,200 m contour when zoomed in. Only the region's box is read.
        rows, cols = np.nonzero(grown)
        pad = 4
        b_lat0, b_lat1 = lat_of[min(rows.max() + pad, h - 1)], lat_of[max(rows.min() - pad, 0)]
        b_lon0, b_lon1 = lon_of[max(cols.min() - pad, 0)], lon_of[min(cols.max() + pad, w - 1)]
        fine, fx0, fy0 = mosaic(b_lat0, b_lat1, b_lon0, b_lon1, TRACE_Z)
        flon, flat = grid(fine, fx0, fy0, TRACE_Z)
        # The coarse split field, sampled at the fine pixels (lat_of falls as rows go down)
        cc = np.interp(flon, lon_of, np.arange(w))
        rr = np.interp(-flat, -lat_of, np.arange(h))
        split_f = ndimage.map_coordinates(split, np.meshgrid(rr, cc, indexing="ij"), order=1, mode="nearest")
        field = np.minimum(fine - THRESHOLD_M, split_f)
        fh, fw = field.shape
        gen = contourpy.contour_generator(z=field)
        polys = []
        for line in gen.lines(0.0):
            if len(line) < 4:
                continue
            ring = [(float(np.interp(c, np.arange(fw), flon)), float(np.interp(r, np.arange(fh), flat)))
                    for c, r in line]
            p = Polygon(ring).buffer(0)
            if p.area > 0:
                polys.append(p)
        if not polys:
            print(f"warning: no outline for {en}", file=sys.stderr)
            continue
        # Outer shells only (no holes); the piece with the summit plus any others over ~1 km²
        shells = [Polygon(p.exterior) for g in polys for p in getattr(g, "geoms", [g])]
        shape = unary_union([s for s in shells if s.area * 111.32 ** 2 * math.cos(math.radians(slat)) > 1])
        if shape.is_empty:
            print(f"warning: no outline for {en} (region {region.sum()} px, grown {grown.sum()} px, "
                  f"fine field {fh}x{fw}, >0: {(field > 0).sum()} px, rings {len(polys)}, "
                  f"largest {max(s.area for s in shells) * 111.32 ** 2:.3f} km²)", file=sys.stderr)
            continue
        shape = set_precision(shape.simplify(SIMPLIFY_DEG, preserve_topology=True), 1e-5)  # ~1 m
        km2 = shape.area * 111.32 * 111.32 * math.cos(math.radians(slat))
        largest = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
        lp = polylabel(largest, tolerance=0.002)
        features.append({
            "type": "Feature",
            "properties": {"id": rid, **({"prefix": PREFIX[rid]} if rid in PREFIX else {}), "name_el": el, "name_en": en, "threshold_m": THRESHOLD_M,
                           "summit_m": round(top), "summit": [round(slon, 5), round(slat, 5)],
                           "area_km2": round(km2), "draft": True,
                           "model": i < MODEL_RANGES, "label": [round(lp.x, 5), round(lp.y, 5)]},
            "geometry": mapping(shape),
        })
        print(f"{en:22s} summit {top:5.0f} m  area {km2:6.0f} km²")
    if capped:
        print(f"ended in a valley before {MAX_RADIUS_KM} km from the summit: {', '.join(capped)}")

    fc = {
        "type": "FeatureCollection",
        "name": "rucksack-ranges",
        "description": (f"Draft outlines (O-28): area above {THRESHOLD_M} m connected to each summit, edge along "
                        f"the {THRESHOLD_M} m contour, split along valleys between joined ranges, capped at "
                        f"{MAX_RADIUS_KM} km. Copernicus GLO-30 via Mapterhorn. "
                        "To be corrected by the author."),
        "features": features,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(fc, f, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {OUT} ({os.path.getsize(OUT) // 1024} KB, {len(features)} ranges)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
