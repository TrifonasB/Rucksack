# Rucksack — assumptions register

Every assumption the Conditions pillar makes, with the evidence for it, how it will be tested, and its status. Decision D-36 ([conditions.md](conditions.md)) sets the policy:

- **Nothing becomes part of the rule system on an assumption that isn't accepted.** A rule or setting that depends on an assumption cites its ID (`[A-03]`).
- **Status ladder:** `open` (stated, untested) → `testing` (test planned or running) → `accepted` (evidence recorded below, with the test and its result) or `rejected` (with the reason, and what replaces it).
- **Accepting needs more than one case.** A single accident (for example Vardousia) can support an assumption but never accept it on its own. Acceptance needs the test listed in its row: comparison regions with bulletins (D-24), Greek observations, or several Greek cases.
- **While an assumption is `open` or `testing`,** anything that uses it is shown in briefings as "unvalidated", and the author approves its use explicitly (D-26).
- New assumptions are added here the moment they are made, in conversations, code or documents.

Last reviewed: 2026-11-30.

## Weather input

| ID | Assumption | Used in | Evidence so far | How to test | Status |
|---|---|---|---|---|---|
| A-01 | Open-Meteo's historical forecast (first hours of each run) is a usable record of what the weather actually was on Greek mountains | D-11, D-14, everything downstream | Standard practice; Open-Meteo's own description. No Greek mountain check | Compare with NOA Chelmos (2,340 m) and AUTh Olympus stations; resort weather stations (snowreport.gr) | open |
| A-02 | Open-Meteo's elevation correction gives the right 2 m temperature at the band elevation (lapse rate about 0.7 °C per 100 m, per its blog) | D-13, all temperature-driven processes | Open-Meteo docs; constant not confirmed in its source code. Vardousia report: about 0 °C at 2,000 m for 22–24 Dec 2025 (to compare) | Station comparisons as A-01; check the constant in Open-Meteo's source; compare with the Vardousia report's temperatures | open |
| A-03 | Upper-air wind (700 / 850 hPa) stands in for ridge-top wind where the 10 m model wind is smoothed out | D-13, D-22 (wind loading) | **No peer-reviewed support found** (tier-2 search). AROME studies report models underestimate exposed-ridge wind | Chelmos wind record (via NOA); wind-slab days in comparison regions (D-24) | open |
| A-04 | Model precipitation is understated on Greek summits, so totals above treeline lean low | D-13 | Weak: general orographic theory (`ROE-2005`); `STYLLAS-2018` shows strong local orographic effects above 700 m but has no summit data. **Counter-evidence:** `BELLAIRE-2013` found GEM15 *over*-estimated precipitation in Canada | Resort snow depths (snowreport.gr) against SNOWPACK depths; Chelmos station precipitation; Alexopoulos 2026 snow-cover data | open |
| A-05 | ECMWF IFS fits Greek mountains better than ICON-EU | Choice of default model | Vardousia trial: ECMWF reproduced the layering better (one case). **Counter-evidence:** HNMS verification finds ICON slightly better on 2 m temperature (lowland stations) | Run both on all Greek cases and comparison regions; keep both and show the spread until then (D-12) | testing |
| A-06 | Open-Meteo's `soil_temperature_6cm` (or 0 °C when missing) is an adequate ground boundary for SNOWPACK | Trial setup | None; openavy's default | Sensitivity run with a constant 0 °C ground temperature; compare early-season melt | open |

## Snow model (SNOWPACK through AWSOME)

