# Rucksack — Conditions pillar (snow safety)

Status: agreed design, 2026-11-28. Every decision below came out of a design interview; IDs (D-xx) are stable so later documents can refer to them.

This is the Conditions pillar of the Rucksack app — see [product.md](product.md) for the whole product. In the app, this is release 1, slice 1, and it feeds trip planning ([trips.md](trips.md)). The "personal use" scope in D-01 describes this pillar's first stage; the app's audience is set in P-03.

> **Rucksack is experimental and weather-model based. It is not an avalanche bulletin and has no field observations. You are responsible for your own decisions in the mountains.**

## 1. Goal

An objective-hazard screen for the major Greek mountain ranges in winter: it follows the season's weather and snow history for every range, so the user no longer has to check the weather by hand, and tells them when a visit is plainly a no-go before they even plan it.

- **D-01 — Public reasoning, personal use for now.** The site and the reasoning are public; the audience is the author. It is meant to grow into a full app (Android app, contributed observations — see backlog).
- **D-02 — Context.** Greece has no avalanche bulletin and no EAWS member service, and almost no high-altitude stations measure snow. The 25 Dec 2025 Vardousia avalanche (4 dead) is the reminder of the stakes.

## 2. Outputs

- **D-03 — Season overview.** A one-screen view of every range: per elevation band and per avalanche problem a status (no snow / green / amber / red) with a one-line reason. Refreshed on every model update.
- **D-04 — Briefing on demand.** For one mountain: the season's snow history so far (snowfall events, wind during and after each, warm spells and melt-freeze, rain on snow, cold clear spells), the forecast, and the assessment.
- **D-05 — Assessment format.** Weather facts **and** the EAWS avalanche problems (new snow, wind slab, persistent weak layer, wet snow, gliding snow) — likely or not, where (elevation and aspect) — with an estimated danger level 1–5 clearly marked as an estimate. Plus hazards other than avalanches: hard icy slopes, cornices, whiteout, wind chill, rain on snow.
- **D-06 — Language.** English, Greek place names.
- **D-07 — Delivery.** A public static website, readable on a phone. Android app later.
- **D-08 — Disclaimer.** Every page carries the notice at the top of this document.

## 3. Ranges and points

- **D-09 — Ranges (14).**
  - North: Olympus (Όλυμπος), Kaimaktsalan/Voras (Καϊμάκτσαλαν/Βόρας), Vermio (Βέρμιο), Falakro (Φαλακρό)
  - Pindus: Smolikas (Σμόλικας), Tymfi (Τύμφη), Vasilitsa (Βασιλίτσα), Tzoumerka (Τζουμέρκα)
  - Central: Vardousia (Βαρδούσια), Giona (Γκιώνα), Parnassos (Παρνασσός)
  - Peloponnese and Crete: Chelmos (Χελμός), Taygetos (Ταΰγετος), Lefka Ori (Λευκά Όρη)
- **D-10 — Elevation bands.** 2–3 per range (below treeline, treeline, alpine). Coordinates and elevations taken from a terrain model. Route-specific points can be added later.

## 4. Data

- **D-11 — Backbone: Open-Meteo.** The Historical Forecast API joins the first hours of every model run into a continuous record. It covers Greece, back to ~2021–22, with no real lag (verified on Olympus, 2026-11-28). The Forecast API gives the days ahead. Free for non-commercial use, CC BY 4.0, attribution required.
- **D-12 — Models.** ICON-EU (~7 km), ECMWF IFS 9 km plus IFS 0.25° (the 9 km lacks freezing level and pressure-level wind on this endpoint), and GFS (~13 km). ARPEGE and UKMO only as extra precipitation and wind estimates. Show the middle value and the spread; model disagreement is itself an input.
- **D-13 — Leaning cautious on smoothed ridges.** Temperature is adjusted to the band's elevation (the `elevation` parameter, 90 m terrain model); snowfall and wind are not. So:
  - ridge wind is read from the pressure level nearest the band (≈700 hPa alpine, ≈850 hPa lower), not the 10 m wind;
  - the wind-transport thresholds are set low;
  - each briefing states that totals above treeline are probably understated.
  - **Unvalidated assumption (bibliography T2-2):** no peer-reviewed study was found supporting upper-air wind as a stand-in for ridge-top wind. Briefings say "ridge wind estimated from the 700 hPa level (unvalidated)" until it is tested against the NOA Chelmos station (2,340 m), if access is granted, and against wind-slab days in the analogue regions (tier 4).
