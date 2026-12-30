# Rucksack — the snowline map (author, 2026-12-30: "a more accurate snowline, what is most likely the
# real conditions; outside the ranges the satellite all the way"). Run by `gr_forecast.py snow`.
# Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
#
# Satellite: NASA GIBS daily snow cover (VIIRS NOAA-20 NDSI, about 375 m), web-mercator tiles at z8.
# Clouds, night and "no decision" are transparent in those tiles, the same as bare ground, so a pixel is
# snow when it was snow on any of the last SAT_DAYS days (cloud gaps fill), and the line is read from
# the share of snow per 100 m of height: the lowest height from which the share stays at least half of
# the best share higher up. Cloud lowers the share at every height alike, so it hardly moves the line;
# the best share itself says how clear the view was (the confidence).
# Elevation: Mapterhorn's Terrarium tiles (Copernicus GLO-30), the app's own.
#
# Out: a grid of snowlines over Greece (0.05°, metres, NO_SNOW where none), the satellite's line in
# 0.25° cells, interpolated; inside each model range the corrected line: the model's (bands.snowline)
# and the satellite's, weighted by the satellite's confidence.
import base64
import io
import math
import urllib.error
import urllib.request
from datetime import date, timedelta

import numpy as np
from PIL import Image

SAT_LAYER = "VIIRS_NOAA20_NDSI_Snow_Cover"
SAT_URL = ("https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/{layer}/default/{day}/"
           "GoogleMapsCompatible_Level8/8/{y}/{x}.png")
DEM_URL = "https://tiles.mapterhorn.com/8/{x}/{y}.webp"  # 512 px: the same ground as a 256 px z8 tile
SAT_DAYS = 3  # days combined (cloud gaps fill; melted snow stays up to this long)
SNOW_NDSI = 15  # NDSI snow cover from which a pixel counts as snow
BAND_M = 100
MIN_BAND_PIX = 6  # pixels a height band needs to count
MIN_CELL_PIX = 40  # pixels above 300 m a cell needs for a line of its own
BARE_SHARE = 0.1  # best share below this: no snow there
MAX_WEIGHT = 0.9  # the satellite's weight in a range at most (the model always counts a little)
NO_SNOW = 4000  # metres: above every summit, "no snow" in the grid (interpolates to a high line)
BBOX = (19.0, 34.5, 29.0, 42.0)  # lon, lat: Greece with its borders
CELL, FINE = 0.25, 0.05
UA = {"User-Agent": "Rucksack-forecast-job"}


# ---------------------------------------------------------------- tiles

def tile_x(lon: float) -> int:
    return int((lon + 180) / 360 * 256)


def tile_y(lat: float) -> int:
    r = math.radians(lat)
    return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 256)


def get(url: str) -> bytes | None:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (400, 404):
            return None  # no tile (open sea, or no pass that day)
        raise


def ndsi_of_rgb() -> dict:
    """GIBS's colour map for the NDSI layers (colormaps/v1.3/MODIS_NDSI_Snow_Cover.xml): rgb -> 1..100."""
    out = {}
    for k, g in enumerate((240, 210, 180, 150)):
        for v in range(1, 21):
            out[(240, g, 127 + v)] = k * 20 + v
    tail = [(120, 128), (121, 128), (122, 128), (123, 128), (124, 128), (125, 128), (126, 128), (127, 128),
            (128, 128), (128, 129), (129, 129), (129, 130), (130, 130), (130, 131), (131, 131), (131, 132),
            (132, 132), (132, 133), (133, 133)]
    for i, (g, b) in enumerate(tail):
        out[(240, g, b)] = 81 + i
    out[(255, 0, 0)] = 100
    return out


NDSI = ndsi_of_rgb()


def snow_of_png(data: bytes) -> np.ndarray:
    """A 256x256 bool array: NDSI snow cover >= SNOW_NDSI (everything transparent is not snow)."""
    a = np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))
    key = (a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2]
    snowy = np.array([(r << 16) | (g << 8) | b for (r, g, b), v in NDSI.items() if v >= SNOW_NDSI])
    return (a[..., 3] > 0) & np.isin(key, snowy)


def elev_of_webp(data: bytes) -> np.ndarray:
    """Terrarium 512 px -> 256x256 metres (2x2 means)."""
    a = np.asarray(Image.open(io.BytesIO(data)).convert("RGB")).astype(np.float64)
    h = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    return h.reshape(256, 2, 256, 2).mean(axis=(1, 3))