| ID | Assumption | Used in | Evidence so far | How to test | Status |
|---|---|---|---|---|---|
| A-07 | SNOWPACK driven by Open-Meteo reproduces the layering that matters (crusts, facets, slabs) on Greek mountains | D-35 | `BELLAIRE-2013` (Canada, GEM15): crusts detected 65–77%, surface hoar 89–100%. **Vardousia trial (2026-11-30): slab on facets on crust at 2,300 m in 6 of 8 variants** (one case) | Chelmos 2022; more Greek cases; resort snow profiles if any; comparison regions (D-24) | testing (provisional pass) |
| A-08 | Downward longwave estimated by MeteoIO from shortwave clearness (Omstedt) is good enough; Open-Meteo has none | D-35 | Vardousia trial: the shortwave method produced more faceting and matched better than the cloud-cover method. Known weakness at night (`BELLAIRE-2013`, MeteoIO docs) | Compare both methods across more cases; compare with measured longwave if a Greek station has it; check night-time faceting against observations | testing |
| A-09 | The rain/snow line for Greek mountains is about +1.2 °C (SNOWPACK default) rather than −0.5 °C | D-35, rain-crust rules | Vardousia trial: −0.5 °C turned most of the storm into rain at 2,000 m and put a crust inside the new snow; +1.2 °C fitted better (one case). `BELLAIRE-2013` found −0.5 °C best in Canada; `JENNINGS-2018`: 50% threshold averages 1.0 °C, range −0.4 to 2.4 °C | Resort reports of rain vs snow; more cases; consider a humidity-based method (`JENNINGS-2018`) instead of one fixed line | testing |
| A-10 | SNOWPACK's new-snow density is right for Greek storms | D-35, slab cohesion | **Counter-evidence:** Vardousia trial gave 85–117 kg/m³ for the 24 Dec slab; the report describes heavy, moist snow | Check humidity and wind inputs for 24 Dec; compare density options (`LEHNING-2002`, `HEDSTROM-1998`); resort reports of snow quality | testing (failing on Vardousia) |
| A-11 | Running each aspect separately, without snow blown from windward to lee slopes, is acceptable for now | Trial setup | Forced by SNOWPACK 3.7.0 (the AWSOME wind-drift mode needs the NVE branch). Vardousia report: wind was secondary there | Build the NVE branch or a newer release and compare; wind-slab cases | open |
| A-12 | Starting the snowpack from bare ground on 1 October is safe (Greek summits are snow-free in early autumn) | Trial setup | `STYLLAS-2018`: Olympus snow accumulation starts late Oct / early Nov; permanent snow only in the Megala Kazania cirque | Check satellite snow cover (NOAA IMS) on 1 Oct each season | open |
| A-13 | Virtual slopes of 30° represent avalanche terrain on each aspect | Trial setup | openavy default; EAWS "steep" begins about 30°. Vardousia slid on 27–29° | Sensitivity runs at 28° and 38° | open |
| A-14 | The AWSOME settings, adapted to SNOWPACK 3.7.0 / MeteoIO 2.11 (no duplicate-time filter, older precipitation-summing syntax), behave like AWSOME's operational setup | Trial setup | Runs complete without errors | Ask the AWSOME team (contacts.md); compare with a run on their current MeteoIO | open |

## Avalanche problems and danger

| ID | Assumption | Used in | Evidence so far | How to test | Status |
|---|---|---|---|---|---|
| A-15 | AVAPRO's problem rules (Alpine, Reuter et al. 2022, operationally adapted) identify problems correctly on Greek snowpacks | D-35 | **Vardousia (2026-11-30): partial.** In the two ECMWF shortwave variants it flags a triggerable slab at 2,300 m on N and E on 25 Dec, but as *new snow*, not *persistent*: it checks only about 10 cm around the old surface for persistent grains, and the facets lay deeper under older snow. Most other variants flag nothing | Comparison regions (D-24); more Greek cases; compare with candidate rule A-22 | testing (partly failing) |
| A-22 | A persistent weak-layer problem should be flagged when faceted grains (FC, DH, FCxr) lie on or between crusts anywhere under a slab, not only at the old snow surface | Candidate rule for the persistent weak-layer session | Vardousia: the report's facets lay between crusts under the slab; SNOWPACK reproduced the structure; AVAPRO's surface-only window missed it. **Trial (2026-11-30), with `punstable` ≥ 0.77:** a persistent weak layer on N at 2,300 m in 7 of 8 variants, on E in 2, on S in 0; uppermost at about 37–43 cm on N/E, matching the report's ECT fracture at 40 cm. One case | Apply to comparison-region days with expert-flagged persistent problems, and to days without; count hits and false alarms before accepting | testing |
| A-16 | The EAWS Matrix, and the Swiss numbers behind the rules (new-snow amounts per level from `SCHWEIZER-2021`, frequency classes from `TECHEL-2020`), transfer to Greece | D-19, rule sessions | They are European standards; Swiss data | Comparison regions closest to Greece (D-24); Greek snow-climate classification (T2-4) | open |
| A-17 | Bulletins from comparison regions (Apennines, Pyrenees, Slovenia, Romania) are valid test labels for a Greek system | D-24 | Same EAWS standards; but labels differ across borders (`TECHEL-2018`) | Leave-one-region-out tests; snow-climate matching (T2-4) | open |
| A-18 | Wind-transport thresholds measured on Canadian prairies (`LI-1997`: 7.7 m/s dry, 9.9 m/s wet at 10 m) apply on Greek ridges | Wind-slab rules | Prairie data; the authors note large scatter (±2 m/s) | Wind-slab days in comparison regions; combine with A-03 tests | open |
| A-19 | Thin crusts in Greek snowpacks get facets mainly by near-surface faceting on clear nights and below-crust vapour, not by the "dry snow on a wet layer" mechanism | Weak-layer rules | Inference from `JAMIESON-2006` (thin crusts grew no DW facets) and the Vardousia layering | SNOWPACK runs with diagnostics (temperature gradients, clear nights) on Vardousia and other cases | open |
| A-20 | Snow depths reported by ski resorts can correct model precipitation (as Canada does with observed depths) | D-15, D-35 | `HORTON` & Haegeli 2022 (Canada) | One season of snowreport.gr depths against SNOWPACK depths at resort points | open |