- **D-14 — No raw-weather archive.** What happened is kept permanently by the Historical Forecast API; what the forecast said 1–7 days earlier is kept by the Previous Runs API (from Jan 2024). We store only:
  1. what Rucksack said each day, with the rules version (needed to audit a public reasoning model);
  2. the resort reports;
  3. a local cache of downloaded weather, for reproducible test runs.
- **D-15 — Resort reports.** snowreport.gr (compiled daily from resort staff): snow depth by elevation, snow quality, last snowfall, lifts, base weather.
  - Read 2–3 times a day, after the ~16:30 resort update.
  - The job identifies itself clearly when it fetches.
  - Credit "reference from snowreport.gr" (allowed by their copyright page; robots.txt allows a personal fetcher).
  - The Parnassos ski centre page is the backup once it is updated for the season.
  - Used as real observations and as a check against the models.
- **D-16 — Other observations.**
  - NOAA IMS daily snow cover: automatic, no account.
  - Copernicus HR-S&I fractional snow cover and wet-snow layers: automatic, free account needed.
  - NOA Chelmos 2,340 m station: only if its public page needs no login.
  - Webcams: links only, until the owners agree.
- **D-17 — Not used.** Windy (paid API, no ECMWF, no history, no scraping), OpenSnow (partner-only), alpineconditions.com (built on Open-Meteo anyway), aggregators (stale Greek data).

## 5. Reasoning model (v1)

- **D-18 — Rules in code, no AI interpretation.** Deterministic, inspectable rules compute the indicators and the assessment.
- **D-19 — Rules written together and cited.** Process:
  1. Build the bibliography together (core standards first: EAWS danger scale, matrix and problem definitions; the Conceptual Model of Avalanche Hazard, Statham et al. 2018; SLF publications; then one set of papers per mechanism).
  2. One rule session per problem, in this order: new snow → wind slab → wet snow → persistent weak layer → gliding snow → hazards other than avalanches.
  3. Each rule has an ID, the problem it feeds, inputs, thresholds, and a written reason with sources. You approve each one.
  4. Following the EAWS workflow, the rules estimate snowpack stability, frequency and avalanche size for each problem, and the danger level is read from the EAWS Matrix (2025). See [bibliography.md](bibliography.md), tier 1.
- **D-20 — Thresholds in a settings file**, adjustable without code changes.
- **D-21 — Every flag explains itself:** the rules that fired, the data that triggered them, and why. Example: *"WS-02 fired: 14 h of 700 hPa wind at 12–18 m/s from NW during 35 cm of new snow → loading SE–S at 2,000 m and up. Why: …"*
- **D-22 — Wind loading from ridge-top wind.** For each hour: falling or recent loose snow, wind strong enough to move it, and its direction give the downwind (lee) slopes being loaded. The result is a loading compass per mountain and band. Post-storm wind that strips windward slopes and loads lee ones is tracked too. It flags direction and how strong the loading is, not slope-by-slope amounts.
- **D-23 — Simple snow model, with layers and crusts.** A lightweight model gives snow depth, density and days since the surface last changed. It is the system's memory of the snowpack until SNOWPACK arrives. Used by the rules, and later by ML. **Superseded if the D-35 trial passes:** SNOWPACK then becomes the version-1 snow model and this one a quick backup and cross-check.
  - It must track **layers**, because the Greek weak layers form around crusts (Vardousia), which a depth-only model can't see (bibliography T2-1).
  - Built from published pieces: rain/snow/sleet split (`JENNINGS-2018`, `DING-2014`), new-snow density (`HEDSTROM-1998`, `LEHNING-2002`), settling (`ASCHAUER-2023` SWE2HS or `ANDERSON-1976`), melt from temperature and radiation (`HOCK-2003`), liquid water and refreezing (`SALORANTA-2012`).
  - It records **crust events** (melt–freeze, rain on snow, freezing rain) and **faceting windows** (cold, clear spells after a crust; strong gradients in thin snow), which feed the persistent-weak-layer rules.
  - Checked against Greek snow-cover data (`ALEXOPOULOS-2026`), the FSM benchmark (`ESSERY-2015`) and the Vardousia sequence.
