# Rucksack — elevation, slope and aspect at a point, from the Copernicus GLO-30 tiles the app uses.
# Copyright (C) 2026 the Rucksack contributors
#
# This program is free software: you can redistribute it and/or modify it under the terms of
# the GNU Affero General Public License as published by the Free Software Foundation, either
# version 3 of the License, or (at your option) any later version. See LICENSE.
"""
For case studies: what the terrain model says at a reported avalanche point.
Reads one Mapterhorn Terrarium tile (z12, ~20 m pixels in Greece), and reports the elevation at the
point, and slope and aspect (Horn's method) at the point and averaged over circles of 50, 100 and
200 m, plus the steepest 30 m cell within 200 m and its aspect.

Usage:  .venv/Scripts/python tools/terrain_at.py LAT LON
"""

import io
import math
import os
import sys
import urllib.request

import numpy as np
from PIL import Image

Z = 12
SIZE = 512
URL = "https://tiles.mapterhorn.com/{z}/{x}/{y}.webp"
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs", "terrain-cache")
ASPECTS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def tile(x, y):
    path = os.path.join(CACHE, f"{Z}-{x}-{y}.webp")
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        req = urllib.request.Request(URL.format(z=Z, x=x, y=y), headers={"User-Agent": "Rucksack-terrain/0.1"})
        with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
            f.write(r.read())
    img = np.asarray(Image.open(path).convert("RGB"), dtype=np.float64)
    return img[..., 0] * 256 + img[..., 1] + img[..., 2] / 256 - 32768


def main() -> int:
    lat, lon = float(sys.argv[1]), float(sys.argv[2])
    n = 2 ** Z
    fx = (lon + 180) / 360 * n
    fy = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    tx, ty = int(fx), int(fy)
    # 3x3 tiles around, so circles near a tile edge are complete
    h = np.vstack([np.hstack([tile(tx + dx, ty + dy) for dx in (-1, 0, 1)]) for dy in (-1, 0, 1)])
    px, py = (fx - tx + 1) * SIZE, (fy - ty + 1) * SIZE
    cell = 40075016.686 * math.cos(math.radians(lat)) / n / SIZE  # metres per pixel
    # Horn's slope and aspect over the whole mosaic
    a, b, c = h[:-2, :-2], h[:-2, 1:-1], h[:-2, 2:]
    d, f = h[1:-1, :-2], h[1:-1, 2:]
    g, hh, i = h[2:, :-2], h[2:, 1:-1], h[2:, 2:]
    dzdx = ((c + 2 * f + i) - (a + 2 * d + g)) / (8 * cell)
    dzdy = ((a + 2 * b + c) - (g + 2 * hh + i)) / (8 * cell)
    slope = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
    aspect = (np.degrees(np.arctan2(-dzdx, -dzdy)) + 360) % 360
    r0, c0 = int(py) - 1, int(px) - 1  # index into the inner (gradient) grid
    name = lambda deg: ASPECTS[int(round(deg / 45)) % 8]
    print(f"point {lat:.5f}, {lon:.5f}: elevation {h[int(py), int(px)]:.0f} m, pixel {cell:.1f} m")
    print(f"  at the point: slope {slope[r0, c0]:.0f}°, aspect {aspect[r0, c0]:.0f}° ({name(aspect[r0, c0])})")
    yy, xx = np.mgrid[0:slope.shape[0], 0:slope.shape[1]]
    dist = np.hypot(yy - r0, xx - c0) * cell
    for rad in (50, 100, 200):
        m = dist <= rad
        # circular mean of aspect, weighted by slope
        s, asp = slope[m], np.radians(aspect[m])
        mean_asp = (math.degrees(math.atan2((np.sin(asp) * s).sum(), (np.cos(asp) * s).sum())) + 360) % 360
        el = h[1:-1, 1:-1][m]
        print(f"  within {rad:3d} m: slope mean {s.mean():.0f}°, max {s.max():.0f}°; aspect mean {mean_asp:.0f}° ({name(mean_asp)}); "
              f"elevation {el.min():.0f}-{el.max():.0f} m")
    m = dist <= 200
    k = np.argmax(np.where(m, slope, -1))
    ky, kx = np.unravel_index(k, slope.shape)
    print(f"  steepest cell within 200 m: {slope[ky, kx]:.0f}°, aspect {aspect[ky, kx]:.0f}° ({name(aspect[ky, kx])}), "
          f"{dist[ky, kx]:.0f} m away, elevation {h[ky + 1, kx + 1]:.0f} m")
    return 0


if __name__ == "__main__":
    sys.exit(main())