| A-23 | The Swiss layer-instability model (`punstable`, Mayer et al. 2022; threshold about 0.77) and `pwl` find persistent weak layers correctly in SNOWPACK runs driven by Open-Meteo for Greece | D-37 | Trained on Swiss station-driven SNOWPACK; tested by AWSOME against 40 seasons of their output. **Vardousia (2026-11-30):** with the persistent-grain condition, flags the weak layer on N/E at the right depth, not on S. **Counter-signal:** gives fresh new snow 0.7–0.86 everywhere, so it can't be used without the grain condition | Comparison regions (bulletin persistent-problem days vs others); more Greek cases | testing |
| A-24 | AWSOME's Tirol operational setup (longwave from cloud cover inside SNOWPACK, 38° slopes, their filters) suits Greek runs | D-37 | Operational in Tyrol | Ninth Vardousia variant against the eight existing; comparison regions | open |
| A-25 | The bulletins of Avalanche Safety in Greece (ANENA-certified guides, 2024–2026) are usable test labels for Greek days: danger level, problems, aspects, elevations ([sources/avalanche-safety-greece.md](sources/avalanche-safety-greece.md)) | D-24, rule sessions | 19 labelled posts; EAWS terms from 2026. **Caveats:** one team's desk forecasts for all of Greece, irregular, no pits published; one level (1 Feb 2026) was disputed with field data and the authors agreed specific slopes were nearer 3 | Compare with reported avalanches (Stefani 2024, Gerontovrachos and Gomarostalo 2026), resort bulletins (Kalavrita, Parnassos) and observations; ask the authors which bulletins rested on field visits | open |

## Terrain

| ID | Assumption | Used in | Evidence so far | How to test | Status |
|---|---|---|---|---|---|
| A-21 | The Copernicus 30 m elevation model's slope angles are good enough to mark steep terrain, if 27–30° is also flagged when weak layers are active | T-05, B6 | Known to smooth steep terrain; Vardousia slope measured at 27–29° | Compare with the Cadastre 5 m model (if licensed) and with known slope angles on Greek routes | open |

## Change log

- 2026-11-30 — Register created with A-01 to A-21; A-05, A-07–A-10 moved to `testing` by the Vardousia trial.
- 2026-11-30 — AVAPRO run on the Vardousia trial: A-15 to `testing` (partly failing); A-22 added (candidate whole-profile persistent-layer rule).
- 2026-11-30 — `punstable` whole-profile search on the Vardousia trial: A-22 and A-23 to `testing` (promising, one case).
- 2026-12-01 — A-25 added: Avalanche Safety in Greece bulletins as Greek test labels; their 14 described mechanisms (M1–M14) are candidate rules awaiting review.