- **D-35 — Reuse before rebuild: SNOWPACK through the AWSOME chain (T2-5, agreed 2026-11-30).** No product forecasts avalanches for Greece, but the building blocks are open:
  - **SLF SNOWPACK 3.7.0 + MeteoIO** (LGPL-3.0; ready-built Windows installer and Linux `.deb`; about 10 s per point-season).
  - **AWSOME** (Tyrol avalanche warning service, also NVE Norway; https://gitlab.com/avalanche-warning; AGPL-3.0): `opensmeteo` (Open-Meteo → SNOWPACK input), `openavy` (runs with a flat site plus N/E/S/W virtual slopes and wind drift), `snowpacktools` (AVAPRO avalanche problems after Reuter et al. 2022; instability indices).
  - **Swiss instability model** (Mayer et al. 2022, MIT).

  Chain: Open-Meteo → MeteoIO → SNOWPACK → avalanche problems and instability → **EAWS matrix and explanations (ours: nobody has published this step)**.
  - **Trial first, on Vardousia:** 38.684 N 22.145 E at 2,000 and 2,300 m, flat plus N/E/S/W, 1 Oct–31 Dec 2025, Open-Meteo archive (ICON-EU, ECMWF). Variants: longwave estimated by MeteoIO from shortwave clearness vs from cloud cover, temperature and humidity; rain/snow line +1.2 °C (SNOWPACK default) vs −0.5 °C (`BELLAIRE-2013`). **Pass:** crusts on an icy base with facets around them under 20–30 cm of new snow on 24 Dec, and a persistent problem flagged on N–E slopes.
  - If it passes, SNOWPACK becomes the version-1 snow model (D-23 becomes the backup). If not, D-23 stands.
  - **Known gaps:** Open-Meteo has no downward longwave radiation; model precipitation bias is the largest error source in every NWP-driven study, and Canada rescales precipitation with observed snow depth (Horton & Haegeli 2022), which gives the snowreport.gr resort depths a second use (D-15).
  - **Explanations stay ours (D-21):** each flag cites the simulated layer, its properties and the rule applied to it.
  - **Licence consequence:** Rucksack's code becomes AGPL-3.0 (T2-6, P-11).
  - **Contact:** the AWSOME team, before building on their work (T2-7, [contacts.md](contacts.md)).
  - **Trial outcome (2026-11-30): provisional pass.** At 2,300 m, 6 of 8 variants produce the accident's structure (new-snow slab on facets on a crust or ice); none at 2,000 m. Closest: ECMWF, longwave from shortwave clearness, +1.2 °C rain/snow line, with several crusts and facets between them on N and E. Misses: slab too light (85–117 kg/m³), possibly too thick; AVAPRO not yet run. Details: [case-studies/vardousia-2025.md](case-studies/vardousia-2025.md).
  - **Adopted provisionally as the version-1 snow model,** running both ECMWF and ICON-EU, longwave from shortwave, +1.2 °C as the starting setup. Every one of these choices is an open or testing assumption ([assumptions.md](assumptions.md), A-05–A-14) and none is final until accepted there. D-23 becomes the backup.
  - **Next, in order:** AVAPRO on the trial output; slab density and deposition dates for 24 Dec; Chelmos 2022 and bulletin days in comparison regions (D-24).
- **D-37 — More AWSOME tools, adopted in order (AW-1, agreed 2026-11-30).** All AGPL-3.0, from https://gitlab.com/avalanche-warning; each enters [assumptions.md](assumptions.md) and is tested on Vardousia before it is trusted.
  1. **`punstable` + `pwl`** (layer instability probability after Mayer et al. 2022; persistent weak layers anywhere in the profile): re-run Vardousia, test A-22 and A-15.
  2. **The Tirol operational setup** (`universal/recipes`): longwave generated inside SNOWPACK from cloud cover (CLD), 38° virtual slopes, as a ninth variant; tests A-08, A-13. **Done 2026-12-01:** it reproduces Vardousia as well as the best existing variant (weak layer at 37–39 cm on N/E, against the ECT at 40 cm), with more flags elsewhere; slope angle 30° vs 38° barely matters. It joins the six passing variants for the M1 test, and is not adopted as the default (one case, A-24).
  3. **`aggregation`** (representative profiles per band, Herla et al. 2021) for the matrix step.
  4. **CAAML v6 as the snow-pit format of the observations app, with `Caamofile`** so observed pits can start SNOWPACK runs (O-18).
  5. Later: `avapra` + `terragrids` (route terrain), `pwet` (wet snow), `incidents` (real events).

  Not available from AWSOME: an EAWS Matrix → danger-level step (ours to write; `qmah` has useful size and depth logic but is research code with bugs), the NVE SNOWPACK branch for wind drift, precipitation bias correction, bulletin archive tools.
- **D-36 — Assumptions register (agreed 2026-11-30).** Every assumption is recorded in [assumptions.md](assumptions.md) with its evidence, test and status (`open` → `testing` → `accepted` / `rejected`). Nothing becomes part of the rule system on an assumption that isn't accepted; acceptance needs the listed test, never a single case. Rules cite the assumption IDs they depend on, and briefings mark anything resting on an unaccepted assumption as "unvalidated".
- **D-39 — Expert sign-off on the full rule list (agreed 2026-12-01).** No candidate rule is dropped along the way, M1 included: test results are recorded as evidence, not used to discard. When all tests are finished, every candidate rule (each with its assumptions, test results and the model signal that fires it) goes on one list to experts for a final OK. Only rules they approve enter the rule system. This replaces the author's keep/change/drop review of M1–M14 ([sources/avalanche-safety-greece.md](sources/avalanche-safety-greece.md), section 2): all of them stay candidates until the expert review.

## 6. Testing

How the model is tested and tuned, the benchmarks, and a log of every test: [model-testing.md](model-testing.md).

- **D-24 — Bulletin comparison.** The identical pipeline runs on points in regions with expert bulletins: Apennines (IT-MeteoMont), Slovenia (ARSO), Romania (ANM), Pyrenees (ICGC, AEMET), Andorra, and Corsica if it is in the feed. Labels come from the EAWS CAAMLv6 archive at `static.avalanche.report/eaws_bulletins/` (daily, from 2021-01-25; parser pyAvaCore). Compare avalanche problems first, danger level second.
- **D-25 — Success measure.** Not missing dangerous days: on days rated 3 or higher, did we show amber or red? Accept more false alarms to keep misses low. Overall agreement is reported too.
- **D-26 — Threshold tuning.** The test data proposes threshold changes ("lowering X catches N more days for M extra false alarms"); the user approves each. No opaque model decides on its own.
- **D-27 — Greek accidents are case studies, not statistics.**
  - Vardousia 25 Dec 2025: the reference Greek test case. The technical report is public (published by EOOA, widely covered in the news); case study: [case-studies/vardousia-2025.md](case-studies/vardousia-2025.md).
  - Chelmos 5–6 Feb 2022 (mechanism unclear).
  - Olympus 28 Jan 2021 and Vasilitsa Jan 2021 (at the edge of the archive).
  - Extra details from the user as needed.
- **D-38 — Release gate for the public danger layer (agreed 2026-12-01).** Until every condition below holds, the danger layer is shown only to reviewers and verified observers (O-19).

  | | Condition | Pass mark |
  |---|---|---|
  | G1 | Dangerous days caught: comparison-region days rated 3 or higher on which we show 3 or higher | at least 85% |
  | G2 | Overall agreement: exact level / within one level | at least 55% / at least 90% |
  | G3 | Each avalanche problem scored separately (hits and false alarms); a problem that fails stays out of the public layer | per problem |
  | G4 | No region collapses: leave-one-region-out, G1 in every region | at least 75% |
  | G5 | Greek cases: Vardousia flagged (persistent problem on N–E, level 3 or higher); the other cases plausible; ASG problems and aspects matched on most bulletin days | reviewed by the author |
  | G6 | Every assumption behind a public rule is `accepted` (D-36) | all |
  | G7 | Disclaimer, lawyer check (O-09), published realistic expectations (D-28) | done |

  - **Staged opening:** problems go public one at a time as each passes G1–G6 (e.g. new snow and wind slab first), with the layer marked as partial.
  - **Phases:**
    1. **Development MVP:** a small group of well-trained IFMGA guides uses the app and sees the experimental layer; their observations and feedback drive development.
    2. **Before any wider release:** the system must scale and be safe for the public; **every benchmark above is re-run, strictly**, on the then-current pipeline and data, before the public sees a danger level.
- **D-28 — Realistic expectations, published.** Research models with dense stations and SNOWPACK match Swiss danger levels 70–78% of the time. A rules-only system on coarse grids should expect about 55–65%, and weakest on persistent weak layers. The site states this.

## 7. Running and publishing

- **D-29 — Scheduled job on GitHub Actions**, every 3 hours (model updates: ICON-EU every 3 h, ECMWF and GFS every 6 h). It reads resort reports, recomputes the assessment, logs it, and rebuilds the site.
- **D-30 — Public repository and site.** Licences: CC BY 4.0 for the rules, the reasoning and the docs; AGPL-3.0 for the code (changed from MIT, see D-35 and P-11). Attribution for Open-Meteo, snowreport.gr and every EAWS bulletin provider.
- **D-31 — Tech stack.** Python for the science side. Everything else is decided once the whole project is in view.

## 8. Roadmap

- **v1:** data pipeline, simple snow model, rules (built from the bibliography), test harness, overview and briefings, static site.
- **v2:** SNOWPACK physics on Open-Meteo data (needs a converter to SMET/MeteoIO). Also the way in to the open Swiss models (D-33).
- **v3:** machine learning. See section 9.

See [backlog.md](backlog.md) for everything parked.

## 9. Machine learning (v3, to be explored)

Starting proposals, to be settled in v3:

- **D-32 — Option A: our own model**, following Eiselt & Graversen 2025 (northern Norway: gridded reanalysis plus a simple snow model, random forest, about 76% on level 1–2 vs 3+). Trained on the D-24 regions with Open-Meteo inputs from the same pipeline.
- **D-33 — Option B: the Swiss models through SNOWPACK.**
  - Pérez-Guillén et al. 2022/2025 danger-level random forest (live code at gitlabext.wsl.ch/perezg/deapsnow_live_v1).
  - Mayer et al. 2022 instability model.
  - RAvaFcast (Zenodo 10521973, CC BY).

  All need SNOWPACK features, so they depend on v2.
- **D-34 — Compare A and B** (and both together) on the same test harness.
- Proposals carried from the interview:
  - ML as a second opinion next to the rules, with disagreements highlighted; the rules stay authoritative.
  - Explainable models only (tree-based, SHAP per prediction).
  - Train on other regions' bulletins, use Greek accidents only for testing.
  - The avalanche service as an input, a test that leaves one region out each time, whole-season splits, never random.
  - Targets in order: danger 1–2 vs 3+, then one yes/no model per avalanche problem (Horton et al. 2020 style), exact level last.

## 10. Key sources found during design

- Open-Meteo: Historical Forecast API https://open-meteo.com/en/docs/historical-forecast-api · Previous Runs API https://open-meteo.com/en/docs/previous-runs-api · terms https://open-meteo.com/en/terms
- snowreport.gr https://snowreport.gr/snowreporten.html · copyright https://snowreport.gr/copyright.htm
- Copernicus snow https://land.copernicus.eu/api/en/products/snow/fractional-snow-cover · NOAA IMS https://usicecenter.gov/Products/ImsData
- NOA Chelmos station https://www.iersd.noa.gr/WeatherOnLine/s_Helmos/meteo_tableEN.html
- EAWS bulletin archive https://static.avalanche.report/eaws_bulletins/ · pyAvaCore https://gitlab.com/albina-euregio/pyAvaCore
- Bibliography of the rules: [bibliography.md](bibliography.md)
- Vardousia report coverage https://www.tovima.com/society/technical-report-sheds-light-on-deadly-avalanche-in-the-vardousia-mountains
- Pérez-Guillén et al. 2022 https://nhess.copernicus.org/articles/22/2031/2022/ · 2025 https://nhess.copernicus.org/articles/25/1331/2025/
- Mayer et al. 2022 https://tc.copernicus.org/articles/16/4593/2022/
- Maissen et al. 2024 (RAvaFcast) https://gmd.copernicus.org/articles/17/7569/2024/
- Horton, Towell & Haegeli 2020 https://nhess.copernicus.org/articles/20/3551/2020/
- Herla et al. 2024 https://nhess.copernicus.org/articles/24/2727/2024/
- Eiselt & Graversen 2025 https://tc.copernicus.org/articles/19/1849/2025/
- Techel et al. 2018 (cross-border label agreement) https://nhess.copernicus.org/articles/18/2697/2018/
- SNOWPACK https://snowpack.slf.ch/
