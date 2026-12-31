"""Ski lifts and pistes for all of Greece, from OpenStreetMap.

The user (2026-12-31): "can you add the ski resort lines and pists on the map?". The OpenFreeMap tiles
carry lift stations as points only, and no pistes, so these are shipped with the app as one small file:
  lift      aerialway=* ways (cable_car, gondola, mixed_lift, chair_lift, drag_lift, t-bar, j-bar,
            platter, rope_tow, magic_carpet, zip_line left out): property k = the lift type
  piste     piste:type=downhill / nordic / skitour ways and downhill areas: k = the piste type,
            d = piste:difficulty (novice, easy, intermediate, advanced, expert, freeride)

Output: app/public/ski-gr.geojson (lines, and polygons for piste areas; n = name, ne = English name).
Data (c) OpenStreetMap contributors, ODbL. Run it now and then to refresh (one Overpass query):
    .venv/Scripts/python tools/osm_ski.py
"""

import json
import os
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "app", "public", "ski-gr.geojson")
URL = "https://overpass-api.de/api/interpreter"
LIFTS = ("cable_car", "gondola", "mixed_lift", "chair_lift", "drag_lift", "t-bar", "j-bar", "platter",
         "rope_tow", "magic_carpet")
PISTES = ("downhill", "nordic", "skitour")
QUERY = f"""[out:json][timeout:180];
area["ISO3166-1"="GR"][admin_level=2]->.a;
(
  way["aerialway"~"^({'|'.join(LIFTS)})$"](area.a);
  way["piste:type"~"^({'|'.join(PISTES)})$"](area.a);
);
out geom tags;"""


def main() -> None:
    req = urllib.request.Request(URL, data=urllib.parse.urlencode({"data": QUERY}).encode(),
                                 headers={"User-Agent": "Rucksack ski extract (open-source avalanche app)"})
    with urllib.request.urlopen(req, timeout=240) as r:
        elements = json.load(r)["elements"]
    features = []
    for el in elements:
        tags, geom = el.get("tags", {}), el.get("geometry") or []
        if len(geom) < 2:
            continue
        coords = [[round(p["lon"], 5), round(p["lat"], 5)] for p in geom]
        if tags.get("aerialway") in LIFTS:
            props = {"t": "lift", "k": tags["aerialway"]}
        elif tags.get("piste:type") in PISTES:
            props = {"t": "piste", "k": tags["piste:type"]}
            if tags.get("piste:difficulty"):
                props["d"] = tags["piste:difficulty"]
        else:
            continue
        name = tags.get("name:el") or tags.get("name") or tags.get("piste:name")
        if name:
            props["n"] = name
        if tags.get("name:en"):
            props["ne"] = tags["name:en"]
        area = props["t"] == "piste" and tags.get("area") == "yes" and coords[0] == coords[-1] and len(coords) >= 4
        geometry = {"type": "Polygon", "coordinates": [coords]} if area else {"type": "LineString", "coordinates": coords}
        features.append({"type": "Feature", "properties": props, "geometry": geometry})
    first = lambda g: g["coordinates"][0] if g["type"] == "LineString" else g["coordinates"][0][0]  # noqa: E731
    features.sort(key=lambda f: (f["properties"]["t"], first(f["geometry"])))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"type": "FeatureCollection",
                   "attribution": "(c) OpenStreetMap contributors, ODbL",
                   "features": features}, f, ensure_ascii=False, separators=(",", ":"))
    counts = {}
    for ft in features:
        p = ft["properties"]
        key = f"{p['t']}:{p['k']}" + (f":{p['d']}" if p.get("d") else "") + (":area" if ft["geometry"]["type"] == "Polygon" else "")
        counts[key] = counts.get(key, 0) + 1
    print(json.dumps(counts, indent=1, sort_keys=True), f"{os.path.getsize(OUT) // 1024} KB")


if __name__ == "__main__":
    main()
