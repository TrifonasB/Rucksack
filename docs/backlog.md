# Rucksack — backlog

Decision IDs refer to [design.md](design.md).

## Next up

1. **Bibliography, built together** (D-19). Core standards first, then papers per mechanism. Sources: ISSW proceedings archive, NHESS, Cold Regions Science and Technology, Annals of Glaciology, SLF and EAWS publications. Open access only. Each entry: what it claims, its numbers, where they apply.
2. Rule sessions, one avalanche problem at a time (D-19).

## v1 to do

- Pick coordinates and elevations for 2–3 bands on each of the 14 ranges (D-09, D-10).
- Open-Meteo client and local cache (D-11, D-12, D-14). Check whether ECMWF IFS 0.25° provides freezing level and pressure-level wind on the Historical Forecast API.
- Simple snow model (D-23).
- Rules engine with a thresholds settings file and explanations (D-18 – D-22).
- snowreport.gr reader (D-15); Parnassos ski centre page as backup.
- NOAA IMS and Copernicus snow cover readers (D-16). **User:** create a free Copernicus account.
- Test harness: EAWS archive reader, analogue-region points, scoring (D-24 – D-26).
- Greek case studies (D-27). **User:** obtain the Vardousia 2025 technical report from EOOA or its authors.
- Overview, briefings, static site, disclaimer (D-03 – D-08).
- GitHub Actions schedule (D-29).
- Add LICENSE files: MIT for code, CC BY 4.0 for docs and rules (D-30).
- Choose the rest of the tech stack (D-31).

## v2 — SNOWPACK (keep track of this one)

- Run SLF SNOWPACK on Open-Meteo data. Needs a converter to SMET / MeteoIO; no existing Open-Meteo adapter was found. Watch radiation inputs and rain/snow split.
- Layer-by-layer snowpack: buried weak layers (the Vardousia type), wet snow, drift.
- AWSOME (an open operational wrapper around SNOWPACK) as a reference.
- Opens the way to the Swiss ML models (D-33).

## v3 — Machine learning

- Explore and compare options A (own model, Norway method) and B (Swiss models through SNOWPACK) — D-32 – D-34.
- Settle the parked proposals in design.md section 9.

## Later

- Android app (D-07).
- Contributor app: mountaineers submit field observations (place, elevation, aspect, cracking, whumpfing, crusts, surface hoar, recent avalanches, photos).
- Ask NOA for data access to the meteo.gr station network.
- Webcam archiving, with permission from snowreport.gr and the camera owners.
- Alerts when a mountain turns red or a storm starts loading slopes.
- Route- and couloir-specific points.
