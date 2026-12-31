"""Points of interest that the map's vector tiles leave out, from OpenStreetMap, for all of Greece.

The user (2026-12-31): add the mountain refuges and the other points of interest to the map, "all of
them". Ski lifts and areas, drinking water, viewpoints, campsites, car parks and signposts come with the
OpenFreeMap tiles (OpenMapTiles `poi` layer). These are shipped with the app as one small file: the
tiles leave out huts, springs and caves, and carry refuges only from zoom 14 and every kind of shelter
(bus stops too):
  refuge     tourism=alpine_hut
  hut        tourism=wilderness_hut                 unstaffed hut
  shelter    amenity=shelter, shelter_type basic_hut / lean_to / weather_shelter / rock_shelter
  spring     natural=spring
  cave       natural=cave_entrance

Output: app/public/pois-gr.geojson (points; properties t = type, n = name, ne = English name, e = metres).
Data (c) OpenStreetMap contributors, ODbL. Run it now and then to refresh (one Overpass query):
    .venv/Scripts/python tools/osm_pois.py
"""

import json
import os
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "app", "public", "pois-gr.geojson")
URL = "https://overpass-api.de/api/interpreter"
QUERY = """[out:json][timeout:180];
area["ISO3166-1"="GR"][admin_level=2]->.a;
(
  nwr["tourism"="alpine_hut"](area.a);
  nwr["tourism"="wilderness_hut"](area.a);
  nwr["amenity"="shelter"]["shelter_type"~"^(basic_hut|lean_to|weather_shelter|rock_shelter)$"](area.a);
  nwr["natural"="spring"](area.a);
  nwr["natural"="cave_entrance"](area.a);
);
out center tags;"""


def kind(tags: dict) -> str | None:
    if tags.get("tourism") == "alpine_hut":
        return "refuge"
    if tags.get("tourism") == "wilderness_hut":
        return "hut"
    if tags.get("amenity") == "shelter":
        return "shelter"
    if tags.get("natural") == "spring":
        return "spring"
    if tags.get("natural") == "cave_entrance":
        return "cave"
    return None


def metres(v: str | None) -> int | None:
    try:
        return round(float(str(v).replace("m", "").replace(",", ".").strip()))
    except (TypeError, ValueError):
        return None


def main() -> None:
    req = urllib.request.Request(URL, data=urllib.parse.urlencode({"data": QUERY}).encode(),
                                 headers={"User-Agent": "Rucksack POI extract (open-source avalanche app)"})
    with urllib.request.urlopen(req, timeout=240) as r:
        elements = json.load(r)["elements"]
    features, seen = [], set()
    for el in elements:
        tags = el.get("tags", {})
        t = kind(tags)
        lon, lat = (el["lon"], el["lat"]) if "lon" in el else (el.get("center", {}).get("lon"), el.get("center", {}).get("lat"))
        if t is None or lon is None:
            continue
        key = (t, round(lon, 4), round(lat, 4))
        if key in seen:
            continue
        seen.add(key)
        props = {"t": t}
        name = tags.get("name:el") or tags.get("name")
        if name:
            props["n"] = name
        if tags.get("name:en"):
            props["ne"] = tags["name:en"]
        e = metres(tags.get("ele"))
        if e is not None:
            props["e"] = e
        features.append({"type": "Feature", "properties": props,
                         "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]}})
    features.sort(key=lambda f: (f["properties"]["t"], f["geometry"]["coordinates"]))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"type": "FeatureCollection",
                   "attribution": "(c) OpenStreetMap contributors, ODbL",
                   "features": features}, f, ensure_ascii=False, separators=(",", ":"))
    counts = {}
    for ft in features:
        counts[ft["properties"]["t"]] = counts.get(ft["properties"]["t"], 0) + 1
    print(counts, f"{os.path.getsize(OUT) // 1024} KB")


if __name__ == "__main__":
    main()