def mosaic(days: list[date], fetch=get):
    """Elevation, combined snow and the pixel centres' lon/lat over BBOX; also the days that had tiles."""
    xs = range(tile_x(BBOX[0]), tile_x(BBOX[2]) + 1)
    ys = range(tile_y(BBOX[3]), tile_y(BBOX[1]) + 1)
    H, W = len(ys) * 256, len(xs) * 256
    elev = np.zeros((H, W))
    snow = np.zeros((H, W), bool)
    used = set()
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            d = fetch(DEM_URL.format(x=x, y=y))
            if d is not None:
                elev[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] = elev_of_webp(d)
            for day in days:
                s = fetch(SAT_URL.format(layer=SAT_LAYER, day=day.isoformat(), x=x, y=y))
                if s is not None:
                    snow[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] |= snow_of_png(s)
                    used.add(day.isoformat())
    px = (np.arange(W) + 0.5) / 256 + xs[0]
    py = (np.arange(H) + 0.5) / 256 + ys[0]
    lon = px / 256 * 360 - 180
    lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * py / 256))))
    return elev, snow, lon, lat, sorted(used)


# ---------------------------------------------------------------- lines

def sat_line(elev: np.ndarray, snow: np.ndarray) -> dict | None:
    """The satellite's line over a set of pixels: {"m": metres or None (bare), "conf": 0..1, "n": pixels};
    None when there is too little ground above 300 m to tell."""
    keep = elev >= 300
    n = int(keep.sum())
    if n < MIN_CELL_PIX:
        return None
    b = (elev[keep] // BAND_M).astype(int)
    counts = np.bincount(b)
    hits = np.bincount(b, weights=snow[keep].astype(float), minlength=len(counts))
    valid = np.flatnonzero(counts >= MIN_BAND_PIX)
    if len(valid) < 2:
        return None
    share = hits[valid] / counts[valid]
    best = float(share.max())
    if best < BARE_SHARE:  # bare, or cloud on every day: half trusted
        return {"m": None, "conf": 0.5, "n": n}
    ok = share >= best / 2
    # The lowest band from which this and the next band up both reach half the best share
    for k in range(len(valid)):
        if ok[k] and (k + 1 == len(valid) or ok[k + 1]):
            return {"m": int(valid[k] * BAND_M + BAND_M // 2), "conf": round(best, 2), "n": n}
    return {"m": None, "conf": round(best, 2), "n": n}


def corrected(model: dict | None, sat: dict | None) -> int | None:
    """A range's line: the model's (bands.snowline: {"m": ...}) and the satellite's, the satellite weighted
    by its confidence (at most MAX_WEIGHT). Either missing: the other one. None: no snow."""
    if sat is None and model is None:
        return None
    if sat is None:
        return model["m"]
    if model is None:
        return sat["m"]
    w = min(MAX_WEIGHT, sat["conf"])
    m = w * (sat["m"] or NO_SNOW) + (1 - w) * (model["m"] or NO_SNOW)
    return None if m >= NO_SNOW - 500 else int(round(m / 50) * 50)


def cells(elev, snow, lon, lat) -> np.ndarray:
    """The satellite's line per CELL (row 0 = north); NaN where it cannot tell, NO_SNOW where bare."""
    nx = round((BBOX[2] - BBOX[0]) / CELL)
    ny = round((BBOX[3] - BBOX[1]) / CELL)
    out = np.full((ny, nx), np.nan)
    ci = np.floor((lon - BBOX[0]) / CELL).astype(int)
    cj = np.floor((BBOX[3] - lat) / CELL).astype(int)
    for j in range(ny):
        rows = np.flatnonzero(cj == j)
        if not len(rows):
            continue
        for i in range(nx):
            cols = np.flatnonzero(ci == i)
            if not len(cols):
                continue
            s = sat_line(elev[np.ix_(rows, cols)], snow[np.ix_(rows, cols)])
            if s is not None:
                out[j, i] = NO_SNOW if s["m"] is None else s["m"]
    return out


def fill(grid: np.ndarray, reach: int = 4) -> np.ndarray:
    """Cells without a line take the inverse-distance mean of known cells within `reach` cells; farther
    than that, no snow (the lowlands and the sea, where it does not matter)."""
    out = grid.copy()
    known = np.argwhere(~np.isnan(grid))
    for j, i in np.argwhere(np.isnan(grid)):
        if not len(known):
            out[j, i] = NO_SNOW
            continue
        d = np.hypot(known[:, 0] - j, known[:, 1] - i)
        near = d <= reach
        if not near.any():
            out[j, i] = NO_SNOW
            continue
        w = 1 / d[near] ** 2
        out[j, i] = float((grid[tuple(known[near].T)] * w).sum() / w.sum())
    return out


def fine_grid(coarse: np.ndarray) -> np.ndarray:
    """Bilinear from the cell centres to the FINE grid (row 0 = north)."""
    ny, nx = coarse.shape
    fx = round((BBOX[2] - BBOX[0]) / FINE)
    fy = round((BBOX[3] - BBOX[1]) / FINE)
    gx = np.clip(((np.arange(fx) + 0.5) * FINE) / CELL - 0.5, 0, nx - 1)
    gy = np.clip(((np.arange(fy) + 0.5) * FINE) / CELL - 0.5, 0, ny - 1)
    x0 = np.floor(gx).astype(int); x1 = np.minimum(x0 + 1, nx - 1); tx = gx - x0
    y0 = np.floor(gy).astype(int); y1 = np.minimum(y0 + 1, ny - 1); ty = gy - y0
    top = coarse[y0][:, x0] * (1 - tx) + coarse[y0][:, x1] * tx
    bot = coarse[y1][:, x0] * (1 - tx) + coarse[y1][:, x1] * tx
    return top * (1 - ty)[:, None] + bot * ty[:, None]


def smooth(g: np.ndarray) -> np.ndarray:
    p = np.pad(g, 1, mode="edge")
    return sum(p[1 + dy:1 + dy + g.shape[0], 1 + dx:1 + dx + g.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9


def build(feats: list, model: dict, today: date, fetch=get) -> dict:
    """The snowlines row (migration 0015) for today. feats: the model ranges (ranges.geojson);
    model: range id -> bands.snowline of today's forecast."""
    from shapely import contains_xy
    from shapely.geometry import shape
    days = [today - timedelta(days=k) for k in range(1, SAT_DAYS + 1)]  # the satellite is a day behind
    elev, snow, lon, lat, used = mosaic(days, fetch)
    if used:
        grid = fine_grid(fill(cells(elev, snow, lon, lat)))
    else:
        grid = np.full((round((BBOX[3] - BBOX[1]) / FINE), round((BBOX[2] - BBOX[0]) / FINE)), float(NO_SNOW))
    flon = BBOX[0] + (np.arange(grid.shape[1]) + 0.5) * FINE
    flat = BBOX[3] - (np.arange(grid.shape[0]) + 0.5) * FINE
    ranges = {}
    for ft in feats:
        rid = ft["properties"]["id"]
        geom = shape(ft["geometry"])
        w, s, e, n = geom.bounds
        # Only the pixels and grid cells in the range's bounding box are tested
        ci = np.flatnonzero((lon >= w) & (lon <= e)); cj = np.flatnonzero((lat >= s) & (lat <= n))
        sat = None
        if used and len(ci) and len(cj):
            PX, PY = np.meshgrid(lon[ci], lat[cj])
            inside = contains_xy(geom, PX, PY)
            if inside.any():
                sat = sat_line(elev[np.ix_(cj, ci)][inside], snow[np.ix_(cj, ci)][inside])
        m = corrected(model.get(rid), sat)
        ranges[rid] = {"model": (model.get(rid) or {}).get("m"), "sat": sat and sat["m"],
                       "conf": sat and sat["conf"], "m": m}
        fi = np.flatnonzero((flon >= w) & (flon <= e)); fj = np.flatnonzero((flat >= s) & (flat <= n))
        if len(fi) and len(fj):
            FX, FY = np.meshgrid(flon[fi], flat[fj])
            sub = grid[np.ix_(fj, fi)]
            sub[contains_xy(geom, FX, FY)] = NO_SNOW if m is None else m
            grid[np.ix_(fj, fi)] = sub
    grid = np.clip(np.round(smooth(grid)), -32768, 32767).astype("<i2")
    return {
        "day": today.isoformat(),
        "grid": {"west": BBOX[0], "north": BBOX[3], "step": FINE, "nx": grid.shape[1], "ny": grid.shape[0],
                 "no_snow": NO_SNOW, "data": base64.b64encode(grid.tobytes()).decode("ascii")},
        "ranges": ranges,
        "sources": {"satellite": SAT_LAYER, "days": used, "ndsi_min": SNOW_NDSI},
    }
