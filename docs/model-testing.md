# Rucksack — how the conditions model is tested and tuned

This page explains how the conditions model is tested, what each test taught us, and where it stands. Detailed results stay in the linked case studies and sources. Rules for the process are set in [conditions.md](conditions.md): D-36 (assumptions), D-38 (release gate) and D-39 (expert sign-off).

## 1. What "training" means here

Rucksack doesn't train a statistical model (machine learning is version 3, D-32–D-34). It runs a **physical snowpack model** (SNOWPACK) on weather-model data, then applies **readable rules** to its output. "Training" means three things:

1. **Choosing the setup**: weather model, longwave method, rain/snow line, slope angle. We keep the setups that reproduce real snowpacks.
2. **Setting thresholds**: for example punstable ≥ 0.77, or 30 cm of new snow. They come from the literature first and change only when a test shows why (D-26).
3. **Building the rule list**: each mechanism becomes a candidate rule with an assumption ID. Tests add evidence. **No candidate is dropped along the way** (D-39); experts give the final OK.

Ground rules for every test:
- **Criteria are fixed before the run** and written in the script header. A change made after seeing results is labelled *post-hoc* in the write-up.
- **One case never accepts anything** (D-36). A single case can move an assumption to `testing`, never to `accepted`.
- **Every result is recorded,** including failures and crashes.

## 2. The pipeline

| Step | What happens | Tools | Assumptions it rests on |
|---|---|---|---|
| **1. Get weather** | Hourly data from Open-Meteo's historical-forecast API (ICON-EU, ECMWF IFS) at each point, with the band `elevation` so temperatures are corrected to 2,000 or 2,300 m. Cached on disk. | `urllib`, the cache in `runs/…/cache` | A-01, A-02, A-04, A-05 |
| **2. Pre-process** | Write one SMET input per slope: temperature, humidity, precipitation, wind, shortwave radiation, and either clear-sky longwave input or cloud transmissivity (`TAU_CLD`, Tirol). Generate SNOWPACK settings with `openavy`, patched for SNOWPACK 3.7.0 / MeteoIO 2.11 (rain/snow line, precipitation accumulation, resampling syntax). Start from bare ground on 1 October. | AWSOME `openavy`, `trial/vardousia_trial.py` | A-06, A-08, A-09, A-12, A-14 |
| **3. Simulate** | SNOWPACK 3.7.0 on virtual slopes (30°, Tirol 38°) per aspect and elevation, each slope separately (no wind transfer, A-11). Output: hourly layer profiles (`.pro`) and time series. | SNOWPACK, `vardousia_tirol.run_snowpack` | A-07, A-10, A-11, A-13 |
| **4. Analyse** | Read the profiles at a fixed time (09:00 UTC) and compute signals: layer sequence (crusts, facets, slab), layer instability (`punstable`), avalanche problems (`AVAPRO`), and the candidate-rule signals (M1–M14, A-22). | AWSOME `snowpacktools`, `punstable`, `pwl`; our scripts in `trial/` | A-15, A-22, A-23 |
| **5. Compare** | Set the signals against a benchmark (section 3) and record hits, misses and false alarms per variant, slope and date. | `--report` modes of the scripts | A-25 (and A-17 for comparison regions) |

**Variants:** each test runs several setups side by side, because no setup is known to be right for Greece. The spread between them is itself a result: where variants disagree, the answer depends on an uncertain input.

## 3. Benchmarks: the real data we test against

| Benchmark | What it gives | Used in | Limits |
|---|---|---|---|
| **Vardousia accident, 25 Dec 2025** ([case study](case-studies/vardousia-2025.md)) | Observed pits 48 h after: slab 4F, two 1–2 cm crusts with facets above and below, a 10–20 cm ice bed, ECTP 11 at 40 cm on E, N and E aspects at 2,140–2,300 m; the weather before | Tests 1–4 | One case; observations 48 h late |
| **Avalanche Safety in Greece bulletins, 2024–2026** ([source](sources/avalanche-safety-greece.md), A-25) | 19 posts: problems, aspects, elevations, levels and the mechanisms behind them; observed avalanches on 4 dates | Tests 5–6 | Desk forecasts by one team; irregular; no pits published |
| *Planned:* EAWS bulletins of comparison regions (D-24) | Daily expert problems and levels in the Apennines, Slovenia, Romania, the Pyrenees, Andorra | Release gate G1–G4 | Not Greece (A-17) |
| **Parnassos (Gerontovrachos) avalanche, 6 Apr 2026** ([case study](case-studies/parnassos-2026.md)) | Confirmed by the author: large natural slab in a spring warm spell (ASG level 4, wet snow); date and place | Test 6 (M3, M14) | No pits; aspect, elevation, size and exact time still unknown |
| **Olympus avalanche, 28 Jan 2021** ([case study](case-studies/olympus-2021.md)) | Press report (Ethnos): two ski-mountaineers killed, release about 1,950 m; fire service describes glossy icy old snow under fresh snow after warm–cold swings, midday warmth | To run (M1 / A-26, M3) | No pit, aspect or size; second-hand conditions; the weather archive may not cover the start of the season |
| **Chelmos avalanche, 5 Feb 2022** ([case study](case-studies/chelmos-2022.md)) | Mountain guides' chronicle (HMGA): three climbers killed, avalanche triggered on their descent near the Styx falls; warm (+7 °C), icy slopes | To run (M3, M1 / A-26, A-22); inside the archive | No pit, aspect, elevation or size |
| *Planned:* other Greek cases (D-27) | Chelmos 2022, Olympus 2021, Vasilitsa 2021 | Case studies | Less documented |
| *Planned:* stations and resorts | NOA Chelmos and AUTh Olympus stations; snowreport.gr depths | A-01, A-02, A-04, A-20 | Access to be arranged |
| *Planned:* field observations | The observations app (O-01 on), IFMGA guides in the development MVP (D-38) | All rules | Not built yet |

## 4. How one test iteration works

1. **Question.** One assumption or mechanism, stated so it can fail. Example: "does SNOWPACK grow facets at the crust on the M1 dates?"
2. **Plan.** Points, dates, variants and the criterion, agreed with the author and fixed in the script header.
3. **Run.** Get the data, pre-process and simulate. Crashes are rerun station by station and reported, never hidden.
4. **Analyse.** Use the script's `--report` and, for single profiles, `--detail`.
5. **Record.**
   - The result goes in the case study or source file.
   - The evidence and status go in [assumptions.md](assumptions.md).
   - The decisions go in conditions.md.
   - A line goes in the test log below.
   - Then commit.
6. **Adjust.**
   - Drop variants that fail. This is a setting, not a rule: candidate rules are never dropped.
   - Propose threshold changes with their trade-off (D-26).
   - Open the next question.

## 5. Test log

| # | Date | Question | Setup | Result | What it taught us / what changed |
|---|---|---|---|---|---|
| 1 | 2026-11-30 | Can SNOWPACK on Open-Meteo reproduce the Vardousia layering? | 8 variants (ICON-EU / ECMWF × longwave from shortwave or cloud × rain line +1.2 / −0.5 °C); flat + N/E/S/W at 2,000 and 2,300 m; 1 Oct – 25 Dec | Slab on facets on a crust at 2,300 m in **6 of 8** variants, none at 2,000 m. Best: **ECMWF, longwave from shortwave, +1.2 °C**. Slab too light (85–117 kg/m³) | Provisional pass (D-35). The −0.5 °C line fails with ECMWF. Our cloud longwave formula faceted too little. A-05, A-07–A-10 to `testing`; A-10 failing |
| 2 | 2026-11-30 | Does AVAPRO name the right problem? | AVAPRO on test 1, 20–27 Dec | Right day, slopes and elevation in the 2 best variants, **but labelled new snow, not persistent** | AVAPRO only looks about 10 cm around the old surface (A-15, partly failing). Led to test 3 |
| 3 | 2026-11-30 | Does a whole-profile search find the weak layer? | `punstable` ≥ 0.77 on persistent grains, every layer | Weak layer at **37–43 cm on N and E** (field ECT: 40 cm); never on S | Candidate rule **A-22**. `punstable` alone flags all new snow, so the grain condition is required (A-23) |
| 4 | 2026-12-01 | Does AWSOME's operational Tirol setup do better? Does the slope angle matter? | Tirol settings (ECMWF, cloud cover via MeteoIO, 38°); best variant at 38° | Tirol: **exactly 2 crusts**, weak layer at 37–39 cm; also flags 2,000 m, where nothing was observed. 38° changes almost nothing | Tirol joins the shortlist. The cloud-cover failure was our formula, not cloud cover (A-08). A-13, A-24 to `testing` |
| 5 | 2026-12-01 | M1: is "new snow on an ice crust" just facets at the crust (A-22)? | 7 variants; Olympus, Tymfi, Vardousia; N/NE/E at 2,000 and 2,300 m; 4 bulletin dates; facets within 3 cm of the crust | Fresh crust under new snow: facets at **6 of 64** slope-points. Old crusts carry facets | M1 is its own rule, kept as **A-26**. *Post-hoc:* the "new snow ≤ 7 days" condition was added after the first run. SNOWPACK crashes on Olympus 2,000 m with ICON −0.5 °C |
| 5b | 2026-12-02 | What does the model show at the Chelmos 2022 release area? | ECMWF and Tirol (ICON-EU has no 2021-22 data), N slopes at 2,000 and 2,300 m, 5 Feb 2022 | All 4 profiles: a 30–40 cm slab on facets, most unstable at 37–42 cm (punstable 0.83–0.93): a persistent weak layer. No wet snow, no fresh crust, no wind loading | Supports A-22 / A-23 on a second Greek case (no pit, so unverified). The "icy" surface in the chronicle isn't in the model. ICON-EU archive doesn't reach 2021-22 |
| 6 | 2026-12-01 – 12-03 | Do the other ASG mechanisms fire on their bulletin days, and how often on other days? | 3 variants (ECMWF, ICON-EU, Tirol); 6 mountains × 8 aspects × 2 elevations; 3 full seasons; signals M1–M7, M14, A-22, and M5r (ASG's "over 50 cm in 12 h", added 2026-12-02 before any signals were computed) ([script header](../trial/asg_mechanisms.py)); 19 bulletin days | **Useful:** M5, M5r, M6, M14 fire rarely overall and strongly on their days. **Too common to warn alone:** M1, M3, M7, A-22 (a third of all slope-days). **Dead:** M4 (≈ 0 % everywhere). Parnassos 6 Apr 2026 matches the bulletin (details below) | First hit/base-rate numbers per mechanism; M4 needs a new signal; M1/M3/A-22 need combining conditions. Run note: SNOWPACK 3.7.0 numerical errors on 6 setups; reruns slope by slope keep the profiles up to the error |
| 7 | 2026-12-03 | Wind slab (M4): is the 10 m wind the reason it never fires? | M4 rule unchanged, four wind sources: 10 m wind, 10 m gusts, ICON-EU free-air wind at slope height, ICON-EU 700 hPa; method and pass criteria fixed beforehand ([method](#test-7-method-wind-slab-fixed-2026-12-03-before-any-results), [script](../trial/wind_slab.py)); 15 bulletin days | **No source passes** (needs ≥ 50 % on bulletin days; best 25–29 %). But the **hypothesis holds**: 10 m wind after snow is 4 m/s at the median, free-air wind 12 m/s. With free-air wind (W2), M4 fires on **11 %** of slope-days and **36 % vs 16 %** on named vs other aspects. The remaining failure is the **"≥ 5 mm of new snow in 72 h" condition**: 6 of 15 bulletin days have almost none | W2 replaces 10 m wind as the M4 candidate (A-18, A-27). Next: snow available for transport instead of new snow only, and real drift in SNOWPACK (test 7b). The fixed criterion 1 was too strict on "all aspects" bulletins (details below) |
| 7b | 2026-12-03 | Wind slab: does simulated snow drift (SNOWPACK virtual slopes) mark ASG's wind-slab periods, including old drifts? | ECMWF and ICON-EU; 6 mountains × 3 seasons × 2 elevations × 8 aspects; drift driven by ICON-EU free-air wind; surplus of young snow against test 6; scored over each bulletin's valid period ([method](#test-7b-method-simulated-snow-drift-fixed-2026-12-03-before-the-full-run), [script](../trial/drift_run.py)) | **No signal passes.** Drift is **precise but insensitive**: fires on 1–2 % of slope-days, 21 vs 6 % on named vs other aspects, 2.5× chance, but hits only 23 % of bulletin periods. Catches old drifts plus warming in Jan 2026. W2 scored the same way: **64 % (chance 34 %)**, just short of twice chance. 31 of 144 runs broke when slopes went bare; 109 kept in full, 25 cut short, 10 dropped | Stock SNOWPACK 3.7.0 can drift (A-11). Bare windward ridges are realistic; the break is the flaw (A-28). Live runs must let slopes go bare and build up again. W2 is the stronger candidate, drift a possible aspect check; both need new labels (details below) |
| 7c | 2026-12-03 – 12-04 | Wind slab: does drift fire more on bulletin periods with a warmer switch (+1.2 °C) and stronger wind (W2 or 700 hPa)? | Test 7b's setup, two drift winds side by side, continuous runner; **post-hoc on the same 15 bulletins** ([method](#test-7c-method-drift-with-a-warmer-switch-and-stronger-wind-fixed-2026-12-03-before-the-run)) | **No signal passes.** Warmer switch alone: WSf 27 % (chance 11 %). 700 hPa wind: WSf **42 % (chance 22 %)**, fire rate 5 %; the signal grows everywhere, staying about 2× chance. W3 catches the storm-forecast bulletins and the Jan 2026 old-drift + warming period (WSow 67 %, chance 14 %). W2 rule unchanged at 62–63 % | Stronger wind trades precision for reach; no more tuning on these labels. Candidate: W2 trigger + drift as aspect check, on new labels (details below) |
| 8 | 2026-12-04 | Can drift runs survive slopes going bare, by running in 7-day pieces with a bare reset under 1 cm? | Test 7b's setup (0 °C switch, W2, ECMWF and ICON-EU, 144 runs); chunked runner v4 with 1 cm / 5 cm resets and drift-free days as the last fallback ([method](#test-8-method-slopes-that-go-bare-and-build-up-again-fixed-2026-12-04-before-the-run), [script](../trial/drift_run.py)) | **Fails criterion 3.** Runs survive: **139 of 144** complete (7b: 113), 6 drift-free days of 30,432, 81 resets removing 84 cm in all, largest 4.3 cm. But the depth agrees with 7b within 0.5 cm on only **55 %** of slope-days (needs 99 %). Runs with no reset at all agree no better (53 %), and differences start at piece boundaries, on the flat field too: **a SNOWPACK 3.7.0 restart from its saved state doesn't continue the season exactly** | The resets are harmless in size (A-29), but piecing itself changes the snowpack (A-30, failing). The runner isn't live-ready and 7c is not rerun with it. Next: find what the restart loses, before any new runner (details below) |
| 8b | 2026-12-04 | Is SNOWPACK repeatable, and what does a restart lose? | Smolikas 2023, ECMWF, 2,300 m, flat + 4 slopes, 2 Oct – 1 Dec; continuous twice, with and without saved state, and one restart on 6 Nov; drift on and off ([method](#test-8b-method-single-slope-restart-check-fixed-2026-12-04-before-the-run), [script](../trial/restart_check.py)) | **Repeatable:** identical runs give identical output, and saving state changes nothing. **Restart not exact:** identical for 4.8 days, then at the first snowfall the restarted run's first layer has ~0.8 kg/m² less mass (2.62 vs 3.34 cm), with drift on and off; up to 4 cm by 1 Dec | Earlier tests (all continuous runs) are unaffected. The restart drops precipitation SNOWPACK holds in memory (A-30). Next: restart only where a run breaks |
| 8c | 2026-12-04 – 12-05 | Can drift runs survive slopes going bare by restarting only where a run breaks? | Test 7b's setup (0 °C switch, W2, ECMWF and ICON-EU, 144 runs); runner v5: one run per season, restarted from the break day with a 1 cm reset, a 5 cm reset, or a drift-free day ([method](#test-8c-method-restart-only-where-a-run-breaks-fixed-2026-12-04-before-the-run), [script](../trial/drift_run.py)) | **Passes all three criteria.** **139 of 144** runs complete (needs 137); 25 drift-free days of 30,432 (0.08 %); the 82 runs that were clean in 7b need no restart and match 7b **exactly** on all 86,605 slope-days. 84 runs never restart, the rest at most 3 times; 14.5 % of slope-days come after a restart; 74 resets remove 144.5 cm in all, largest 4.8 cm. The 5 failures are all ICON-EU spring silent crashes | v5 is the drift runner for live runs. Restarts stay rare, so A-30's cost is limited to days after a restart, which get flagged. Runner fixes during the run: SNOWPACK can hang after an error, and Windows standby counted toward the time limit (details below) |
| EU-1d | 2026-12-10 | European round 1, development: how do the signals do against EAWS bulletins in Greece-like regions, and which M3 version goes forward? | 2021-22; 47 micro-regions (FR Pyrenees and Corsica, ES, Catalonia, Aran, Andorra, RO, SI, Italian Apennines) at their highest point, 8 aspects at 2,000 m (+ 2,300 m where the region reaches it); ECMWF and Tirol ([method](#european-phase-method-fixed-2026-12-06-before-any-european-bulletin-is-read), [scripts](../trial/eu_round.py)) | **No signal passes.** 4,820 region-setup-days scored. Danger headline: a signal fires on **94 %** of level-3+ days but also **80 %** of level-1 days (needs ≤ half). Only M3a, M3c and M5 meet criterion 2 (hit ≥ 2× guard); none reaches 50 % hits. **M3c chosen** (24 % hits, 12 % guard; named aspects 24 vs 2 %) | Versions frozen for round 1's test: M1d, M3c, M7a, the rest unchanged. The signal set fires too widely to separate danger levels; M1d and M7a cut the fire rate but not toward the bulletin's problems (details below) |
| EU-1t | 2026-12-11 | European round 1, test: do the frozen versions hold on an unseen season? | 2022-23, same 47 regions and setups, versions frozen in `bef5208` before the bulletins were downloaded; scored once ([details](#european-round-1-test-season-2022-23-2026-12-11)) | **No signal passes.** 10,456 region-setup-days scored (Italian regions included). Danger headline: **91 %** of level-3+ days, **61 %** of level-1 days (needs ≤ half). M5, M5r and M6 meet criterion 2; none reaches 50 % hits. **M3c doesn't hold:** 18 % hits vs 12 % guard (development 24 vs 12 %), named aspects 10 vs 5 % | Wet snow's aspect agreement was partly the development season. M6 (42 vs 19 %) is the clearest signal on unseen data. No signal is fit to warn alone. Next: round 2 (develop 2022-23, test 2023-24, ICON-EU added) |
| EU-2t | 2026-12-12 | European round 2, test: do the same versions (M3 re-picked on 2021-23, M3c again) hold on 2023-24, with ICON-EU added? | 2023-24, 47 regions, ECMWF, Tirol and ICON-EU; frozen in `b8c8684` before the bulletins were downloaded; scored once ([details](#european-round-2-test-season-2023-24-2026-12-12)) | **No signal passes.** 15,929 region-setup-days. Danger headline: **90 %** of level-3+ days, **48 %** of level-1 days: fails by a hair (needs ≤ 45 %). M5, M5r, M6 meet criterion 2 again, none reaches 50 % hits. M3c 22 vs 15 %, named aspects 19 vs 11 %. 110 slope-runs stopped early; ICON-EU lost a whole elevation in 8 regions | Three seasons agree: M5 and M6 are the only signals that fire clearly more on their days; M1d, M7a and M14 don't. The headline is closing in (level 1: 80 → 61 → 48 %). ICON-EU fires least and alone separates danger levels (83 / 31 %), but its runs are the most often cut short |
| EU-3d | 2026-12-27 | European round 3, development: on 2021-24 pooled, which M3 version, and which headline set separates danger levels? | 2021-22 to 2023-24 pooled, 31,205 region-setup-days; 7 headline variants ([details](#european-round-3-freeze-2026-12-27-before-the-2024-25-bulletins-are-downloaded)) | **M3c again** (21 vs 13 %). Headline without M1d, M7a, M14 (variant B): **84 / 39 %, passes** pooled; the full set gives 91 / 56 % | Frozen for the 2024-25 test: variant B with M3c |
| EU-3t | 2026-12-28 | European round 3, test: does variant B with M3c hold on 2024-25? | 2024-25, 47 regions, ECMWF, Tirol and ICON-EU; frozen in `fb49d15` before the bulletins were downloaded; scored once ([details](#european-round-3-test-season-2024-25-2026-12-28)) | **No signal passes; the headline fails:** 78 % of level-3+ days, 41 % of level-1 days (18,495 region-setup-days). M5, M5r meet criterion 2 again; M6 no longer does (26 vs 24 %). M3c 20 vs 11 %, aspects 20 vs 5 %. 33 slope-runs stopped early (110 last season) | Variant B didn't carry over: level 3+ dropped under 80 % for the first time. M3c and M5 are the only signals that hold across seasons. Next: final freeze on 2021-25, then the 2025-26 gold test |
| EU-4d | 2026-12-28 | European final freeze: with misses counting more than false alarms (user), which headline goes to the gold test? | 2021-22 to 2024-25 pooled; 13 combinations, including setup roles and a core set ([details](#european-final-freeze-2026-12-28-before-the-2025-26-bulletins-are-downloaded)) | **Variant I** (round 3's signal set, any setup flags the region-day): **91 %** of level-3+ and **99 %** of level-4+ region-days flagged, **55 %** of level-1. Setup roles and the core set miss a third or more of level-3+ days | Frozen for the 2025-26 gold test with a conservative headline rule: level 3+ ≥ 90 %, level 4+ ≥ 98 %, level 1 at most two-thirds of level 3+ |
| EU-4r | 2026-12-28 | Runner check: does running each slope as its own SNOWPACK process give the stored output? | FR-65 2024-25, all three setups, slope by slope and the current runner rerun ([details](#european-final-freeze-2026-12-28-before-the-2025-26-bulletins-are-downloaded)) | **No.** Tirol identical; ECMWF and ICON-EU differ on 6 of 8 slopes (0.1-1 cm, flipping signals on 4-13 % of slope-days). The current runner reproduces itself exactly | Running a setup's slopes in one process changes the snow after the first slope (likely). Gold run keeps the current runner as fixed; a slope-by-slope rerun of 2021-25 follows the gold test |
| EU-G | 2026-12-29 | European gold test: does the frozen conservative headline (variant I) hold on 2025-26? | 2025-26, 44 regions, ECMWF, Tirol and ICON-EU, current runner; frozen in `e782e69` / `1253af4` before the bulletins were downloaded; scored once ([details](#european-gold-test-season-2025-26-2026-12-29)) | **Fails, narrowly:** level 3+ **88 %** (needs 90), level 4+ **98 %** (passes), level 1 **58.9 %** (needs ≤ 58.8). No signal passes; M5, M5r and M14 meet criterion 2. ICON-EU lost almost the whole season in FR-68 and at 2,300 m in ES-CT-L-02 | The European phase ends without a headline fit to warn on its own. M5 is the one signal that holds every season. No re-tuning on this season; next: slope-by-slope rerun of 2021-25, then the Greek 2026-27 application with the headline only as a prompt to look |
| EU-C1 | 2026-12-30 | Go / no-go: do off-the-shelf rules (AVAPRO as shipped; P77 or LWCi) do better than ours on 2025-26? | 2025-26 rerun slope by slope, all three setups; rules and go rule fixed beforehand; scored once ([details](#off-the-shelf-go--no-go-season-2025-26-2026-12-30)) | **No-go.** Ours 88 / 97.6 / 58 %, AVAPRO 97 / 100 / 68 %, literature 96 / 97 / 79 % (level 3+ / 4+ / 1); none passes, and each catch gain comes with more level-1 alarms | No full off-the-shelf rerun of 2021-24. Rule-set tuning continues on 2021-24 with the stored signals, holdouts kept out |
| 7c-v5 | 2026-12-05 | Does test 7c's result change when broken runs cover the full season (v5 runner)? | Test 7c unchanged (+1.2 °C switch, W2 and 700 hPa drift wind, 144 runs each), v5 runner; **post-hoc on the same 15 bulletins** ([method](#test-7c-v5-method-test-7c-rerun-with-the-v5-runner-fixed-2026-12-05-before-the-run)) | **Same result: no signal passes.** Runs in full: W2 139 (7c: 118), W3 136 (7c: 115); none dropped. WSf: W2 **27 % (chance 11 %)**, W3 **42 % (chance 21 %)**, as in 7c to the point. W2 rule 61–62 % (chance 34 %). 13–19 % of fired slope-days come after a restart | 7c's verdict didn't rest on the broken runs: the cut-short and drift-off runs didn't bias it. The candidate stands (W2 trigger, drift as aspect check), to be scored on 2026-27 with v5 |

### Test 6 in detail (2026-12-03)

Raw output: `runs/asg/report.md`; one mountain over a few days: `trial/asg_mechanisms.py --slice CASE/FIRST/LAST`. "Fire rate" = share of slope-days with snow, 1 Dec – 30 Apr, all mountains and variants; a signal is useful when it fires much more on its bulletin days than its fire rate.

| Signal | Fire rate 2023-24 / 24-25 / 25-26 | On its bulletin days | Reading |
|---|---|---|---|
| M1 new snow on an ice crust | 34 / 31 / 35 % | 83 % (6 Mar 24), 78 % (9 Jan 26), 21 % and **0 %** (1 Feb, 23 Jan 26 on the named aspects) | fires on a third of all days and no more on the named aspects: not a warning alone |
| M2 | 7 / 5 / 4 % | 43 % (12 Feb 24), mostly ICON | promising, one day |
| M3 wet snow / warming | 43 / 36 / 35 % | 94–100 % on spring days; 27 % on S vs 2 % other aspects (13 Jan 26) | right aspects, right season, but far too common: needs a strength or timing condition |
| M4 wind slab | 0 / 0 / 1 % | 0–12 % on 12 bulletin days | **dead: never fires**, though wind slab is ASG's most-named problem. It needs ≥ 3 h of 10 m wind ≥ 7.7 m/s (A-18) after snow starts. *Hypothesis, untested:* Open-Meteo's 10 m wind is for the smoothed model terrain, well below the ridges, and rarely reaches that speed. Test 7 checks the wind distribution and tries pressure-level (700 hPa) wind, defined before looking at results |
| M5 new snow | 5 / 9 / 14 % | 97 % (14 Jan 25), 75 % (3 Apr 26); 0 % on 4 other days | good when it fires; misses days when the snow fell outside the window or the model's precipitation is low |
| M5r ≥ 50 cm in 12 h | 1 / 1 / 3 % | 22 % (3 Apr 26: ECMWF and Tirol, not ICON), 3 % (14 Jan 25) | rare and specific, as ASG intends |
| M6 | 3 / 5 / 6 % | 33 % (27 Dec 24), 21 % (4 Jan 26) | good contrast |
| M7 | 43 / 36 / 45 % | 7 % on the named aspects vs 52 % on others (28 Mar 24) | inverted and too common: rewrite |
| M14 rain on snow | 13 / 16 / 13 % | 97 % (18 Apr 24) | good contrast |
| A-22 persistent weak layer | 18 / 26 / 32 % | 99 % on N/NE/NW vs 83 % elsewhere (23 Jan 26); 83 % (27 Dec 24); 0 % on spring days | finds the layers ASG names, but is on for a quarter to a third of the season: needs a trigger condition (new load, warming) to become a warning |

**Parnassos, 6 April 2026 (fatal avalanche, [case file](case-studies/parnassos-2026.md)).** ECMWF and Tirol: **≥ 50 cm in 12 h (M5r) on all 16 slopes on 2–4 April**, then **wet snow (M3) on all 16 slopes 4–7 April** (Tirol: 11–15 slopes, mostly E–S–W). ICON: no M5r, but rain on snow (M14) at 2,000 m and M3 everywhere. This is the bulletin's story (heavy snowfall, then warming, wet snow and slabs, all aspects). One case, no pit: support, not acceptance (D-36).

**Limits:** 19 bulletin days only; bulletins say when a mechanism applies, not when it doesn't, so the fire rate stands in for false alarms; ICON-EU starts in 2022-23. Next step is labelled days with and without each problem from the comparison regions (D-24).

### Weak-layer lifetimes (2026-12-04, descriptive, no pass criteria)

Asked by the user: does time heal weak layers, or do they stay all season? [Script](../trial/weak_layer_life.py), raw output `runs/asg-weak/report.md`. Test 6's ECMWF and ICON-EU runs, 1 Dec – 30 Apr, each persistent-grain layer tracked by its formation day.

- **The instability heals fast, the grains stay.**
  - A layer counts as unstable (A22, punstable ≥ 0.77) for a median 5 days. 90 % stop within a month, none lasts to the end of the season.
  - Median punstable falls from 0.79 to 0.53 after one week and to 0.35 after four.
  - The facet and depth-hoar grains themselves are still there 12+ weeks later.
- **A22's 22 % fire rate is many short-lived layers,** about 10 new ones per slope-season, mostly in their first week after burial. So A22 largely flags freshly buried weak layers, overlapping with the new-snow problem.
- **Grains and depth.** A22 layer-days are 49 % depth hoar, 43 % facets, 4 % surface hoar and 4 % rounding facets, under a median gradient of 5 K/m. The shallowest A22 layer is at a median of 44 cm; only 6 % are deeper than 100 cm. Dropping FCxr or adding a depth limit changes almost nothing.
- **"Active" conditions** (within 100 cm and buried ≤ 7 days, ≥ 10 cm new snow in 3 days, or wet or rain; placeholders): the fire rate falls from 22.5 % to 14.8 %, and the A22 bulletin days are mostly kept. New snow does most of the work.
- **Old grains woken up** (facets, depth hoar or surface hoar within 100 cm, buried > 14 days, any punstable, plus the same load or warming): present on 43 % of slope-days, woken on 20 %. On the persistent-layer bulletin days the old grains are there on the named aspects: 75 % on 6 Mar 24, 75 % on 27 Dec 24, 72 % on 23 Jan 26 and 75 % on 18 Mar 26. On 18 Mar 26, A22 shows 0 %.
- **Spring:** punstable-based A22 never fires on the spring bulletins (28 Mar 24, 18 Apr 24, 18 Mar 26), though ASG names persistent layers there. The model's facets are present but scored stable, and wetting of old facets isn't modelled as instability.

**Decision (user, 2026-12-04):** keep option A, punstable as in A22, for now. The question stays open for the final rule set (D-39): is punstable's fast healing realistic for Greek thin snowpacks, or should a persistent problem be judged from old grains plus a trigger (option B)? It will be settled with **snowpit reports from the app** (stability tests on old facet layers weeks after burial). Either way the fire rate stays at 15–20 %. Whether that's too high needs quiet days from the comparison regions (D-24).

### Test 7 method: wind slab (fixed 2026-12-03, before any results)

**Question.** Does M4 (wind slab) come alive with a wind that represents the ridges, and does it then fire on ASG's wind-slab days and rarely otherwise?

**Data.** Open-Meteo's archive has no upper-air wind for ECMWF IFS (all null), but ICON-EU has 850 and 700 hPa wind and geopotential height for all three seasons. So the upper-air wind comes from **ICON-EU for all three setups** (new assumption A-27); snowfall and the 10 m wind come from each setup's own model, as in test 6.

**Wind sources** (each used in the unchanged M4 rule):

| Source | What | Threshold |
|---|---|---|
| W0 | 10 m wind, own model (test 6 baseline) | 7.7 m/s (A-18) |
| W1 | 10 m gusts, own model | 11.5 m/s (7.7 × a gust factor of 1.5; assumption, secondary) |
| **W2 (primary)** | ICON-EU free-air wind at the slope's elevation: linear in height between 850 and 700 hPa, 700 hPa above that | 7.7 m/s (A-18) |
| W3 | ICON-EU 700 hPa wind (about 3,000 m) | 7.7 m/s (A-18) |

**Rule (unchanged from M4).** ≥ 5 mm of snow in the 72 h before 09:00, ≥ 3 h of wind ≥ threshold at or after the first snow hour, slope within 67.5° of the lee (vector-mean direction of those hours + 180°). Slope-days with snow only, as in test 6.

**Part A (descriptive).** Wind on the 12 wind-slab bulletin days: highest wind after the first snow hour and hours above threshold, per source, against the same numbers on all snow days of the season.

**Part B (pass criteria, fixed now).** A source passes if all three hold:
1. it fires on ≥ 50 % of slope-points on the M4 bulletin days (on the named aspects where ASG named them, otherwise overall), pooled;
2. its fire rate over all slope-days with snow, 1 Dec – 30 Apr, is ≤ 20 %;
3. where ASG named aspects, the share firing on the named aspects is higher than on the others, pooled.

W2 at 7.7 m/s is the candidate. W0, W1 and W3 are reported for comparison. A threshold sweep (5, 7.7, 10, 12.5, 15 m/s) on W2 is reported but is descriptive only: a threshold picked from it would be post-hoc, and would need a fresh test (comparison regions, D-24).

### Test 7 in detail (2026-12-03)

Raw output: `runs/asg/wind_slab.md`. Pass criteria as fixed: 1. ≥ 50 % on bulletin days; 2. fire rate ≤ 20 %; 3. named aspects > others.

| Source | 1. Bulletin days | 2. Fire rate | 3. Named vs other | Pass |
|---|---|---|---|---|
| W0 10 m wind, 7.7 m/s (test 6) | 1 % | 0.5 % | 4 vs 1 % | no |
| W1 10 m gusts, 11.5 m/s | 29 % | 12.6 % | 47 vs 13 % | no (1) |
| **W2 free-air wind at slope height, 7.7 m/s** | 25 % | 11.0 % | 36 vs 16 % | no (1) |
| W3 700 hPa, 7.7 m/s | 28 % | 14.6 % | 40 vs 17 % | no (1) |

**What failed, and why.**
- **The wind source (hypothesis confirmed).** On snow days, the highest 10 m wind after the snow starts is 4.0 m/s at the median and 7.2 m/s at the 90th percentile. So 7.7 m/s almost never happens at 10 m. The free-air wind at slope height is 11.9 m/s at the median.
- **The new-snow condition.** The rule needs ≥ 5 mm of snow in the 72 h before. Six of the 15 bulletin days have a median of 0–3 mm, and the rule can't fire on them: 15 Feb 2024, 18 Apr 2024, 29 Nov 2024, 14 Jan 2026, 18 Mar 2026 and 20 Apr 2026. ASG names wind slab on these days for drifting of older snow, or for snow that fell earlier. On the snowy bulletin days, W2 fires strongly on the named aspects: 92 % (12 Feb 24), 77 % (4 Jan 26), 57 % (9 Jan 26) and 53 % (28 Mar 24), against 12–26 % on the others. 1 Feb 2026 has no aspect contrast (39 vs 37 %).
- **A flaw in criterion 1, found after the run.** M4 fires only on slopes within 67.5° of the lee, which is 3 of 8 aspects. On "all aspects" bulletins it can therefore reach at most about 37.5 %, and 7 of the 15 bulletins are of that kind. Criterion 1 stays as fixed (fail). The next test scores "all aspects" bulletins against the lee aspects only.
- **Free-air wind still separates the days.** Its median is 14.1 m/s on bulletin days against 11.9 m/s on all snow days, so the separation is modest. Speed alone won't do it; the snow available to blow matters.

Threshold sweep for W2: the fire rate falls from 14 % at 5 m/s to 3 % at 15 m/s, and bulletin-day hits fall faster. There's no sign that a higher threshold helps. This is descriptive only.

**Next (test 7b, method to be fixed first):** drifting needs loose snow, not only new snow. Two parts:
- (a) a weather-plus-profile rule: free-air wind with dry, low-density surface snow on the windward side, taken from the SNOWPACK profile;
- (b) a real drift simulation: SNOWPACK with virtual slopes, where snow eroded on the windward slope is deposited on the lee slope (`NUMBER_SLOPES = 5`, AWSOME openavy `wind_drift=True`), driven by the free-air wind. It's documented for the NVE branch. First check whether stock 3.7.0 runs it (A-11).

### Test 7b method: simulated snow drift (fixed 2026-12-03, before the full run)

**Question.** If SNOWPACK moves snow from windward to lee slopes, driven by ridge-level wind, does the drifted snow mark ASG's wind-slab periods, including old drifts that persist ([the three kinds of wind-slab bulletin](sources/avalanche-safety-greece.md))?

**Feasibility probe** ([`trial/drift_probe.py`](../trial/drift_probe.py); Vardousia 2,300 m, ECMWF, 1 Dec 2025 – 15 Jan 2026):
- Stock SNOWPACK 3.7.0 runs virtual slopes with `SNOW_EROSION = TRUE` and `SNOW_REDISTRIBUTION = TRUE`. The NVE-branch values `REDEPOSIT` / `ADVANCED` are rejected.
- With the January westerlies, the E slope grows to 146 cm (100 cm without drift) and the W slope is stripped from 37 cm to 0.
- Drifted snow is deposited light, about 75 kg/m³ (A-10), and the profile doesn't mark it as drifted.

**Setup.**
- Models: ECMWF (`ecmwf_ifs_iswr_p1.2`) and ICON-EU (`icon_eu_iswr_p1.2`). Same settings as test 6, plus drift.
- 6 mountains, 3 seasons, 2,000 and 2,300 m.
- Each elevation runs twice as a flat station plus 4 virtual slopes at 30°: once facing N/E/S/W, once facing NE/SE/SW/NW. In the second run the wind direction fed to the drift code is turned by −45°, so the windward and lee pairs line up.
- Drift wind: ICON-EU free-air wind at the slope's elevation (test 7 W2) as `VW_DRIFT`, and its direction as `DW`. The 10 m wind still drives the energy balance.
- **No drift when the air is at or above 0 °C** (`VW_DRIFT = 0`). Wet snow doesn't drift (`LI-1997`). *Added after a smoke run on Vardousia 2025-26 and before any signal was computed:* in that run, 4 of 8 setups crashed silently (access violation) between 2 March and 24 April, during daytime melt, which would have cut the spring bulletins.
- **Crash retries** (also added before any signal was computed). With the dry-only rule, 2 of 8 still crashed (30 Nov and 31 Mar). After a crash, drift is switched off from 6 h before to 3 h after the last hour written, and the run is repeated. If it crashes at the same hour again, the window widens to 96 h, 384 h and then 1,536 h before. At most 5 retries; a run that still fails keeps its profiles up to the crash, as in test 6. Each run's `done` file lists the crash hours and the total calm hours.

**Signals** (per slope and day, read at 09:00). The surplus is the thickness of snow younger than N days on the slope in the drift run, minus the same in test 6's run without drift (same model and slope):
- **WSf (fresh drift):** surplus of snow ≤ 3 days old ≥ 10 cm.
- **WSo (drift still there):** surplus of snow ≤ 14 days old ≥ 20 cm.
- Reported only: WSo on a day with liquid water in the top 50 cm ≥ 1 % (M3), for "old drifts plus warming".

**Scoring** over each bulletin's valid period, not only the post date. The valid period runs from the post date (or the stated start) to the stated end, or 3 days where none is stated (ASG's own 1–3 days). A slope hits if the signal fires on any day of the period. Where ASG named aspects: named against others. Where ASG named none: the share of mountain-elevation-model points where at least one aspect fires.

**Pass criteria, per signal:**
1. ≥ 50 % hits on the bulletin periods, pooled, and at least twice the hit share of all periods of the same length, 1 Dec – 30 Apr;
2. daily fire rate on slope-days with snow ≤ 20 %;
3. named aspects > other aspects, pooled.

Test 7's weather rule (W2) is scored the same way for comparison.

**Broken runs** (rule fixed 2026-12-03 after the full run finished and before any signal was computed; chosen by the user, option 1). Of 144 runs, 31 failed: 22 stopped on a SNOWPACK error (mostly "temperature out of bound", also vapour transport and water-content errors), 9 still crashed silently after 5 retries. The failures follow erosion stripping a slope to a few millimetres. A bare windward ridge is realistic in Greece (user's field knowledge, A-28); SNOWPACK just can't handle the change to bare ground. Rule:
- A failed run is scored only on days **before the day it broke** (its profiles up to then are valid).
- A run with **more than 400 h of drift switched off** in all is dropped: it is no longer a drift run.
- The report lists, per mountain and model, the runs kept in full, cut short (with the date) and dropped.

Not done: keeping a minimum snow depth on windward slopes to avoid the crash. That would hold snow on ridges that are really bare.

### Test 7b in detail (2026-12-03)

Raw output: `runs/asg-drift/report.md`. 403 bulletin points (slope or mountain-elevation-model points with snow in the valid period); 63,381 slope-days with snow.

**Runs kept.** 109 in full, 25 cut short, 10 dropped for more than 400 h of drift off (Olympus 6, Smolikas 2, Tymfi 1, Vardousia 1; 6 of them had also failed). Olympus is thin: 10 of 24 runs in full. Chelmos is almost complete (23 of 24 in full).

| Signal | 1. Bulletin periods (chance) | 2. Daily fire rate | 3. Named vs other | Pass |
|---|---|---|---|---|
| WSf fresh drift (≥ 10 cm surplus, ≤ 3 days) | 23 % (chance 9 %) | 1.6 % | 21 vs 6 % | no (1) |
| WSo drift still there (≥ 20 cm surplus, ≤ 14 days) | 13 % (chance 5 %) | 1.0 % | 13 vs 2 % | no (1) |
| WSow WSo + wet surface (reported only) | 2 % (chance 1 %) | 0.1 % | 2 vs 1 % | no |
| W2 test 7 weather rule, same scoring | 64 % (chance 34 %) | 12.1 % | 58 vs 22 % | no (1: 1.9× chance, needs 2×) |

**Reading.**
- **The simulated drift is precise but insensitive.** It fires on 1–2 % of slope-days, mostly on the named aspects, at 2.5 times the chance rate. But it catches only a quarter of the bulletin periods.
- **By kind of bulletin** ([sources](sources/avalanche-safety-greece.md)):
  - *Fresh drifts:* 44 % on the named aspects against 10 % on others (9 Jan 2026), 25 % (12 Feb 2024), 29 % (8 Dec 2024), 13 % (1 Feb 2026).
  - *Old drifts that persist:* 13–17 Jan 2026 works. WSo fires at 50 % (chance 13 %), and WSow, drifts plus warming, at 21 % (chance 4 %), which is ASG's reactivation story. 4–6 Jan 2026: WSf 59 % on E against 11 % elsewhere. 15–20 Feb 2024: nothing fires, not even W2; the model has no drift on N/NE then. 20–22 Apr 2026: only 4 points with snow left, none fire.
  - *Forecast of a coming storm:* 29 Nov – 2 Dec 2024 works (WSf 54 %, chance 9 %). 19–22 Mar 2025 and 18–20 Mar 2026: almost nothing. 3–6 Apr 2026: below chance.
- **The weather rule W2 nearly passes when scored over the valid period.** It reaches 64 % against 25 % in test 7, from scoring over the valid period and per point for "all aspects" bulletins. It misses criterion 1 only on the twice-chance part (64 % against 68 % needed). Criteria 2 and 3 pass.
- **Possible reasons the drift fires so little** (hypotheses, not tested):
  1. No drift at or above 0 °C. Many Greek snowfalls at 2,000 m are near 0 °C, so drift is switched off during them.
  2. The 10 cm and 20 cm surplus thresholds.
  3. One lee slope per wind direction (A-28).
  4. Late-season days lost to broken runs.

  Changing any of these now would be tuning on the same bulletins.

**Diagnostics after the result** (descriptive, prompted by the user; [script](../trial/wind_diag.py), `runs/asg-drift/wind_diag.md`):
- **The 0 °C switch removed a large share of the drift.** Of the hours with W2 ≥ 7.7 m/s and snowfall in the 72 h before, it switched off 21 % (ECMWF) and 31 % (ICON-EU) at 2,300 m, and 39 % and 55 % at 2,000 m. Inside bulletin periods: 15–63 %.
- **The model wind at slope height is too weak for the high mountains.** The user's field experience is Beaufort 10 (≥ 24.5 m/s) many times a season. W2 reaches it on 0.3 days a season at 2,300 m (median 5.7 m/s, highest 31 m/s, mostly 20–24 m/s). Only the 700 hPa wind (13.7 days a season) and ICON-EU's 10 m gusts (19 days) get there. W2 is an hourly mean of free air from a ~7 km model, with no ridge speed-up, so it likely underestimates ridge-crest wind. Drift grows steeply with wind speed, so this also cuts the simulated drift. There's no station data yet to settle it (A-27).

### Test 8 method: slopes that go bare and build up again (fixed 2026-12-04, before the run)

**Why.** Live runs must let a slope melt out or be blown bare, then build up again from later snowfall (user, 2026-12-03). Test 7b's drift runs broke instead: 31 of 144.

**Evidence before the method** ([`trial/crash_diag.py`](../trial/crash_diag.py), [`trial/restart_probe.py`](../trial/restart_probe.py)):
- At the last profile before each of the 31 breaks, the thinnest slope held under 1 cm in 24 runs and under 5 cm in 29. Usually it was a single sliver of snow 0–3 mm thick, mostly on the S or SW slope in spring or on the windward slope.
- SNOWPACK 3.7.0 itself handles a slope that melts out *completely*: in the probe, slopes went to zero layers and the run carried on.
- A run can be split into pieces: with `SNOW_WRITE` and the same folder for input and output state, the next run starts from the saved state. The `.pro` files are appended, not overwritten. 3.7.0 has no `-r` flag. A slope can be reset to bare ground by writing an empty state file with the same date.

**Runner** (`drift_run.py`, run version v4, chunked):
1. Run in **7-day pieces**. Before each piece, save the state and the `.pro` file sizes. Any slope with 0 < depth < **1 cm** is reset to bare ground (the "bare reset"), and the reset is logged with its depth.
2. If a piece breaks, restore the saved state and cut the `.pro` files back. Rerun the piece **day by day**, with the 1 cm bare reset at the start of each day.
3. If a day still breaks, restore that day and reset every slope under **5 cm**, then rerun it. If it breaks again, rerun that day **with drift switched off**. If it breaks even then, the run is marked FAILED at that day.
4. The `done` file lists every bare reset (date, slope, depth), every 5 cm reset and every day without drift.

**Acceptance check** (on test 7b's setup: 0 °C switch, slope-height wind, ECMWF and ICON-EU, 144 runs). The runner passes if all four hold:
1. **≥ 95 %** of runs (137 of 144) complete the season.
2. Days run without drift **≤ 1 %** of run-days.
3. **Piecing doesn't change the physics:** on the 113 runs that finished in test 7b, the 09:00 snow depth per slope agrees within **0.5 cm on ≥ 99 %** of slope-days.
4. Snow removed by resets is reported per run: number of resets, total depth removed, and the largest. It's descriptive, but any single reset over 5 cm is a fault to explain.

If it passes, the same runner reruns test 7c, and becomes the live setup. Test 7b's signals are rescored on the full seasons and reported next to the original, not instead of it.

### Test 8 in detail (2026-12-04)

Raw output: `runs/asg-drift-8/accept.md`, `run.log`, a `resets.json` per run. Smoke run first (Olympus 2025, 8 runs, all complete), then all 144.

| Criterion | Result | Pass |
|---|---|---|
| 1. ≥ 95 % of runs complete the season | 139 of 144 (97 %); test 7b: 113 | yes |
| 2. Days without drift ≤ 1 % of run-days | 6 of 30,432 (0.02 %) | yes |
| 3. 09:00 depth within 0.5 cm of test 7b on ≥ 99 % of slope-days | 55 % of 118,770 | **no** |
| 4. Resets (descriptive) | 81 resets, 84.3 cm removed in all, largest 4.3 cm; none over 5 cm | – |

**Failed runs (5):** four silent crashes (access violation) that drift-free days didn't cure, Olympus 2023 ICON-EU OLY2000R and OLY2300R, Chelmos 2023 and 2024 ECMWF CHE2300R; one numerical error (`Sum theta > 1`), Olympus 2024 ECMWF OLY2300R. Four of five are intercardinal (R) runs.

**Diagnostics after the result** (descriptive; [script](../trial/test8_diag.py), `runs/asg-drift-8/diag.md`):
- **The resets aren't the cause.** On the runs that are clean in both tests (no reset and no drift-free day in test 8; no drift-off hours in 7b), agreement is 53 %, no better than the rest (56 %). Not one of those 265 slopes stays within 0.5 cm all season.
- **The restart is.** The first difference falls on the first day of a 7-day piece on 99 of 265 slopes (about 38 expected at random) and within two days on 185. It shows on the flat field too, which has no drift: Smolikas 2023 ECMWF, 2,300 m, 15.5 against 19.1 cm on 11 Nov 2023. The largest differences reach 45 cm.
- So the method's evidence ("the next run starts from the saved state") showed that a restart *runs*, not that it gives the *same snowpack*. That was never checked before the full run.

**What it means.** The bare reset does its job: runs finish, and the snow it removes is small (A-29). But a SNOWPACK 3.7.0 run cut into pieces is a different model run from the continuous one, so the chunked runner can't be the live setup or the basis for rerunning 7c. Test 8 is closed as a fail. Changing the piece length or criterion 3 now would be tuning to this result.

**Next (each needs its method fixed first):**
1. Find what the restart loses: one slope, continuous against a single restart, comparing the saved `.sno` with the continuous run's layers at the same hour (precision of the written values, or state not written at all).
2. If it can't be made exact: restart only where a run actually breaks, from the last saved state before the break, so most of a season stays continuous. Judge it by the same criteria.

### Test 8b method: single-slope restart check (fixed 2026-12-04, before the run)

**Why.** Test 8 showed that a restarted run drifts away from the continuous one. Before any new runner, find out (a) whether SNOWPACK is even repeatable, since every earlier test rests on that, and (b) what the restart loses. The user asked for this check (2026-12-04).

**Which tests could be affected.** Only the test 8 runner and its probe restart SNOWPACK. Tests 1–7c ran each season in one go (checked in `trial/`: no other script sets `SNOW_WRITE`). So the restart flaw alone can't touch them. Non-repeatable runs would.

**Case.** Smolikas 2023-24, ECMWF, 2,300 m, flat + N/E/S/W (`SMO2300`), 2 Oct → 1 Dec 2023. It's a clean run in both tests (no reset, no drift-off hours), and it diverged on all five profiles, the flat field included, by 11 Nov. Restart point: **6 Nov 2023 00:00**, a test 8 piece boundary. The same test 8 settings are run twice: with drift (as in test 8), and with drift off (erosion and redistribution off).

**Runs per setting** ([script](../trial/restart_check.py), `runs/restart-check/`):
- **A0:** continuous, without `SNOW_WRITE` (test 7b's setup).
- **A1, A2:** continuous, with `SNOW_WRITE` (test 8's setup), run twice.
- **B:** to 6 Nov 00:00, then restarted from the written state to 1 Dec (as in test 8: no `-b` on the second leg).

**Checks, all on every hourly profile of the 5 `.pro` files** (element heights 0501, density 0502, temperature 0503):
1. **Repeatable:** A1 and A2 identical.
2. **Writing state is harmless:** A0 and A1 identical.
3. **Restart exact:** B identical to A1. If not, report the first hour and variable that differ, and the largest 09:00 depth difference by 1 Dec.
4. **Where it comes from** (descriptive): B's written `.sno` at 6 Nov against A1's profile at that hour (values, digits, header fields), and whether the first difference is in the first hour after the restart.

**Reading, fixed beforehand.**
- **1 or 2 fails:** SNOWPACK isn't repeatable in our setup. Every earlier comparison has a noise floor that must be measured before any result is trusted. Stop and report.
- **1 and 2 pass, 3 fails:** the restart loses or rounds state. Earlier continuous tests are unaffected. Fix or avoid the restart (test 8, Next 2).
- **1–3 pass:** test 8's divergence has another cause (the first piece's `-b`, or the reset code touching clean slopes). Look there before anything else.
- **Drift on vs off:** if only the drift setting diverges, the lost state is drift-specific.

### Test 8b in detail (2026-12-04)

Raw output: `runs/restart-check/report.md`. All 8 runs completed.

| Check | Drift on | Drift off |
|---|---|---|
| 1. Repeatable (A1 = A2) | **identical**, all 5 profiles, 1,441 hours | **identical** |
| 2. Writing state harmless (A0 = A1) | **identical** | **identical** |
| 3. Restart exact (B = A1) | no: first difference 10 Nov 19:00, all 5 profiles; by 1 Dec up to 3.4–4.0 cm at 09:00 | no: same hour; up to 1.4–2.8 cm |

**Reading** (as fixed beforehand: checks 1 and 2 pass, check 3 fails):
- **SNOWPACK is repeatable, and saving state changes nothing.** Every earlier test ran each season in one go, so none of them is affected by the restart flaw, and their comparisons have no hidden run-to-run noise.
- **The restart loses something that isn't in the state file, and it isn't drift-specific.** Nothing differs for 4.8 days after the restart. Then, at the first snowfall after it, the continuous run lays down a first layer of 3.34 cm and the restarted run 2.62 cm, at the same density (110.9 kg/m³): about 0.8 kg/m² more mass in the continuous run. From there the difference carries through the season, and drift amplifies it.

**Check 4, where it comes from** (descriptive). At the restart all five slopes were bare (`nSnowLayerData = 0`), so the state file had nothing to round, and its header is the same for both runs. Every precipitation hour from 2 Oct to 10 Nov 15:00 was above the rain line (+1.2 °C). So the missing mass is held in SNOWPACK's memory, not in a layer. The most likely candidate is the accumulated precipitation SNOWPACK keeps until it can form a new element, which the 3.7.0 state file doesn't store. Not confirmed in the source.

**What it means for test 8.** Each 7-day piece throws that held amount away. One restart moves the depth by a few cm here; test 8 has about 30 restarts a season, and drift turns small mass differences into different erosion and deposition, which explains differences up to 45 cm.

**Next (each needs its method fixed first).** Restart only where a run actually breaks (test 8, Next 2), so most runs never restart and the rest restart once or twice. Judge it by test 8's criteria, with the expectation that criterion 3 reflects only the runs that broke.

### Test 8c method: restart only where a run breaks (fixed 2026-12-04, before the run)

**Why.** Test 8b: a restart from saved state drops precipitation SNOWPACK holds in memory, so every restart costs some accuracy. Test 8 restarted about 30 times a season. Restarting only where a run actually breaks keeps most runs continuous. The user agreed to this approach (2026-12-04).

**Runner** (`drift_run.py`, run version v5, `--test 8c`, output `runs/asg-drift-8c/`). Test 7b's setup (0 °C switch, W2, ECMWF and ICON-EU, 144 runs), with `SNOW_WRITE` on (harmless, test 8b).
1. Run the season **in one go** from its start, as in test 7b.
2. If it breaks, the break hour is the last profile written. The **restart day** D is that hour's date at 00:00. Restore the state at the start of the current segment, and rerun the segment to D. The rerun gives the same profiles as before (SNOWPACK is repeatable, test 8b), and its state at D is written.
3. From D, try in order, each as one run from D to the season's end:
   1. reset every slope under **1 cm** to bare ground (skipped if no slope is under 1 cm);
   2. reset every slope under **5 cm** (skipped if it resets nothing more);
   3. the 5 cm reset, plus **no drift on day D**.

   A try that gets past day D is kept. If it breaks later, that's a new break, and step 2 repeats from D as the segment start. If all three break on day D, the run is marked FAILED at D. At most 20 breaks per run.
4. The `done` file lists every break, restart day, reset (slope, depth) and drift-free day; `resets.json` holds the same.

**Acceptance check** (`--test 8c --accept`, writes `runs/asg-drift-8c/accept.md`):
1. **≥ 95 %** of runs (137 of 144) complete the season.
2. Days without drift **≤ 1 %** of run-days.
3. **The runner changes nothing when nothing breaks:** every run that finished in test 7b without any drift-off hour (82 runs) and needs no restart here has 09:00 depths **identical** to test 7b on every slope-day. Also reported: how many of those 82 needed a restart (expected: none).
4. Descriptive: restarts per run (median, largest), the share of slope-days after a restart, and resets per run as in test 8. Any single reset over 5 cm is a fault to explain.

Test 8's criterion 3 isn't repeated. It compared against test 7b runs that had drift switched off for up to 6,148 h around crashes, where no exact match is expected. The cost of each restart is known from test 8b: a few cm of depth after it.

**If it passes:** v5 becomes the drift runner for live runs and reruns 7c. Test 7b is rescored on full seasons and reported next to the original. Days after a restart are flagged in the signals.

### Test 8c in detail (2026-12-05)

Raw output: `runs/asg-drift-8c/accept.md`; run logs `run.log`, `run2.log`, `run3.log` (the run was stopped and resumed twice, see below); per run `done` and `resets.json`.

| Criterion | Result | Pass |
|---|---|---|
| 1. ≥ 95 % of runs complete the season | 139 of 144 (97 %) | yes |
| 2. Days without drift ≤ 1 % of run-days | 25 of 30,432 (0.08 %) | yes |
| 3. Identical to test 7b where nothing breaks | 82 runs clean in 7b, none restarted here; 86,605 of 86,605 slope-days identical | yes |
| 4. Restarts and resets (descriptive) | median 0 restarts per run, largest 3, 84 runs with none; 14.5 % of slope-days after a restart; 74 resets, 144.5 cm removed, largest 4.8 cm, none over 5 cm | – |

**Failed runs** (all ICON-EU, all silent crashes, exit 3221225477, on a day none of the three tries gets past): Olympus 2023 OLY2300 and OLY2300R (2 Apr 2024), Olympus 2025 OLY2000 (29 Mar 2026), Parnassos 2023 PAR2300R (14 Feb 2024), Parnassos 2025 PAR2000R (27 Mar 2026). Rerun after the fixes below, each failed again on the same day: SNOWPACK is repeatable here too.

**Reading.**
- **The runner is exact where it doesn't need to act.** Criterion 3 shows the v5 runner (with `SNOW_WRITE` on) gives the same snowpack as the continuous v3 runner on every clean run.
- **Restarts are rare.** 84 of 144 runs never restart; test 8 restarted about 30 times a season. The restart's known cost (test 8b: ~0.8 kg/m² at the next snowfall, a few cm of depth after it) is limited to the 14.5 % of slope-days after a restart, and those days are flagged.
- **Resets stay small,** as in test 8: the largest is 4.8 cm, so the 5 cm limit is never hit.
- **Remaining failures are spring crashes** in ICON-EU runs, as in test 7b. A live run that crashes like this would fall back to running without drift for the rest of the season (to be fixed when the live runner is built).

**Runner fixes made during the run** (none changes a run's result; criterion 3 and the identical reruns confirm it):
1. **A rerun of a failed run left old state files in place** (`.haz` beside the fresh `.sno`), and SNOWPACK refused to start ("Inconsistent ProfileDate"). A rerun now removes them first. Only the one smoke-run failure was affected.
2. **SNOWPACK 3.7.0 can print an `[E]` error and then hang instead of exiting** (CPU time flat). The runner waited the full 2 h limit, then raised an error and wrote no result; the main loop hid these errors until the end. Now the runner kills SNOWPACK 30 s after an `[E]` line and treats it as a break, a time-out is a break instead of an exception, and a job error is printed and the run goes on.
3. **Windows Modern Standby counted toward the 2 h limit:** three runs that started just before the PC went into standby (10:18–12:41) were killed on waking. The runner now asks Windows to stay awake while it runs (`SetThreadExecutionState`; ends with the process). Those three were rerun and completed.

**Next (fixed in the method):** rerun 7c with v5, and rescore 7b on full seasons next to the original.

### Test 7c-v5 method: test 7c rerun with the v5 runner (fixed 2026-12-05, before the run)

**Why.** Test 8c's method: once v5 passes, it reruns 7c. The user asked for the run (2026-12-05). In 7c, broken runs were cut short at the break, dropped, or kept going by switching drift off for hours around a crash (v3). With v5 almost every run covers the full season, with drift on except on whole drift-free days.

**Same as test 7c, nothing else changed:** setup (ECMWF and ICON-EU, 6 mountains × 3 seasons × 2 elevations × 2 slope sets), the +1.2 °C switch, two drift winds side by side (`--test 7c-W2-v5`, `--test 7c-W3-v5`; outputs `runs/asg-drift-7c-W2-v5/`, `runs/asg-drift-7c-W3-v5/`), signals (WSf, WSo, WSow, W2), scoring over each bulletin's valid period, and pass criteria (≥ 50 % of bulletin periods and ≥ 2× chance; daily fire rate ≤ 20 %; named aspects above other aspects). The broken-run rule applies unchanged: a run that still fails counts only before the day it broke. **Still post-hoc on the same 15 bulletins:** a pass stays provisional until the 2026-27 season.

**Added, descriptive only:** every slope-day from a run's first restart on is flagged `restarted`, and the report gives the share of each signal's fired slope-days that are flagged. Scoring doesn't use the flag.

**Reported:** each wind's result next to the original 7c, and the runs kept (full, cut short, dropped) for both.

### Test 7c-v5 in detail (2026-12-05)

Raw output: `runs/asg-drift-7c-W2-v5/report.md`, `runs/asg-drift-7c-W3-v5/report.md`; run logs `run.log` in each. The run went through without a stop: no hangs, no runner errors.

**Runs kept.**

| | 7c-W2 (v3) | 7c-W2-v5 | 7c-W3 (v3) | 7c-W3-v5 |
|---|---|---|---|---|
| In full | 118 | **139** | 115 | **136** |
| Cut short | 17 | 5 | 24 | 8 |
| Dropped | 9 | 0 | 5 | 0 |

Failures left with v5: W2 4 silent crashes and 1 numerical error (Smolikas 2024 ECMWF SMO2000R, 2 Apr 2025), all mid-February to early April; W3 8 silent crashes, two of them early in the season (Olympus 2023 ECMWF OLY2300, 19 Nov 2023; Tymfi 2024 ECMWF TYM2300, 23 Nov 2024).

**Pass criteria** (≥ 50 % and ≥ 2× chance; fire rate ≤ 20 %; named above other):

| Signal | 7c-W2 | 7c-W2-v5 | 7c-W3 | 7c-W3-v5 |
|---|---|---|---|---|
| WSf: bulletin periods (chance) | 27 % (11 %) | 27 % (11 %) | 42 % (22 %) | 42 % (21 %) |
| WSf: fire rate | 2.0 % | 2.0 % | 5.2 % | 5.2 % |
| WSf: named vs other | 24 vs 6 % | 24 vs 6 % | 31 vs 12 % | 32 vs 12 % |
| WSo: bulletin periods (chance) | 16 % (6 %) | 17 % (6 %) | 34 % (16 %) | 34 % (16 %) |
| WSo: named vs other | 17 vs 3 % | 17 vs 3 % | 33 vs 8 % | 33 vs 8 % |
| W2 rule (chance) | 62 % (34 %) | 61 % (34 %) | 63 % (35 %) | 62 % (34 %) |
| **Pass** | none | **none** | none | **none** |

Fired slope-days after a restart (flagged): W2 run WSf 15 %, WSo 13 %, W2 rule 19 %; W3 run WSf 14 %, WSo 13 %, W2 rule 19 %.

**Reading.**
- **Nothing changes.** About 20 more runs per wind now cover the full season, and the scores move by at most a point. Test 7c's verdict didn't depend on how broken runs were handled.
- **Restarts don't drive the signal.** 13–15 % of the drift signal's fired slope-days come after a restart, close to the 14.5 % share of slope-days after a restart in test 8c (0 °C switch, so only a rough comparison; this run's own share wasn't computed), so restarted days don't appear to fire more than others.
- **The candidate stands as test 7c left it:** W2 as the trigger, drift (WSo with the 700 hPa wind, 33 vs 8 % on aspect) as the aspect check, scored on the 2026-27 season with the v5 runner.

**Test 7b rescore skipped (user, 2026-12-05).** Test 8c's method also called for rescoring test 7b on full seasons. Since the 7c rerun changed nothing, it isn't run; test 7b's result stands as first scored.

### European phase method (fixed 2026-12-06, before any European bulletin is read)

**Why.** Test 6 left four signals that fire too often or on the wrong aspects (M1, M3, A-22, M7). The Greek labels can't settle them: 19 bulletin days, and no days that say a problem is absent. The comparison regions (D-24) publish every day. To keep their test honest, the fixes, the data split and the scoring are fixed here, before any European bulletin is downloaded or read. The user chose the fixes and the scoring emphasis (2026-12-06). The values below are open to change until the first bulletin is read, and frozen after that.

**1. Data split: forward in time, season by season** (user, 2026-12-10).
- **Start from the earliest season** with model data and bulletins, and move forward one season per round:

  | Round | Develop on | Test once on |
  |---|---|---|
  | 1 | the earliest season(s) available | the next season |
  | 2 | everything up to round 1's test season | the season after |
  | … | … | … |
  | last | everything up to 2024-25 | — (no test: final versions frozen) |
  | **Gold** | — | **2025-26, scored once at the very end** |

- In each round the versions are frozen before the test season is opened, and that season is scored **once**. After scoring it joins development for the next round, so fixes are allowed between rounds, never within one.
- **2025-26 is the gold standard:** a severe season in Europe; per the user, avalanche deaths ran into the hundreds (to be sourced from the national services' and EAWS's accident records). No European bulletin or accident record from 2025-26 is read before the final versions are frozen. The Greek 2025-26 bulletins were already used in tests 6–7c, so they don't count in the gold test.
- Every region is in every season; results are also reported per region (A-17).
- **Regions: the Greece-like comparison regions only** (D-24: Apennines, Pyrenees, Slovenia, Romania, Andorra, Corsica) for every round and the gold season (user, 2026-12-10).
- **Alpine comparison, after the model is frozen** (user, 2026-12-10). Once the final versions are frozen, the same pipeline runs on Alpine regions as a separate comparison, with the same signals, scoring and criteria, on bulletins and accidents, including 2025-26. It's reported apart from the Greece-like results and never used to change a signal. No Alpine bulletin or accident record is read before the freeze. It tests whether the rules hold in a different snow climate, and it brings most of 2025-26's accidents into view.
- **Archive check (2026-12-10; availability only, no test-season or gold-season content read):**
  - **Weather (Open-Meteo Historical Forecast API, probed):** `ecmwf_ifs` from 2017-01-01, so every season here can run from 1 Oct; ICON-EU from 2022-11-24, so its first full season is **2023-24**; pressure-level wind (ICON-EU, needed for W2) only from Aug–Sep 2023, first season **2023-24**. ECMWF has no pressure levels.
  - **Bulletins (EAWS archive, `static.avalanche.report/eaws_bulletins/YYYY-MM-DD/YYYY-MM-DD-<provider>.json`, from 2021-01-25):**

    | Provider | 21-22 | 22-23 | 23-24 | 24-25 | 25-26 |
    |---|---|---|---|---|---|
    | FR (Pyrenees FR-64..74, Corsica FR-40/41) | yes | yes | yes | yes | yes |
    | SI (ARSO) | yes | yes | partial | yes | yes |
    | IT-57 Marche (Apennines) | yes | yes | yes | yes | yes |
    | ES-CT-L (Aran) | yes | yes | yes | yes | yes |
    | IT-MeteoMont (Apennines) | no | from mid-Dec | partial | yes | yes |
    | ES (AEMET Pyrenees), ES-CT (ICGC), AD | spring only | yes | yes | yes | yes |
    | RO | no | no | partial | yes | yes |

    Day-level gaps in every provider: coverage is counted per day before scoring. In the 2021-22 FR and ES samples the problems are empty; only danger levels (with elevation, and aspects for FR) are filled.
  - **Accidents:** EAWS's per-season fatality pages list every fatal accident (place name, country, date, problems, deaths; no coordinates, aspect or elevation) for all comparison countries, 2017-18 onwards. Richer, for parts: ICGC (Catalonia and Aran, from 1986-87: caught, buried, dead, danger level), ANENA (France, XLSX/PDF). Nothing per accident found for Slovenia, Romania or the Apennines beyond the EAWS pages. Places are named, not located, so each accident is matched to a region and model points by hand, before its season is scored.
  - **Consequence for the rounds:** round 1 develops on 2021-22 with ECMWF and Tirol only, and fewer providers (FR, SI, IT-57, Aran), scored mostly on danger level; ICON-EU and W2 join in 2023-24; Romania in 2024-25.

**2. Signal versions** (user's choices, 2026-12-06). Definitions build on test 6's ([script header](../trial/asg_mechanisms.py)). "Wet" means liquid water ≥ 1 % by volume, test 6's threshold; "day" means 09:00–15:00.

- **M1, new snow on a fresh crust: candidate d only** (all three conditions together), fires when:
  - **fresh crust:** test 6's M1 finds a crust under new snow, and that crust held liquid water at some hour in the 5 days before the first snow on top of it (a melt-freeze or rain crust, not an old one);
  - **load:** at least 10 cm of snow lies on the crust;
  - **cold and early:** the snow above the crust is dry, and the first snow on the crust fell no more than 3 days before.
- **M3, wet snow: all three candidates, compared on round 1's development data;** the one with the best score under section 3 goes to round 1's test season. "Best" (made precise 2026-12-10, before any score was seen): among the versions that meet criterion 2 (hit rate ≥ 2× its rate on days without its problems), the highest hit rate; if none meets it, the highest ratio of the two; on a tie, the simplest (a before c before b):
  - **a, first wetting:** test 6's M3 fires today (top 50 cm wet during the day) and did not fire on any of the 3 days before;
  - **b, water at a weak layer:** during the day, a persistent-grain layer, or the layer just above a crust, is wet, deeper than 10 cm below the surface;
  - **c, wetting with warming:** test 6's M3 fires today, and today's highest 2 m temperature is at least 3 °C above the mean of the 3 days before.
- **A-22, persistent weak layer: unchanged.** European services often keep a persistent-layer problem for weeks, so its high fire rate may be right; Europe measures it.
- **M7, weak layer under a thick crust: candidate a,** test 6's M7 (a crust ≥ 3 cm with persistent grains within 3 cm below) **plus** the crust or the layer just above it wet during the day.
- **Unchanged going into round 1:** M2 (one Greek day only), M5, M5r, M6, M14. M4 (wind slab) waits for its own method on 2026-27 data (test 7c decision); its weather-only rule (W2) is reported but not judged here.

**3. Scoring: picking out danger comes first** (user, 2026-12-06).
- **Mapping to EAWS problems, overlap allowed.** A signal can stand for several problems, and several signals for one: a weak layer can come from different mechanisms. A signal counts as a hit on a day when the bulletin names **any** of its problems:

  | Signal | EAWS problems it counts for |
  |---|---|
  | M1 | new snow, wind slab, persistent weak layer |
  | M2 | new snow |
  | M3 (a, b or c) | wet snow, gliding snow |
  | M5, M5r | new snow |
  | M6, A-22 | persistent weak layer |
  | M7 | persistent weak layer, wet snow |
  | M14 | wet snow, gliding snow |

- **Hit rate (the main measure):** on region-days whose bulletin names one of the signal's problems, the share where the signal fires on at least one model point inside the bulletin's aspects and elevations.
- **Guard against "always on":** the signal's fire rate on region-days with **none** of its problems. A signal that fires everywhere would hit everything, so it must fire clearly more on problem days.
- **Danger, all signals together (the headline):** the share of region-days at danger level 3 or higher where at least one signal fires, against the same share on level-1 days.

**Pass criteria** (per signal, on each round's test season and on the gold season):
1. Hit rate **≥ 50 %**.
2. Hit rate **≥ 2×** its fire rate on days without its problems.
3. Named aspects above other aspects, where the bulletin names aspects (as in the Greek tests).

**Headline criterion** (all signals together): at least one signal fires on **≥ 80 %** of level-3+ region-days, and at most half as often on level-1 days.

**Accident records as a second label** (user, 2026-12-10). Bulletins are forecasts; accidents are what happened. Every recorded avalanche accident with a death or a burial inside a comparison region, with its date and place (and aspect and elevation where recorded), is scored in every round and in the gold season:
- **Caught:** at least one signal fires, on the accident day or the day before, at the model points of the accident's region, on the accident's aspect and elevation band when they are recorded (any aspect and band when they're not).
- **Criterion:** **≥ 80 %** of accidents caught, in the gold season, if it has at least 10 accidents in the Greece-like regions; with fewer, the result is reported, not judged. Reported, not judged, in the earlier rounds (too few accidents per region and season). The Alpine comparison reports the same measure on its own.
- **No false-alarm measure from accidents:** where accidents happen depends on where people go, so a quiet record says nothing about safety. The guard against "always on" stays the bulletin-based one above.
- Each accident is also reported with the bulletin's danger level and problems that day, so the two labels can be compared.
- Sources (national services, EAWS's fatality records, regional accident databases) are listed in the archive check below; 2025-26 accident records are read only for the gold test.

**4. Harness** (fixed 2026-12-10, before any bulletin is read; `trial/eu_regions.py`, `trial/eu_round.py`).
- **Regions:** the EAWS micro-regions of the Greece-like providers: FR Pyrenees (FR-64 … FR-74) and Corsica (FR-40, FR-41); all of SI, RO, AD, ES (AEMET), ES-CT and ES-CT-L; Italian micro-regions of IT-57 (Marche) and IT-MeteoMont whose centre lies **south of 44.5° N and east of 8.5° E**: the Apennines and the islands, not the Alps or the Ligurian Alps. (Amended 2026-12-10, still before any bulletin was read: the first version listed Italian administrative regions, but MeteoMont's micro-region ids, `IT-MeteoMont-01-1` etc., don't carry them.) Geometry from the EAWS region files (`gitlab.com/eaws/eaws-regions`, `public/micro-regions/<provider>_micro-regions.geojson.json`, features dated by `start_date`/`end_date`), as valid on 1 Jan of each season.
- **One model point per micro-region:** at the highest terrain inside it, found by sampling the region on a ~4 km grid with Open-Meteo's elevation API (Copernicus 90 m). (Was ~2 km; changed 2026-12-10, before any bulletin was read, because the API's free daily limit counts every sampled point. The weather model's grid is 9 km, so 4 km still finds the high ground the model can resolve.) Regions whose highest sample is below 2,000 m are left out (no comparable terrain). Slopes as in Greece: 8 aspects at **2,000 m**, and at **2,300 m** where the highest sample reaches 2,300 m; 30° (38° for Tirol).
- **Models:** the round's available setups only: ECMWF (`ecmwf_ifs`, longwave from shortwave, +1.2 °C) and Tirol in 2021-22 and 2022-23; ICON-EU joins from 2023-24 (first full season). Season run 1 Oct – 30 Apr.
- **Bulletin day:** a bulletin labels day D when 09:00 UTC on D falls inside its validity (`validTime`); with several, the latest published one is used. Where a provider splits the day into morning and afternoon bulletins, the one in force at 14:00 UTC is added too, so the day's higher rating counts (added 2026-12-10 after reading the format of one 2021-22 file; pre-v6 problem names such as `wind_drifted_snow` are mapped to the v6 types). The archive is read per day for every provider in the round; a region-day with no bulletin has no label and isn't scored. Days 1 Dec – 30 Apr.
- **Elevation bands:** a problem or danger rating applies to a model point at elevation z when lower bound ≤ z < upper bound; a missing bound is open; "treeline" counts as **2,000 m** (A-32). Aspects: as listed; none listed means all aspects.
- **Danger level of a region-day:** the highest rating (morning or afternoon) whose band contains at least one of the region's model points; the highest rating overall if none does.
- **Problems:** EAWS problem types `new_snow`, `wind_slab`, `persistent_weak_layers`, `wet_snow`, `gliding_snow`; others (cornices, no distinct problem, favourable situation) are ignored. Bulletins without problems still count for the danger headline.
- **Fires on a region-day:** a signal fires on at least one of the region's slope-points inside the problem's aspects and bands (for hits), or on any slope-point (fire rate, danger headline).
- **Accidents:** EAWS fatality pages (all seasons), ICGC (Catalonia and Aran), ANENA (France). Each accident is placed in a micro-region by its place name, by hand, before its season is scored; an accident that can't be placed is listed and left out.
- **Development data may be read in full** (2021-22 in round 1); the round's test season is downloaded only after the versions are frozen and committed.
- **Profiles are not kept** (added 2026-12-10, a storage rule that changes no result): each setup's hourly `.pro`/`.haz` files are deleted once its `signals.json` is written. Scoring reads only the signals and the logs, and keeping every profile would need 300–450 GB over all rounds. A region's profiles can be rebuilt by rerunning it (`eu_round.py --region <id> --keep-profiles` after removing its `done` and `signals.json`).

### European round 1, development season 2021-22 (2026-12-10)

**Run.** 47 regions × 2 setups, SNOWPACK 3.7.0 continuous from 2 Oct, profiles dropped after the signals were written. 15 slope-runs stopped early (profiles kept up to the error, as in test 6), 10 of them in ES-CT-RF: all eight 2,000 m slopes with ECMWF fail together on 21 Jan 2022 02:00 (`transportVapourMass`). The first attempt filled drive C and was discarded; six regions with outputs from it were rerun from scratch. The Italian Apennine regions are run but not scored: MeteoMont bulletins start in Dec 2022.

**Scores** (region-setup-days with a bulletin, 1 Dec – 30 Apr; [scorer](../trial/eu_score.py)):

| Signal | Hit rate (n) | Guard (n) | Hit ≥ 2× guard | Named vs other aspects |
|---|---|---|---|---|
| M1 (test 6) | 44 % (1,598) | 60 % (3,222) | no | 20 vs 17 % |
| **M1d** | 11 % | 13 % | no | 5 vs 3 % |
| M2 | 6 % (560) | 4 % (4,260) | no | 12 vs 12 % |
| M3 (test 6) | 73 % (900) | 54 % (3,920) | no | 49 vs 6 % |
| M3a | 24 % | 11 % | yes | 9 vs 1 % |
| M3b | 67 % | 51 % | no | 30 vs 5 % |
| **M3c** | 24 % | 12 % | yes | 24 vs 2 % |
| M5 | 25 % (560) | 8 % (4,260) | yes | 29 vs 18 % |
| M5r | 2 % | 2 % | no | 0 vs 0 % |
| M6 | 8 % (466) | 16 % (4,354) | no | 2 vs 0 % |
| A-22 | 69 % (466) | 63 % (4,354) | no | 65 vs 41 % |
| M7 (test 6) | 79 % (1,136) | 92 % (3,684) | no | 66 vs 76 % |
| **M7a** | 34 % | 37 % | no | 9 vs 5 % |
| M14 | 10 % (900) | 7 % (3,920) | no | 3 vs 3 % |

Danger headline (M1d, M2, M5, M5r, M6, M7a, M14, A-22, M3c together): fires on 94 % of level-3+ region-setup-days (1,407 / 1,496) and 80 % of level-1 days (850 / 1,060). Fails: level 1 must be at most half. Region-setup-days per level: 1 = 1,060, 2 = 2,242, 3 = 1,314, 4 = 168, 5 = 14.

**M3 choice.** Under the fixed rule, M3a and M3c meet criterion 2; M3c has the higher hit rate (a hair above M3a at 24 %) and far sharper aspects, so **M3c** goes forward.

**What it says.**
- The wet-snow signals point at the right aspects (M3 49 vs 6 %, M3c 24 vs 2 %): wet snow is where the model agrees best with forecasters.
- M1d and M7a cut the fire rate by three quarters but fire as often without their problems as with them: the narrower conditions didn't find what forecasters call persistent or new-snow problems.
- A-22 and M7 fire on most days whatever the bulletin says: on their own they can't separate danger levels, and they drive the headline's 80 % on level-1 days.
- Accidents were not scored this season (not yet placed in regions); they are reported only, from round 2.

**Freeze for round 1's test (2022-23).** M1d, M3c, M7a; M2, M5, M5r, M6, M14 and A-22 unchanged; scoring, regions and setups as in the method. Committed before the 2022-23 bulletins are downloaded.

### European round 1, test season 2022-23 (2026-12-11)

**Run.** Versions as frozen in `bef5208`; the 2022-23 bulletins were downloaded after that commit (105 regions, 14,112 region-days labelled). 47 regions × 2 setups. 18 slope-runs stopped early, profiles kept up to the error: FR-74's eight 2,300 m slopes with ECMWF all stop silently on 23 Apr 2023 in spring melt (time step shrinking, as in test 8c's ICON-EU failures), so they lose only the last week; the other 10 are single slopes, all with Tirol. The scorer was run once on the frozen versions; its first call was cut off by a session end before printing, and the identical rerun is the one reported.

**Scores** (region-setup-days with a bulletin, 1 Dec – 30 Apr; Italian Apennines included from this season):

| Signal | Hit rate (n) | Guard (n) | Hit ≥ 2× guard | Named vs other aspects | Development (hit / guard) |
|---|---|---|---|---|---|
| M1 (test 6) | 50 % (3,228) | 53 % (7,228) | no | 21 vs 19 % | 44 / 60 % |
| **M1d** | 13 % | 10 % | no | 6 vs 3 % | 11 / 13 % |
| M2 | 5 % (716) | 3 % (9,740) | no | 0 vs 0 % | 6 / 4 % |
| M3 (test 6) | 70 % (2,416) | 51 % (8,040) | no | 35 vs 15 % | 73 / 54 % |
| M3a | 14 % | 13 % | no | 4 vs 1 % | 24 / 11 % |
| M3b | 49 % | 37 % | no | 15 vs 5 % | 67 / 51 % |
| **M3c** | 18 % | 12 % | no | 10 vs 5 % | 24 / 12 % |
| M5 | 38 % (716) | 5 % (9,740) | yes | 0 vs 0 % | 25 / 8 % |
| M5r | 7 % | 1 % | yes | 0 vs 0 % | 2 / 2 % |
| M6 | 42 % (1,350) | 19 % (9,106) | yes | 20 vs 5 % | 8 / 16 % |
| A-22 | 69 % (1,350) | 44 % (9,106) | no | 67 vs 33 % | 69 / 63 % |
| M7 (test 6) | 65 % (3,278) | 76 % (7,178) | no | 58 vs 54 % | 79 / 92 % |
| **M7a** | 20 % | 19 % | no | 5 vs 4 % | 34 / 37 % |
| M14 | 13 % (2,416) | 10 % (8,040) | no | 3 vs 3 % | 10 / 7 % |

Danger headline (the frozen set: M1d, M2, M5, M5r, M6, M7a, M14, A-22, M3c): fires on 91 % of level-3+ region-setup-days (1,907 / 2,086) and 61 % of level-1 days (1,806 / 2,984). Fails: level 1 must be at most half. Region-setup-days per level: 1 = 2,984, 2 = 4,876, 3 = 1,932, 4 = 154, none = 510.

**What it says.**
- **M3c didn't hold.** Its hit rate fell from 24 to 18 % with the same guard, and its aspect agreement from 24 vs 2 % to 10 vs 5 %. Part of the development result was that season. Wet snow still points at the right aspects (M3 35 vs 15 %), but less sharply.
- **M6 is the clearest signal on unseen data:** 42 % hits against 19 % guard and 20 vs 5 % on named aspects, though it was weak in development (8 vs 16 %). One season each way isn't enough to call it.
- **M5 and M5r** fire rarely and mostly on their days (M5 38 vs 5 %), as in test 6, but catch well under half of the new-snow days.
- **M1d and M7a** again fire as often without their problems as with them.
- **The headline improved but still fails** (level 1: 80 → 61 %); A-22 and M7a still fire on too many quiet days.
- Accidents not yet scored, as in development.

**Round 1 verdict.** No signal passes, on development or test. Round 1's versions are not changed after seeing this season. Round 2, as the method sets out, develops on 2022-23 and tests on 2023-24, with ICON-EU added.

### European round 2 freeze (2026-12-11, before the 2023-24 bulletins are downloaded)

**Fixes chosen** (user, 2026-12-11): **the M3 re-pick only**, everything else unchanged. M1d and M7a, which failed in both round 1 seasons, wait for a redesign in a later round.

**Re-pick**, by section 2's rule on both development seasons pooled (2021-22 and 2022-23, 15,276 region-setup-days; `eu_score.py --season 2021 2022`):

| Version | Hit rate (n = 3,316) | Guard (n = 11,960) | Ratio | Named vs other aspects |
|---|---|---|---|---|
| M3a | 16 % | 12 % | 1.3 | 7 vs 1 % |
| M3b | 54 % | 42 % | 1.3 | 23 vs 5 % |
| **M3c** | 19 % | 12 % | **1.6** | 18 vs 3 % |

None meets criterion 2, so the highest ratio wins: **M3c**, the same as round 1.

**Frozen for round 2's test (2023-24):** M1d, M3c, M7a; M2, M5, M5r, M6, M14 and A-22 unchanged; ECMWF, Tirol and ICON-EU (first season). The test season is scored once with `eu_score.py --season 2023 --m3 M3c`: the scorer now pools several development seasons and, given `--m3`, uses the frozen version instead of choosing one (checked: round 1's test reproduces exactly). The 2023-24 model run was started before this freeze; it produces every version's signals and reads no bulletin, so it doesn't depend on the choice.

### European round 2, test season 2023-24 (2026-12-12)

**Run.** 47 regions × 3 setups (ICON-EU's first season), profiles kept until scoring. The first attempt was stopped by Claude Code for low memory after 4 regions; those were kept and the rest rerun with 4 workers. The 2023-24 bulletins were downloaded after the freeze (103 regions, 10,838 region-days; SI, MeteoMont and RO partial this season). **110 slope-runs stopped early**, profiles kept up to the stop, mostly silent stops in the spring melt (March–April, as in test 8c):
- whole elevation lost, **ICON-EU in 8 regions:** FR-72 (2,300 m), FR-70 (2,000), FR-73 (2,300), AD-01 (2,000), ES-CT-RF (2,000), IT-MeteoMont-11-2, 11-3 and 14-1 (2,000 m, their only elevation);
- whole elevation lost, **ECMWF in 4 regions:** FR-41, ES-CL, ES-CT-TF, IT-MeteoMont-11-3 (all 2,000 m);
- the other 14 are single slopes or pairs, all with Tirol (SI4, SI3, SI2, RO-3, AD-03 ×2, AD-01, ES-SO, ES-CT-PP, ES-CT-PR ×2, IT-MeteoMont-11-3 ×2, 14-1).

The per-setup split below was added to the scorer before the season was scored, because of these stops; it divides the same score and changes no choice. The scorer's first call was cut off by a session end before writing anything; the rerun is the one reported.

**Scores** (frozen set; `eu_score.py --season 2023 --m3 M3c`):

| Signal | Hit rate (n) | Guard (n) | Hit ≥ 2× guard | Named vs other aspects | Round 1 test (hit / guard) |
|---|---|---|---|---|---|
| M1 (test 6) | 59 % (3,766) | 53 % (12,163) | no | 34 vs 34 % | 50 / 53 % |
| **M1d** | 19 % | 14 % | no | 9 vs 8 % | 13 / 10 % |
| M2 | 13 % (1,363) | 7 % (14,566) | no | 9 vs 10 % | 5 / 3 % |
| M3 (test 6) | 61 % (2,871) | 56 % (13,058) | no | 40 vs 25 % | 70 / 51 % |
| M3a | 15 % | 13 % | no | 5 vs 2 % | 14 / 13 % |
| M3b | 33 % | 33 % | no | 12 vs 7 % | 49 / 37 % |
| **M3c** | 22 % | 15 % | no | 19 vs 11 % | 18 / 12 % |
| M5 | 31 % (1,363) | 9 % (14,566) | yes | 3 vs 0 % | 38 / 5 % |
| M5r | 7 % | 1 % | yes | 0 vs 0 % | 7 / 1 % |
| M6 | 29 % (835) | 12 % (15,094) | yes | 5 vs 4 % | 42 / 19 % |
| A-22 | 59 % (835) | 38 % (15,094) | no | 74 vs 49 % | 69 / 44 % |
| M7 (test 6) | 57 % (3,367) | 60 % (12,562) | no | 42 vs 52 % | 65 / 76 % |
| **M7a** | 14 % | 14 % | no | 4 vs 2 % | 20 / 19 % |
| M14 | 13 % (2,871) | 14 % (13,058) | no | 10 vs 10 % | 13 / 10 % |

Danger headline: fires on 90 % of level-3+ region-setup-days (3,047 / 3,384) and 48 % of level-1 days (2,369 / 4,943). Fails: level 1 must be at most half of level 3+, here 45 %. Region-setup-days per level: 1 = 4,943, 2 = 4,926, 3 = 2,964, 4 = 420, none = 2,676.

**Per setup** (hit / guard; headline level 3+ / level 1):

| Setup | Days | M1d | M2 | M5 | M5r | M6 | M7a | M14 | A-22 | M3c | Headline |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ECMWF | 5,315 | 18 / 14 | 9 / 6 | 33 / 9 | 7 / 1 | 37 / 14 | 9 / 10 | 11 / 12 | 70 / 45 | 20 / 13 | 92 / 49 |
| Tirol | 5,329 | 25 / 18 | 11 / 7 | 33 / 9 | 7 / 1 | 39 / 18 | 25 / 23 | 11 / 12 | 75 / 51 | 26 / 18 | 96 / 64 |
| ICON-EU | 5,285 | 13 / 9 | 19 / 10 | 27 / 8 | 7 / 1 | 9 / 5 | 6 / 9 | 15 / 18 | 32 / 18 | 20 / 14 | 83 / 31 |

**What it says.**
- **No signal passes, a third season running.** M5, M5r and M6 meet criterion 2 in both test seasons; none reaches 50 % hits, and M5 and M6 lose their aspect agreement this season.
- **M3c is steady but weak:** 22 vs 15 % (round 1 test 18 vs 12 %), aspects 19 vs 11 %.
- **M1d, M7a and M14 fire as often without their problems** in all three seasons scored: they don't track what forecasters name.
- **The headline is closing in:** level-1 rate 80 → 61 → 48 % over the three seasons, with level 3+ steady at 90–94 %. This season misses by 3 points.
- **ICON-EU fires least:** A-22 32 % vs ECMWF's 70 %, M6 9 % vs 37 %. Its headline alone is 83 / 31 %, inside the criterion, but it is a breakdown, not a judged result, and ICON-EU's runs are the most often cut short in spring, which removes late-season firing. Tirol fires most and separates least (96 / 64 %).
- Day counts per setup are nearly equal (5,285–5,329): the stops cost late-season slope-days, not region-days, except in the three Italian regions where 2,000 m is the only elevation.
- Accidents not yet placed or scored.

**Round 2 verdict.** No signal passes; versions are not changed after seeing this season. Round 3 develops on 2021-24 and tests on 2024-25. The 2023-24 profiles were deleted after this score.

### European round 3 freeze (2026-12-27, before the 2024-25 bulletins are downloaded)

**M3 re-pick** on the three development seasons pooled (2021-22 to 2023-24, 31,205 region-setup-days; `eu_score.py --season 2021 2022 2023`): none meets criterion 2, the highest ratio wins, **M3c** again (21 vs 13 %).

**Headline variants**, compared on the same pooled seasons with [`trial/eu_headline.py`](../trial/eu_headline.py) (level 3+ / level 1, pass = level 3+ ≥ 80 % and level 1 at most half):

| Variant | Pooled | 2021-22 | 2022-23 | 2023-24 | Pass |
|---|---|---|---|---|---|
| A. current set, any signal | 91 / 56 | 94 / 80 | 91 / 61 | 90 / 48 | no |
| **B. without M1d, M7a, M14** | **84 / 39** | 85 / 65 | 86 / 39 | 83 / 34 | **yes** |
| C. B without A-22 | 63 / 27 | | | | no |
| D. current set, ≥ 2 signals | 67 / 26 | | | | no |
| E. B set, ≥ 2 signals | 52 / 14 | | | | no |
| F. current set, 2 setups agree | 91 / 50 | | | | no |
| G. B set, 2 setups agree | 84 / 38 | 80 / 56 | 83 / 32 | 88 / 37 | yes |

**Fix chosen** (user, 2026-12-27): **variant B.** M1d, M7a and M14 fire as often without their problems as with them in every season scored, so in the headline they add level-1 alarms and almost no level-3+ days. G scores the same as B with an extra rule, so the simpler one is taken. B passes pooled but not in 2021-22 alone (65 % on level 1).

**Frozen for round 3's test (2024-25):** headline set M2, M5, M5r, M6, A-22 and M3c; M1d, M7a and M14 still scored one by one but left out of the headline (`HEADLINE_DROP` in `eu_score.py`; checked: the pooled score gives 84 / 39 %, as above). Signals, setups (ECMWF, Tirol, ICON-EU) and the runner unchanged. Scored once with `eu_score.py --season 2024 --m3 M3c`.

**Runner, not a model change:** the 2024-25 run is started as a one-time Windows scheduled task (3 workers), outside Claude Code, which had stopped two runs for low memory. The first attempt (4 workers, 2026-12-15) was stopped after the weather download, before any region finished.

**For the next round's run (noted 2026-12-27, a runner change only):** run each slope as its own SNOWPACK process from the start. Today one region-setup runs all slopes in one process; when one slope fails, the whole setup is redone slope by slope ("ok (per slope)" in the log), roughly doubling that setup's time. At 3 workers 2024-25 runs at about 3 regions per 2 hours. Per-slope runs give the same profiles, so results don't change; check this on one region against its current output before the gold run.

### European round 3, test season 2024-25 (2026-12-28)

**Run.** 47 regions × 3 setups, 3 workers, as a one-time Windows scheduled task (started 2026-12-27 09:38, last region 2026-12-28 about 07:00; about 21 hours). The task's own console window ended at about 14:00 (Windows result 0x8007042B); the Python run carried on and finished all 47 regions with no runner error. The 2024-25 bulletins were downloaded after the freeze (`fb49d15`): 103 regions, 14,998 region-days, the fullest season so far. **33 slope-runs stopped early** in 14 regions, profiles kept up to the stop (110 in 2023-24):
- whole elevation lost, **ICON-EU in 2 regions:** FR-40 and FR-70 (2,000 m, 8 slopes each);
- **Tirol, 17 single slopes or pairs:** FR-74, FR-40, FR-70 ×2, SI3 ×2, SI2, ES-CT-RF, ES-CT-PP, ES-CT-PA, ES-CT-VN ×2, ES-CT-TF, ES-CT-L-01, ES-CT-L-02, IT-MeteoMont-11-3, 14-1;
- ECMWF: none.

**Scores** (frozen set; `eu_score.py --season 2024 --m3 M3c`, run once; 18,495 region-setup-days):

| Signal | Hit rate (n) | Guard (n) | Hit ≥ 2× guard | Named vs other aspects | 2023-24 (hit / guard) |
|---|---|---|---|---|---|
| M1 (test 6) | 62 % (5,934) | 57 % (12,561) | no | 28 vs 33 % | 59 / 53 % |
| M1d | 18 % | 15 % | no | 5 vs 6 % | 19 / 14 % |
| M2 | 13 % (1,608) | 8 % (16,887) | no | 0 vs 0 % | 13 / 7 % |
| M3 (test 6) | 79 % (3,189) | 55 % (15,306) | no | 52 vs 13 % | 61 / 56 % |
| M3a | 15 % | 12 % | no | 6 vs 2 % | 15 / 13 % |
| M3b | 46 % | 35 % | no | 18 vs 8 % | 33 / 33 % |
| **M3c** | 20 % | 11 % | no (1.8×) | 20 vs 5 % | 22 / 15 % |
| M5 | 28 % (1,608) | 7 % (16,887) | yes | 22 vs 32 % | 31 / 9 % |
| M5r | 6 % | 1 % | yes | 7 vs 10 % | 7 / 1 % |
| M6 | 26 % (2,304) | 24 % (16,191) | no | 25 vs 17 % | 29 / 12 % |
| A-22 | 58 % (2,304) | 44 % (16,191) | no | 64 vs 39 % | 59 / 38 % |
| M7 (test 6) | 63 % (4,725) | 67 % (13,770) | no | 34 vs 39 % | 57 / 60 % |
| M7a | 24 % | 19 % | no | 6 vs 4 % | 14 / 14 % |
| M14 | 27 % (3,189) | 17 % (15,306) | no | 4 vs 4 % | 13 / 14 % |

**Danger headline** (frozen variant B: M2, M5, M5r, M6, A-22, M3c): fires on **78 %** of level-3+ region-setup-days (3,428 / 4,374) and **41 %** of level-1 days (1,401 / 3,399). **Fails both parts:** level 3+ is under 80 %, and level 1 is over half of it (limit 39 %). Region-setup-days per level: 1 = 3,399, 2 = 7,986, 3 = 4,056, 4 = 318, none = 2,736.

**Per setup** (hit / guard; headline level 3+ / level 1):

| Setup | Days | M1d | M2 | M5 | M5r | M6 | M7a | M14 | A-22 | M3c | Headline |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ECMWF | 6,165 | 19 / 15 | 11 / 7 | 29 / 7 | 6 / 1 | 29 / 26 | 24 / 20 | 26 / 15 | 67 / 50 | 21 / 11 | 84 / 48 |
| Tirol | 6,165 | 20 / 18 | 12 / 7 | 31 / 7 | 7 / 1 | 37 / 34 | 35 / 27 | 26 / 15 | 71 / 57 | 19 / 11 | 88 / 53 |
| ICON-EU | 6,165 | 14 / 11 | 17 / 9 | 25 / 6 | 6 / 1 | 12 / 11 | 13 / 10 | 29 / 23 | 35 / 24 | 21 / 11 | 63 / 23 |

**What it says.**
- **No signal passes, a fourth season running.** M5 and M5r meet criterion 2 for the third test season in a row; neither reaches 50 % hits, and both now fire more on the other aspects.
- **M6 loses its edge:** 26 vs 24 % (it met criterion 2 in both earlier tests: 42 / 19 and 29 / 12 %). With M6 gone, the headline leans on A-22, which fires on 44 % of days without its problem.
- **M3c is the steadiest signal:** 20 vs 11 % (1.8×, the closest to criterion 2 so far) and the clearest aspect agreement of any signal, 20 vs 5 %. It is still far from 50 % hits.
- **The headline variant chosen on 2021-24 doesn't hold:** 78 / 41 % against 84 / 39 % on development; level 3+ falls below 80 % for the first time in any season. The ECMWF and Tirol setups alone reach 84–88 % but with level 1 at 48–53 %; ICON-EU alone separates best (63 / 23 %) but misses too many level-3+ days.
- **Far fewer runs stopped early** (33 slope-runs against 110), and ICON-EU lost whole elevations in 2 regions instead of 8; ECMWF ran in full everywhere.
- Accidents not yet placed or scored.

**Round 3 verdict.** No signal passes and the headline fails; versions are not changed after seeing this season. The final freeze develops on 2021-25 and is tested once on 2025-26 (the gold test). The 2024-25 profiles were deleted after this score.

### European final freeze (2026-12-28, before the 2025-26 bulletins are downloaded)

**Principle** (user, 2026-12-28): **the model must be conservative: a missed dangerous day can be devastating, a false alarm is not, so false alarms are preferred over misses.** Rounds 1-3 judged the headline with a balanced rule (level 3+ ≥ 80 %, level 1 at most half), which treats both errors alike. The headline rule is changed accordingly, **before** the gold season is opened. The per-signal criteria (section 2) are unchanged.

**Combinations compared on 2021-25 pooled** ([`trial/eu_headline.py`](../trial/eu_headline.py); level 3+ / level 1, then level 3+ by season):

| Variant | Pooled | Level 4+ flagged | 21-22 | 22-23 | 23-24 | 24-25 |
|---|---|---|---|---|---|---|
| A. all signals, any of them, per setup-day | 91 / 58 % | 99 % | 94 | 91 | 90 | 90 |
| B. round 3 freeze, per setup-day | 82 / 40 % | 96 % | 85 | 86 | 83 | 78 |
| F. all signals, 2 setups agree | 92 / 54 % | 99 % | 90 | 88 | 94 | 95 |
| G. B set, 2 setups agree | 84 / 40 % | 98 % | 80 | 83 | 88 | 84 |
| H. all signals, any setup | 97 / 79 % | 100 % | 98 | 95 | 98 | 98 |
| **I. B set, any setup** | **91 / 55 %** | **99 %** | **90** | **90** | **93** | **91** |
| 1a. ICON-EU alone, B set (2023-25 only) | 68 / 20 % | | | | 74 | 63 |
| 1b. ICON-EU, confirmed by ECMWF or Tirol | 66 / 17 % | | | | 72 | 62 |
| 1c. ICON-EU, or ECMWF and Tirol both | 87 / 44 % | | | | 90 | 86 |
| 2a. core set (M2, M3c, M5, M5r; A-22 or M6 only with another) | 61 / 28 % | | 61 | 60 | 65 | 57 |
| 2b. 2a, 2 setups agree | 58 / 26 % | | 53 | 54 | 66 | 58 |

Options 1 (setup roles) and 2 (a core set) were defined before they were run; neither meets the old rule, and both miss a third or more of level-3+ days, so neither suits a conservative model. Every variant trades level-3+ catch against level-1 alarms; none does both well.

**Frozen for the gold test (2025-26):**
- **Headline: variant I.** A region-day is flagged when at least one of M2, M5, M5r, M6, A-22 or M3c fires on any slope-point in **any** of the three setups (ECMWF, Tirol, ICON-EU). M1d, M7a and M14 stay out of it and are still scored one by one.
- **Headline pass rule, all three:** (1) level-3+ region-days flagged ≥ 90 %; (2) level-4+ region-days flagged ≥ 98 %; (3) level-1 region-days flagged at most two-thirds of the level-3+ rate (so that "always on" can't pass).
- Signals, M3c, setups and the per-signal criteria unchanged. `eu_score.py --season 2025 --m3 M3c` reports this headline first and the rounds 1-3 headline for reference (checked: on 2021-25 it gives 91 % / 99 % / 55 %, pass, and the old headline 82 / 40 %, both as above).
- On 2021-25 variant I passes pooled; by season it meets (1) and (2) every season but (3) only in 2022-23 and 2023-24 (level 1 at 73 % and 62 % in 2021-22 and 2024-25), so the gold test is not a formality.

**What the headline then means for Rucksack:** "danger can't be ruled out" rather than "danger". It is on for about half of level-1 days; its silence is the informative part: on 2021-25 only 9 % of level-3+ and 1 % of level-4+ region-days pass without a flag. Wording in the app must say this.

**Runner for the gold run:** each slope as its own SNOWPACK process (noted above), first checked on one region against its existing output; if the outputs differ, the gold run uses the current runner.

**Runner check (2026-12-28, FR-65 2024-25, before the gold bulletins were downloaded; [`trial/eu_compare.py`](../trial/eu_compare.py)):**
- Slope by slope (`eu_round.py --per-slope`) against the stored output: **Tirol identical**; ECMWF and ICON-EU differ on 6 of 8 slopes by 0.1-1 cm of snow, enough to flip signals (ECMWF: M3 on 222, A-22 on 186, M5 on 72 of 1,680 slope-days; ICON-EU similar).
- The current runner rerun the same day reproduces the stored output **exactly** in all three setups: SNOWPACK is repeatable (as test 8b), and the two ways of running differ.
- Likely cause: the current runner simulates a setup's slopes one after another in one SNOWPACK process, and something carries over from one slope to the next. The first slope in the process (E) matches the slope-by-slope run exactly; NW also matches, unexplained. Tirol uses its own ini and is unaffected. A strong lead, not proven.
- Rounds 1-3 were therefore run mostly in the combined mode, except setups logged "ok (per slope)" (often ICON-EU), so their scores mix the two.
- **Decision (as fixed above): the gold run uses the current runner**, so it tests what was developed and frozen. After it is scored, a separately labelled follow-up reruns 2021-25 slope by slope to see whether the conclusions hold; the Greek application uses slope by slope.

### European gold test, season 2025-26 (2026-12-29)

Frozen in `e782e69` (headline and pass rule) and `1253af4` (runner: unchanged, as decided before the bulletins were downloaded); bulletins downloaded after both; scored once with `eu_score.py --season 2025 --m3 M3c`. 44 regions (three fewer than 2024-25 under the fixed 2,000 m rule), ECMWF, Tirol and ICON-EU; 17,252 region-setup-days; bulletins 118 regions, 16,372 region-days.

**Headline (variant I, conservative rule): fails, narrowly.**

| Rule | Needs | Gold 2025-26 | |
|---|---|---|---|
| 1. Level-3+ region-days flagged | ≥ 90 % | **88 %** (2016 / 2286) | fails |
| 2. Level-4+ region-days flagged | ≥ 98 % | **98 %** (332 / 338) | passes |
| 3. Level-1 region-days flagged | ≤ ⅔ of rule 1 (58.8 %) | **58.9 %** (428 / 727) | fails by 0.1 point |

The rounds 1-3 headline, for reference: 79 % / 42 % (fails). Per setup (level 3+ / level 1): ECMWF 82 / 43 %, Tirol 87 / 55 %, ICON-EU 69 / 27 %.

**Signals (hit / guard):** none passes. M5 39 / 11 % and M5r 5 / 1 % meet criterion 2 again (every season so far), and M14 21 / 10 % meets it for the first time. M3c 15 / 8 % (just under 2×), named aspects 15 vs 10 %. M6 25 / 29 % and A-22 54 / 48 % don't separate. M1d 15 / 12 %, M7a 16 / 16 %.

**Run:** 21 h 49 min, no runner errors. Whole bands stopped early in four places: ICON-EU in FR-68 (all 16 slopes) and in ES-CT-L-02 at 2,300 m (8), both about 1 Nov 2025 with no error message (one slope hung at the start and hit the time limit), so these have almost no season; ICON-EU in AD-02 (2,000 m, 18 Apr) and ECMWF in ES-GU (20 Apr), losing only the last days. Single slopes stopped early in 16 regions, mostly Tirol.

**Verdict.** On unseen data the conservative headline misses 12 % of level-3+ region-days (allowed: 10 %) and 2 % of level-4+ days, while flagging 59 % of level-1 days. It is close on all three rules but does not pass, so **the European phase ends without a model fit to give a "danger can't be ruled out" headline on its own.** What holds across all five seasons: no single signal passes; M5 (and M5r) is the only signal that fires clearly more on its days every season; a missed level-3+ day is rarely silent in every setup, but catching nearly all of them costs a flag on more than half of the quiet days. Not done here, by the rules: no re-tuning on this season. Next, as separately labelled follow-ups: the slope-by-slope rerun of 2021-25 (runner check above), and the Greek 2026-27 application, where the headline can be used only as a prompt to look, not as a danger rating.

### Off-the-shelf comparison method (fixed 2026-12-29, before any of it is scored)

**Question** (user, 2026-12-29): were our hand-picked rules the weak point? Score rules taken as published, with nothing tuned on our data, next to ours, under the same final headline rule.

**This is a comparison on seen data, not a test.** All five seasons (2021-26) have been opened. The rules below come from the literature and AWSOME, with their published settings, so there is nothing to fit; the rule list, settings and mappings are fixed here before anything is scored and are not changed after. A rule that does better becomes a candidate for a real test on unseen data (the 2026-27 EAWS season and the Greek field labels), not a pass.

**Rules** ([`trial/eu_round.py`](../trial/eu_round.py) docstring; EAWS problems they are scored against in brackets):
- **AVAPRO as shipped** (AWSOME snowpacktools; Reuter et al. 2022, Monti & Schweizer 2013, Mayer et al. 2022): `avapro_template.ini` unchanged, station mode, as in test 2. Daily flags: non-persistent slab `AVnap` (new snow, wind slab), persistent `AVpap` and deep persistent `AVdap` (persistent weak layers), wet snow `AVwap` (wet snow, gliding snow).
- **`P77`**: any layer with punstable ≥ 0.77 (Mayer et al. 2022), without our persistent-grain condition, at 09:00 UTC (new snow, wind slab, persistent weak layers).
- **`LWCi`**: Mitterer et al. (ISSW 2013) LWC index, the thickness-weighted mean liquid water of the whole snowpack divided by 3 % by volume, ≥ 1 (completely wetted, which the paper names the time of maximum instability; it gives no lower onset value), at 12:00 UTC (wet snow, gliding snow).
- Not included: SK38 / RTA on their own (no published cut-off we could confirm; AVAPRO uses RTA internally) and the Swiss danger-level random forest (Pérez-Guillén et al. 2022; needs its trained model and Swiss-style inputs, to be checked separately).

**Headline sets**, each under the final rule (a region-day is flagged when any rule of the set fires on any slope-point in any setup; pass = level 3+ ≥ 90 %, level 4+ ≥ 98 %, level 1 ≤ ⅔ of level 3+): (a) ours, frozen variant I; (b) AVAPRO, any of its four problems; (c) `P77` or `LWCi`. Per-signal hit / guard / aspect numbers as for our signals.

**Step 1, go / no-go on one season (added 2026-12-29, user, before anything was scored):** 2025-26 first (all three setups; the season our headline failed; ours already scored on it). Sets (b) and (c) are scored on it next to (a) rerun slope by slope. **Go** to the other seasons only if an off-the-shelf set (i) passes the final rule on 2025-26, or (ii) beats ours on level 3+ flagged without a higher level-1 rate, or has a lower level-1 rate without a lower level 3+ (each compared to (a) on the same slope-by-slope run, whole points, so the 0.1-point gold margin can't decide it). Otherwise stop. One season is noisy: a "go" means the full comparison is worth running, not that a set is better.

**Runner:** all five seasons rerun **slope by slope** (`--per-slope`, the runner check above) into `runs/eu/model-perslope`, keeping the stored combined-runner results. This is also the planned slope-by-slope rerun: our frozen set (a) is rescored on it next to its stored scores. Profiles and their time series are kept xz-compressed (`--archive-profiles`, user, 2026-12-29; a slope's 91 MB profile becomes 11 MB, gzip gave 23 MB), so later rules can be computed without rerunning SNOWPACK. Scored once with `eu_score.py --season 2021 2022 2023 2024 2025 --m3 M3c`, pooled and per season.

### Off-the-shelf go / no-go, season 2025-26 (2026-12-30)

All three setups rerun slope by slope (`runs/eu/model-perslope`, 44 regions, 17,252 region-setup-days, no runner errors; 25 h including 5½ h of standby); scored once with `eu_score.py --season 2025 --m3 M3c`. Profiles kept xz-compressed: 12 GB for the season.

| Set (same run, final rule) | Level 3+ | Level 4+ | Level 1 (limit ⅔ of level 3+) | Pass |
|---|---|---|---|---|
| (a) Ours, frozen variant I | 88 % (2005 / 2286) | 98 % (330 / 338: 97.6, fails) | 58 % (419 / 727; limit 58.5, passes) | no |
| (b) AVAPRO as shipped, any problem | 97 % | 100 % | 68 % (limit 64) | no |
| (c) Literature, P77 or LWCi | 96 % | 97 % | 79 % (limit 64) | no |

**Verdict: no-go.** Neither (b) nor (c) passes, and each flags more level-3+ days only with a higher level-1 rate (b: +9 and +10 points; c: +8 and +21), so neither beats (a) under the rule fixed beforehand. The full off-the-shelf rerun of 2021-24 is not started. AVAPRO failed on 3 slopes (IT-MeteoMont-11-2, 2,000 m E, SE, NW; an internal `KeyError`); their AVAPRO flags count as never firing, which favours (a) slightly, too little to change the verdict.

Notes, not used for any decision: (b) is the only set that meets both catch rules (1 and 2); it misses rule 3 by 4 points. Per signal, AVAPRO's wet-snow flag (29 / 14 %) and the LWC index (45 / 17 %) separate their problem days about as well as M3c (14 / 7 %) while firing more often. Run slope by slope, our frozen set scores 88 / 97.6 / 58, against 88 / 98.2 / 59 in the combined-runner gold run: the runner difference moves rule 2 across its line, so a one-point margin on a single season is not meaningful.

### Rule sets and hybrids, first scores (2026-12-30)

[`trial/eu_sets.py`](../trial/eu_sets.py), Apennines (holdout A) left out. Level 3+ / level 4+ / level 1 region-days flagged; ✓ = passes the final rule. Tuning: 2021-24, stored signals (combined runner), 43,612 region-setup-days. Second look: 2025-26 slope by slope, **seen**, 14,081 region-setup-days.

| Set | 2021-24 pooled | 2025-26 (seen) |
|---|---|---|
| 1. Ours, frozen | 92 / 99 / 57 ✓ | 90 / 98 / 60 |
| 2. Ours, all signals | 98 / 100 / 80 | 98 / 98 / 74 |
| 3. AVAPRO as shipped | n/a | 96 / 100 / 65 |
| 4. Literature | n/a | 97 / 97 / 81 |
| 5. Field rules E1-E6 | 67 / 94 / 30 | 67 / 87 / 46 |
| 5b. Field rules without our numbers | 55 / 87 / 9 | 52 / 80 / 5 |
| 6. Weather only E1-E4 | 47 / 89 / 4 | 49 / 80 / 2 |
| 6b. M5 + M5r | 36 / 80 / 1 | 36 / 73 / 1 |
| 7. M5 only | 35 / 80 / 1 | 36 / 73 / 1 |
| 9a. Ours with gr-v1-lite | 88 / 98 / 35 | 85 / 97 / 27 |
| 9b. Ours with north thin weak layers | 69 / 91 / 42 | 57 / 79 / 52 |
| 9c. Ours plus wind and warming | 92 / 99 / 57 ✓ | 90 / 98 / 60 |
| 9d. gr-v1-lite plus wind and warming | 89 / 98 / 36 | 85 / 97 / 28 |
| 9e. 9d plus a basal weak layer at any time | 89.8 / 98.5 / 45.5 | 87 / 97 / 44 |
| 10. gr-v1 headline (exact PWL) | n/a | 80.4 / 96.0 / 14.4 |

**gr-v1 small check (decision rule above), 2025-26 slope by slope, Apennines left out:** set 10 80.4 / 96.0 / 14.4 against 9a (PWL-lite) 84.6 / 96.9 / 27.5. Set 10 does not pass; it cuts level 1 by 13 points but loses 4.2 points of level 3+ (the rule allows 1), and it gains no level 3+. **No rerun of 2021-24 is proposed; PWL-lite stands in for PWL there.** The depth window (top 20-94 cm) is what separates the two: it halves the level-1 alarms again and misses one level-3+ region-day in five. For the Greek forecast this means gr-v1's headline, on European data, is silent on about 20 % of level-3+ region-days (the frozen set: 10 %).

Read: the field rules fire on very few quiet days but miss a third to two-thirds of level-3+ days. Requiring a weak layer to be loaded in the last week (9a, 9d) cuts the level-1 alarms from 57 to 35-36 % on 2021-24 (60 to 27-28 % on 2025-26) for 3-5 points of level 3+; level 4+ stays at 97-98 %. Wind and warming (E3, E4) add almost nothing to our set (9c = 1). E6 (north slopes with thin snow) loses too much. No hybrid passes yet; 9d misses rule 1 by 1 point on 2021-24. 9e (scored after 9a-9d) misses it by 0.2 points (89.8 %; ours 91.6 / 99.0 / 56.8 to one decimal) and meets rules 2 and 3 with 11 points fewer level-1 alarms than ours; on 2025-26 (seen) it misses rules 1 and 2. A 0.2-point miss is inside the season-to-season noise, so it is reported as a miss, and 9e is not tuned further to cross the line.

### Holdouts for the tuning phase (fixed 2026-12-30, user, before the go / no-go is scored and before any new rule is tried)

**Why:** after the go / no-go, new rule variants are tuned on 2021-24 (user, 2026-12-30). All five seasons of the 44 regions have been seen, so two sets are kept out of the tuning to check the result on.

**A. Apennine holdout (seen data, kept out of the tuning).** The 8 IT-MeteoMont regions: 10-2, 11-1, 11-2, 11-3, 11-5, 12-1, 13-3, 14-1 (a whole range, so neighbouring regions with shared weather can't leak into it). They were scored in rounds 1-3 and the gold test, so this guards only against fitting the *new* rules to them, not against the earlier choices. Every tuning score on 2021-24 is computed without them. They are scored once, at the end, all seasons, for the variants chosen by then, with no change after. The 2025-26 go / no-go, fixed earlier, still includes them.

**B. Unseen regions (never modelled or scored).** The 11 regions left out by the 2,000 m rule whose highest sample is 1,800-1,999 m: SI-10 (1,958 m), RO-2 (1,959), IT-MeteoMont-11-4 (1,954), -11-6 (1,944), -12-2 (1,927), -13-2 (1,986), -08-2 (1,810), SI-1 (1,896), SI-4 (1,872), IT-57-AP-01 (1,882), ES-NA (1,857). Their 2025-26 labels were downloaded with the rest and never scored. Season 2025-26, all three setups, slope by slope, with archived profiles, into a separate folder (`runs/eu/model-holdout`) so no other scoring can include them. One band per region at the highest sample rounded down to 100 m (for example 1,900 m), 8 aspects, otherwise the European method unchanged. Scored **once, at the very end**, for the final variant and the off-the-shelf sets, under the final rule. Nothing about them is looked at before then. Limits: they are lower than the other regions (a test of how the rules carry over to lower Greek ranges, which is useful in itself), and they share the 2025-26 weather with seen neighbours, so they are not fully independent of the gold test.

**Sets for the holdout score (fixed 2026-12-30, user, after holdout B was run and before either holdout was scored):** 1 (ours, frozen), 9d (weak layer only when loaded in the last 7 days, plus wind with snow and warming after snow), 9e (9d plus a basal weak layer at any time), 10 (gr-v1 headline), 3 (AVAPRO as shipped), 7 (≥ 30 cm new snow in 72 h only). Under the final rule, any setup, one decimal. Scored once each, with no change after:
- **A**, the 8 Apennine regions only: 2021-25 from the stored signals (`runs/eu/model`, sets 1, 9d, 9e, 7; sets 3 and 10 are n/a there), and 2025-26 slope by slope (`runs/eu/model-perslope`, all six sets).
- **B**, the 11 unseen regions: 2025-26 slope by slope (`runs/eu/model-holdout`, all six sets).

**Holdout results (scored once, 2026-12-30; [`trial/eu_sets.py`](../trial/eu_sets.py) `--only-apennines` / `--points`).** Level 3+ / level 4+ / level 1 flagged (%), day counts in brackets; ✓ = passes the final rule.

| Set | A, Apennines 2021-26, stored signals | A, Apennines 2025-26, slope by slope | B, unseen regions 2025-26 |
|---|---|---|---|
| 1. Ours, frozen | 77.7 / 100 / 46.9 (488/628, 19/19, 499/1064) | 72.1 / 100 / 52.6 (209/290, 13/13, 120/228) | 88.2 / 100 / 56.1 (246/279, 20/20, 275/490) |
| 9d. Loaded weak layer + wind + warming | 71.3 / 100 / 36.7 | 68.3 / 100 / 32.5 | 84.9 / 100 / 37.1 |
| 9e. 9d + basal weak layer | 74.2 / 100 / 42.8 | 69.3 / 100 / 46.1 | 88.9 / 100 / 48.2 |
| 10. gr-v1 headline | n/a | 66.2 / 100 / 25.0 | 73.1 / 100 / 28.6 |
| 3. AVAPRO as shipped | n/a | 97.6 / 100 / 72.8 | **98.6 / 100 / 63.7 ✓** (275/279, 20/20, 312/490) |
| 7. M5 only | 26.1 / 78.9 / 4.3 | 27.9 / 76.9 / 7.0 | 29.4 / 85.0 / 7.1 |

Read:
- **Our rules carry over worse than they tuned.** Ours drops from 92 % of level-3+ days on the tuning regions to 88 % on the unseen regions and 72-78 % in the Apennines; the low-alarm hybrids drop with it. The Apennines are the closest of the European ranges to the Greek ones (low, Mediterranean, short snow seasons), so this is the result that matters most for Greece.
- **AVAPRO as shipped is the only set that holds up.** It catches 98-99 % of level-3+ days in both holdouts and passes the final rule on the unseen regions; in the Apennines it misses only rule 3 (72.8 % level-1 alarms against ⅔ of 97.6 = 65.1 %). On the tuning regions 2025-26 it was 96.5 / 100 / 67.5 (go / no-go).
- **gr-v1's headline misses a quarter to a third of level-3+ days** off the tuning regions (66-73 %).
- Level 4+ is caught by every set but M5 alone, on few days (13-20).
- Limits: the Apennine 2025-26 and unseen-region samples are small (279-290 level-3+ region-days); the unseen regions share the 2025-26 weather with seen neighbours.

### AVAPRO test on 2021-24 (fixed 2026-12-30, user, before the run)

**Why:** AVAPRO as shipped was chosen after the holdouts, so they no longer count as unseen. AVAPRO has never been scored on 2021-24 (the combined runner kept no profiles, so its flags don't exist there): these four seasons are its clean test.

- **Run:** the 44 regions, seasons 2021-22 to 2024-25, slope by slope, profiles archived, into `runs/eu/model-perslope` (2021-22 and 2022-23 with the two ECMWF setups; ICON from 2023). The European method otherwise unchanged.
- **Test:** set 3, AVAPRO as shipped (AVnap, AVpap, AVdap, AVwap; `avapro_template.ini` unchanged), under the final rule (level 3+ ≥ 90 %, level 4+ ≥ 98 %, level 1 ≤ ⅔ of level 3+), pooled over 2021-24 with the Apennines included (they are no longer held out for AVAPRO); also shown per season and for the Apennines alone. Set 1 (ours, frozen) is shown beside it for comparison only. Scored once, after all four seasons finish, with no change after.
- **Decision:** AVAPRO becomes the headline signal if it passes pooled. If it misses only rule 3 (too many level-1 alarms), the result is reported as is and the user decides (false alarms are the favoured error). If it misses rule 1 or 2, it does not replace set 1.

**Result (2026-12-31, scored once; `runs/eu/avapro-test-2021-24.md`, `runs/eu/avapro-test-2021-24-apennines.md`): AVAPRO misses rule 2 (level 4+) and rule 3 (level 1), so under the fixed decision it does not replace set 1.**

The run: all 169 region-seasons (44 regions × 4 seasons, less those with no bulletins), slope by slope, on GitHub Actions (run 52938933634, one job rerun as 52942728670 after a SNOWPACK download timeout) plus the 20 region-seasons this PC had finished. The control region (RO-1 2021-22) reran in the cloud with signals and all 32 profiles identical to this PC's. No region-season failed; on about 50 of them 1-8 slopes of one setup "stopped early" (SNOWPACK ended that slope's season before its end), mostly one or two Tirol-setup slopes, in a few a whole band of 8 in one setup (ES-CL, FR-41, FR-67 2023 and FR-74 2022 in ECMWF ISWR; AD-01, FR-70, FR-72, FR-73, ES-CT-PA, ES-CT-RF, IT-MeteoMont-11-2, IT-MeteoMont-14-1 2023, FR-40, FR-70 2024 in ICON-EU). A day is flagged when any setup flags it, so the other setups still cover those days.

Pooled over 2021-24, Apennines included (49,700 region-setup-days); level 3+ / level 4+ / level 1 region-days flagged, %:

| Set | Pooled | 2021-22 | 2022-23 | 2023-24 | 2024-25 |
|---|---|---|---|---|---|
| 3. AVAPRO as shipped | **93.8 / 95.2 / 72.7** (4105/4378, 394/414, 3502/4815) | 92 / 96 / 97 | 95 / 99 / 72 | 96 / 99 / 69 | 92 / 88 / 68 |
| 1. Ours, frozen (for comparison) | 89.8 / 98.8 / 52.7 (3932/4378, 409/414, 2539/4815) | 88 / 99 / 71 | 88 / 100 / 45 | 92 / 100 / 50 ✓ | 90 / 96 / 60 |

The three rules for AVAPRO:
1. **Level 3+ ≥ 90 %: passes** (93.8 %; it catches 173 more level-3+ region-days than set 1).
2. **Level 4+ ≥ 98 %: misses** (95.2 %: 20 of 414 level-4+ region-days not flagged, against 5 for set 1). Most of the gap is 2024-25 (88 %).
3. **Level-1 rate ≤ ⅔ of the level-3+ rate: misses** (72.7 % against ⅔ × 93.8 = 62.5 %).

Apennines alone (6,088 region-setup-days; 2021-22 has no Apennine level-3+ days; only 6 level-4+ days): AVAPRO 87.9 / 100 / 61.5, set 1 81.1 / 100 / 42.2. AVAPRO's Apennine seasons swing widely: 100 % of level-3+ days in 2022-23, 46 % in 2023-24, 82 % in 2024-25.

Read:
- **AVAPRO catches more of the level-3+ days than ours, but misses more of the level-4+ days.** For the user's principle (a missed dangerous day is the worst error), rule 2 is the one that counts most, and set 1 holds it better (98.8 against 95.2 %). AVAPRO's extra catches at level 3 come with many more level-1 alarms (73 against 53 %).
- **Neither set passes pooled.** Set 1 misses rule 1 narrowly (89.8 against 90 %) and passes the other two; it passes all three only in 2023-24.
- **AVAPRO's 2023-24 Apennine score (46 %) is not explained here.** It could be real or a run artefact (several ICON-EU Apennine bands stopped early that season, but the ECMWF setups cover the same days). It is reported as it is; checking it would be a look at seen data and must not change this result.
- By the rule fixed before the run, AVAPRO does not replace set 1 as the headline signal. The model choice stays with the user.

### AVAPRO on the Greek season 2025-26 (fixed 2026-12-30, user, before it is computed)

**Why:** a check of how AVAPRO behaves on the Greek ranges, not a pass / fail test: the Greek labels are weak (national bulletins, few and generic, already used in tests 6-7c) and the tester reports are mock data.

- **Data (corrected 2026-12-30, before anything was computed):** the Greek runner's profiles (`runs/gr/season`) are of the current season (from 1 Oct 2026) and have no SNOWPACK output time series, which AVAPRO needs, so they can't be used. Instead the Greek forecast's ranges are run for 2025-26 with the European method (`trial/eu_round.py`, slope by slope, the same setups, 8 aspects, profiles archived, into `runs/eu/model-greece`), after the 2021-24 rerun. AVAPRO as shipped at 09:00 UTC per slope and day; set 1 from the same run. Nothing in `runs/gr` is changed.
- **Reported, not judged:** (1) the share of snow days on which AVAPRO fires, per range and over all ranges, set beside set 1's rate from the same profiles' stored signals where they exist; (2) the Vardousia accident (25 Dec 2025): whether AVAPRO fires on 24 or 25 Dec on the E or N slopes at 2,140-2,300 m (already true in test 2 on our own run, this checks the Greek runner's profiles); (3) AVAPRO's daily rate on the days of the Greek bulletins, by their stated level.

### Wind check: 10 m wind against free-air wind, European regions (2026-12-30, descriptive)

**Why:** the user noticed that the European runs use the models' 10 m wind, while the free-air wind at the same height is forecast much stronger. Descriptive only, no pass criteria ([script](../trial/eu_wind_check.py), `runs/eu/wind-check*.md`). Sample: 2 tuning regions per country (FR, SI, RO, AD, ES; Apennines left out), top band, snow days (≥ 5 mm of snow in the 72 h before 09:00 UTC, Dec-Apr), hourly wind over those 72 h. 10 m: ECMWF IFS 9 km, as the runs use it. Free air: ECMWF IFS 0.25°, between 850 and 700 hPa at the band's height, as the Greek forecast uses since 2026-12-30.

- **Where the 10 m wind is used:** the SNOWPACK forcing (`VW`, with drift off), M4 (wind slab: ≥ 5 mm of snow, then ≥ 3 h of wind ≥ 7.7 m/s, on lee slopes), E3 (new snow with wind), and PWL-lite's wind loading (through M4). Set 1, the frozen headline, has no wind rule.
- **The gap is confirmed:** median 2.1 m/s at 10 m against 6.9-7.3 m/s in the free air (10 m ≈ 0.3 of free air, as test 7 found in Greece); hours ≥ 7.7 m/s: 0-1 % against 43-47 %.
- **Free-air wind in the archive:** none in 2021-22 and 2022-23; 41 % of 2023-24's hours (it starts during that season); all of 2024-25 (and ICON-EU's levels from Aug-Sep 2023). So the 2021-24 seasons can't be rerun with it, and the AVAPRO test on 2021-24 stays on the 10 m wind, as AVAPRO was run on 2025-26 and the holdouts.
- **M4 with the free-air wind, unchanged 7.7 m/s:** fires on 29-48 % of the days whose bulletin names wind slab, but on 38-66 % of the other snow days (10 m: 0 % and 5-8 %). It wakes up, but fires on most snow days and is not selective. (In this sample only Slovenia's bulletins name wind slab on snow days, so the selectivity rests on them.)
- **Not measured:** the effect on SNOWPACK's snowpack (new-snow density, settling, slab structure) and on AVAPRO's wind-slab problem, which reads SNOWPACK's wind transport. Feeding free-air wind as `VW` would also overstate the turbulent fluxes on sheltered slopes; the drift-only column `VW_DRIFT`, as in tests 7b-7c, is the cleaner way.

### Wind-slab threshold for the free-air wind (method fixed 2026-12-31, user: "fix the threshold now", before any variant is scored)

**Why:** the Greek forecast now reads the free-air wind (ECMWF IFS 0.25°, 850-700 hPa at the point's height) but keeps M4's 7.7 m/s, set for the 10 m wind, so its wind-slab rule fires on almost every snowfall. The first check of the free-air-wind round; weather only, no SNOWPACK, so the 2021-24 rerun is untouched. [Script](../trial/eu_wind_fit.py), output `runs/eu/wind-fit.md`.

- **Data:** the European tuning regions (Apennines left out), season **2024-25** (the only full tuning season with free-air wind), top band of each region, Dec-Apr. Snow and temperature from ECMWF IFS 9 km at the band (as the runs); wind from ECMWF IFS 0.25° free air at the band's height (as the Greek forecast).
- **Labels:** a wind-slab day = the bulletin names wind slab on the band; other days = every other bulletin day. The count of wind-slab days per country is reported first. Countries whose bulletins never name wind slab in the season are left out of the scoring (their bulletins carry no wind-slab information) and listed.
- **Variants (16):** M4's logic (snow, then wind hours, lee slopes within 67.5° of the downwind direction) with threshold 7.7, 10, 12.5 or 15 m/s; at least 3 or 6 hours of that wind after the first snow hour in the 72 h before 09:00 UTC; snow condition ≥ 5 mm in those 72 h (as M4), or ≥ 5 mm in the 7 days before with the wind hours counted in the 72 h (old snow the wind can still move).
- **Criteria (as test 7):** 1. fires (any aspect) on ≥ 50 % of wind-slab region-days; 2. fires on ≤ 20 % of the other bulletin region-days; 3. on wind-slab days whose bulletin names aspects, fires more often on the named aspects than on the others, pooled.
- **Choice:** among the variants meeting all three, the one with the highest share on wind-slab days; a tie goes to the lower rate on other days, then to the higher threshold. If none meets all three, no threshold is proposed, and the variants are reported as they are.
- **Second look:** the chosen variant on 2025-26 (seen data), same regions, reported, not judged. The Greek wind-slab bulletin days (tests 7-7c) follow as a separate check.
- The result goes to the Greek forecast's owner; `gr_forecast.py` is not changed from here.

**Result (2026-12-31, 2024-25, scored once; `runs/eu/wind-fit.md`): no variant meets all three criteria, so no threshold is proposed.**
- **Labels:** only Spain (729 wind-slab days of 1,835) and Slovenia (328 of 411) name wind slab on the band. France (1,654 bulletin days), Andorra (453) and Romania (755) never do, which is unlikely for real bulletins. It points to a gap in how their problems were read (to be checked in `eu_bulletins.py`; the headline scores use the danger levels and are not affected). The scoring rests on Spain and Slovenia.
- **Which days: weak.** Every variant fires on wind-slab days only about 1.5 times as often as on other days: at 7.7 m/s / 3 h / 72 h, 47 % against 31 %; at 10 m/s / 6 h / 72 h, 32 % against 19 % (the only variant within criterion 2, but far from criterion 1); with snow from the 7 days before, 52-67 % against 35-49 %. No threshold separates wind-slab days from other days: on most snowy days some wind blows above it.
- **Which slopes: strong.** On wind-slab days with named aspects, the rule fires on the named aspects 6-12 times as often as on the others (7.7 m/s: 26 against 4 %; 12.5 m/s: 14 against 1 %). The free-air wind's direction puts the lee slopes in the right place.
- **Reading:** with the free-air wind, M4 is a sound pointer to *which slopes* are loaded once snow and wind come together, not a test of *whether* a day has a wind-slab problem. Raising the threshold trades catch for quiet days almost one for one. Nothing here is a tuned choice; any threshold picked from this table would be post-hoc and need new labels.

**Label gap explained, and the direction check on a wider sample (method fixed 2026-12-31, before it is run; user agreed via the app session).** In the EAWS archive the French bulletins carry no structured avalanche problems (only French text and the aspects most at risk), Andorra's only danger levels, and Romania's a multi-day Romanian text. `eu_bulletins.py` reads what is there; nothing is lost. The Italian bulletins (MeteoMont, IT-57) do carry problems with aspects. **The question:** does the direction finding (on wind-slab days, the rule fires on the bulletin's named aspects more often than on the others) hold on samples it was not found on? Same script and 16 variants; criterion 3 only, read for every variant; holds if named > other in all of them. Samples: (1) the Apennines, 2024-25; (2) the tuning regions, 2025-26 (Spain, Slovenia, seen); (3) the 11 unseen regions, 2025-26 (Slovenia, Spain, Italy, Romania). Holdouts A and B are scored and closed, so they serve here as independent samples, not as tests of the frozen sets.

**Direction result (2026-12-31; `runs/eu/wind-dir-*.md`): it holds wherever the bulletins give aspects.**
- **Tuning regions, 2025-26 (Spain, Slovenia; 1,247 wind-slab days):** named > other in all 16 variants, 3-6 times (7.7 m/s / 3 h / 72 h: 25 against 7 %).
- **Unseen regions, 2025-26 (Slovenia, Italy; 404 wind-slab days):** named > other in all 16 variants, 4-6 times (22 against 5 %).
- **Apennines, 2024-25: no information.** MeteoMont's wind-slab problems carry no aspects (only the type), so criterion 3 can't be read (0 against 0 %). Their day rates follow the same pattern as elsewhere: 51 % of wind-slab days against 27 % of the others at 7.7 m/s / 3 h / 72 h.
- **Day selection, read once more (not used for a choice):** on 2025-26 in the tuning regions, several variants meet all three criteria (7.7 m/s / 3 h / 72 h: 55 against 10 %), but not on 2024-25, nor in the unseen regions (54 against 24 %). How well the wind picks the *days* varies from season to season; the *slopes* hold everywhere it can be checked.

### Wind slab in the level table (method fixed 2026-12-31, user, before any variant is built)

**Why:** the Greek forecast's level comes from a lookup table (`gr_level.py`, "level-v0"): the problems that fire (agreed by at least two setups, "+1" when another fires in one setup only) → the upper quartile of the European bulletin levels for that combination, falling back to the number of agreed problems when a cell has under 30 region-days. It was built when M4 ran on the 10 m wind and almost never fired. With the free-air wind M4 fires on most snowfalls, so the forecast lands in cells built with almost no wind-slab days. Which way of letting wind slab into the table matches the bulletins best? [Script](../trial/eu_level_wind.py), output `runs/eu/level-wind.md`; `gr_level.py` and `gr_forecast.py` are not changed.

- **Problems** as gr-v1: new snow (M5, M5r), wind slab (M4), persistent weak layers (PWL-lite here, as the seasons without profiles; and M1d), wet snow (M3c). Wind slab with the free-air wind: M4's logic at 7.7 m/s, 3 h, snow in the 72 h (as the Greek forecast now), per slope, per setup (snow from the setup's model, wind from ECMWF IFS 0.25° at the band).
- **Variants:**
  - **(0) today:** the table built with the 10 m M4, read with the free-air M4 (what the Greek forecast does now);
  - **(a)** the table rebuilt with the free-air M4 counted as a problem like the others;
  - **(b)** wind slab left out of the table (it only names the slopes);
  - **(c)** wind slab counted only on setups where new snow also fires (wind reshapes a new-snow day, it doesn't make a problem on its own).
- **Built on** 2024-25, tuning regions (Apennines left out), with the table's own rules (upper quartile, cells of at least 30). **Judged on** 2025-26, the same regions, slope by slope (seen data; the only other season with free-air wind); 2024-25 in-sample is also shown.
- **Measures:** share of level 3+ region-days estimated below 3 (missed); share of level 1-2 region-days estimated at 3 or more (over-warned); exact; within one.
- **Choice (false alarms preferred over misses):** the lowest share of missed level 3+ days on 2025-26; within 1 point of the lowest, the higher exact share; then the simpler variant (b before c before a). The result goes to the app session.

**Result (2026-12-31, built once, judged once; `runs/eu/level-wind.md`). Chosen by the fixed rule: (a), wind slab on the free-air wind counted as a problem in the table.** 2025-26, 4,541 region-days (1,996 at level 3+):

| Variant | Level 3+ missed | Level 1-2 over-warned (3+) | Exact | Within one |
|---|---|---|---|---|
| (0) today: 10 m table, free-air M4 | 17.5 % | 29.0 % | 60.3 % | 97.6 % |
| **(a) free-air M4 as a problem** | **18.2 %** | 27.9 % | 60.6 % | 97.6 % |
| (b) wind slab left out | 23.9 % | 20.3 % | 61.6 % | 98.3 % |
| (c) wind slab only with new snow | 23.9 % | 20.3 % | 61.6 % | 98.3 % |

- **Wind slab in the level catches about 6 points more level-3+ days** (18 against 24 % missed) for about 8 points more over-warning on level 1-2 days. Under the rule (misses weigh more than false alarms) it stays in the level. The direction finding still holds: it names the slopes.
- **(c) equals (b):** new snow (M5, ≥ 30 cm in 72 h) and the free-air M4 are almost never both agreed by two setups on the same day, so "only with new snow" removes nearly all wind-slab cells.
- **Today's forecast (0) is not running high against the rebuilt table:** it misses and over-warns about as much as (a). The 10 m table's fallback ("one more agreed problem" → 3) already gives wind-slab days a 3.
- **Limits:** built on one season (2024-25, in-sample there) and judged on seen data (2025-26); whichever variant, the table misses about one level-3+ day in five.
- **Reference row (added after the result, at the app session's request; not used for the choice):** plain gr-v1, M4 on the 10 m wind, wind slab in the level, the 10 m table: 20.2 % of level-3+ days missed, 23.6 % over-warned, 61.6 % exact, 98.0 % within one. M4 (any setup and slope) on wind-slab region-days against the others: 10 m wind 12.0 against 12.3 % (2024-25) and 17.5 against 11.5 % (2025-26); free-air wind 51.7 against 41.0 % and 56.8 against 36.2 %.

### 10 m against free-air wind by country (2026-12-31, descriptive, for the user via the app session)

M4 at 7.7 m/s / 3 h / 72 h with each wind; regions whose bulletins name wind slab (tuning regions, Apennines, unseen regions); [script](../trial/eu_wind_table.py), `runs/eu/wind-table.md`. Pooled (Spain, Slovenia, Italy):

| Season | Wind | Wind-slab days | Other snow days | Named vs other aspects | Level 2025-26: missed / over-warned / exact |
|---|---|---|---|---|---|
| 2024-25 | 10 m | 3 % | 2 % | 1 vs 0 % | - |
| 2024-25 | free air | 48 % | 72 % | 26 vs 4 % | - |
| 2025-26 | 10 m | 4 % | 1 % | 1 vs 0 % | 23.8 / 29.4 / 50.2 % |
| 2025-26 | free air | 57 % | 77 % | 25 vs 7 % | 22.0 / 35.6 / 49.1 % |

- **On snow days the free-air M4 fires on most of them, wind-slab named or not** (other snow days ≥ 5 mm in 72 h: 56-87 % by country, at or above its rate on wind-slab days). Wind-slab days include days without new snow, where M4 can't fire, so column 1 is lower than it would be on snow days alone. On the 10 m wind M4 hardly fires at all (0-6 %).
- **Direction holds in every country with aspects:** Spain 28 vs 5-11 %, Slovenia 21-24 vs 4-6 %, Italy (2025-26, IT-57 and the unseen MeteoMont regions) 29 vs 19 %, the weakest.
- **Level:** with the free-air M4 in the level, 1-2.4 points fewer level-3+ days are missed in each country (all: 23.8 → 22.0 %) and 3-8 points more level 1-2 days are over-warned (all: 29.4 → 35.6 %).

### Wind loading on weak layers, V1 and V2 (method fixed 2026-12-31, user via the app session, before any scoring)

**Why:** the free-air wind places the loaded slopes well but can't pick the days. Two ways to let it act only where it meets a weak layer. Same data and table method as "Wind slab in the level table" (built on 2024-25, judged on 2025-26, the tuning regions whose bulletins name wind slab, by country: Spain, Slovenia; Italy only where profiles exist), against plain gr-v1 (10 m wind) and (0) (free-air M4 alone in the level).

- **V1, wind loading as a load on a weak layer:** the weak-layer rule's wind loading reads the free-air M4 (7.7 m/s, 3 h, 72 h, on the lee slopes) instead of the 10 m M4. Everything else as gr-v1.1; M4 alone is not in the level. **Now, lite form:** PWL-lite (A-22 on the slope, loaded in the 7 days: ≥ 20 cm of new snow, the free-air M4 on the day or the 4 before, or ≥ 3 rain hours), as the level tables so far, built on 2024-25 and judged on 2025-26 ([script](../trial/eu_wind_layers.py)). **Exact form** (gr-v1's PWL with its depth window, `weather_loaded` on the free-air wind): only after the 2021-24 rerun has archived the 2024-25 profiles; it would be a new weak-layer rule, so it is computed in the scoring script, not in `eu_round.py`'s PWL (set 10 stays gr-v1).
- **V2, wind slab only where both meet:** wind slab fires on a slope only when the free-air M4 fires there and the snow younger than 3 days lies on a weak base: a crust or a persistent grain (facets, depth hoar, surface hoar) within 3 cm of its base (`near_base`, as M2 uses it). Two setups must agree, as for weak layers. In the level as a problem. `near_base` needs the profiles, so V2 waits for the 2024-25 profiles too.
- **Measures, each variant:** 1. share of wind-slab region-days its rule fires on, against the other snow days (≥ 5 mm in the 72 h); 2. on wind-slab days with named aspects, firing on the named aspects against the others; 3. the level: % of level-3+ days missed / % of level 1-2 over-warned / % exact. Reported, not chosen from; the user decides. `gr_forecast.py` is not changed from here.

**V1-lite result (2026-12-31; `runs/eu/wind-layers.md`).** 2025-26, all tuning regions: gr-v1 (10 m M4 in the level) 20.2 / 23.6 / 61.6 %; (0) free-air M4 in the level 17.5 / 29.0 / 60.3 %; **V1-lite 22.3 / 23.7 / 61.3 %** (missed / over-warned / exact). Spain and Slovenia only (780 level-3+ days): 17.4 / 21.5, 15.1 / 27.0 and 19.9 / 22.3 % missed / over-warned.
- **V1-lite misses the most level-3+ days:** taking M4 out of the level costs more than the extra weak-layer loading wins back.
- **It doesn't place the slopes:** on wind-slab days the wind-loaded weak layer fires on named aspects about as often as on the others (Slovenia 57-60 against 57-70 %; Spain better, 47-75 against 16-41 %), since weak layers lie on many aspects.
- Rule rates here count stored M4 on any band, slope and setup, so gr-v1's M4 rates are higher than in the top-band country table.

### European drift round, small run first (method fixed 2026-12-31, user, before any drift run)

**Why:** the European runs have drift off (A-11) and wind slab is the Greek mountains' main problem. The user's order: the AVAPRO rerun first, then SNOWPACK with drift on the free-air wind; a small run proves it before the full round (about 1-1.5 days).

**Runner** ([script](../trial/eu_drift.py), output `runs/eu/model-drift/`): the Greek drift runner unchanged ([test 7c-v5](#test-7c-v5-method-test-7c-rerun-with-the-v5-runner-fixed-2026-12-05-before-the-run): v5, restart only where a run breaks), at the European points.
- Per region, season, setup and band: two SNOWPACK runs, each a flat station plus 4 virtual slopes at 30° with snow erosion and redistribution on: N/E/S/W, and NE/SE/SW/NW with the drift direction turned by −45°.
- Setups: ECMWF and ICON-EU (`iswr`, +1.2 °C), as in the Greek drift tests; Tirol is not run with drift.
- **Drift wind:** the free-air wind at the band's height (ECMWF IFS 0.25°, 850-700 hPa, as in the wind checks) as `VW_DRIFT` and `DW`; the 10 m wind still drives the energy balance. No drift at or above +1.2 °C (test 7c's switch).
- **Seasons with free-air wind only:** 2024-25 and 2025-26 (plus the 11 unseen regions in 2025-26).
- Signals: the same per-slope signals as the round (`eu_round.signals`), so every rule set can be scored on them, plus test 7b's drift surplus against the same slope and setup without drift: **WSf** ≥ 10 cm more snow ≤ 3 days old, **WSo** ≥ 20 cm more snow ≤ 14 days old. AVAPRO is not computed (it needs a per-slope time series the virtual slopes don't write).

**Small run:** 2025-26, 4 tuning regions whose bulletins name wind slab with aspects: SI-3, SI-6, ES-CT-PA, ES-CT-RF; both setups.
- **Runner passes:** ≥ 95 % of runs complete the season, and days without drift ≤ 1 % of run-days (test 8c's criteria 1-2).
- **Drift helps (go for the full round)** if both hold, on these regions' region-days, against the free-air M4 (7.7 m/s, 3 h, 72 h) on the same days: (1) WSf's rate on wind-slab days divided by its rate on other snow days is higher than M4's; (2) on wind-slab days with named aspects, WSf's named-to-other ratio is at least M4's. Reported too: WSo, and each rule's rate on wind-slab days.
- **If it fails:** no full round; report and the user decides.

**Small-run result (2026-12-31, 01:05-02:40; [scorer](../trial/eu_drift_score.py), `runs/eu/drift-small.md`):**
- **Runner: fails.** 21 of 24 runs complete the season (88 %, needs ≥ 95 %). The 3 failures are all ICON-EU in Spain, silent SNOWPACK crashes (ES-CT-RF 2,000 m on 24 Dec and 2,300 m on 5 Jan; ES-CT-PA 2,300 m on 30 Mar). Every ECMWF run completes. Days without drift: 15 of 5,064 (0.3 %, passes).
- **Drift helps: yes**, on 572 region-days (a failed run counts up to the day it broke):

| Rule (plain meaning) | Wind-slab days | Other snow days | Ratio | Named vs other aspects | Aspect ratio |
|---|---|---|---|---|---|
| WSf: ≥ 10 cm more snow ≤ 3 days old than without drift | 19.5 % | 6.7 % | 2.93 | 5.4 vs 1.3 % | 4.04 |
| WSo: ≥ 20 cm more snow ≤ 14 days old | 15.8 % | 0.0 % | — | 4.5 vs 1.3 % | 3.35 |
| M4 (free air): snow, then ≥ 3 h of wind ≥ 7.7 m/s, lee slopes | 53.3 % | 50.0 % | 1.07 | 23.7 vs 8.5 % | 2.80 |

- **Read with care:** only 30 other snow days, so the day ratio is uncertain; WSf separates better but fires on only a fifth of wind-slab days, so it would add to M4 rather than replace it.
- **The crashes repeat exactly** ([script](../trial/eu_drift_repeat.py), user, 2026-12-31): each failed run was run twice more, unchanged; all 6 crashed on the same day as before (24 Dec, 5 Jan, 30 Mar). So they come from the input or the snow state on those days, not from the machine, and a plain restart won't get past them.
- **The crash days are mostly quiet** ([script](../trial/eu_drift_crashdays.py), `runs/eu/drift-crashdays.md`): 24 Dec and 5 Jan are cold, calm days with little snow (≤ 1.2 mm) and no hour that can drift snow (free-air wind ≥ 7.7 m/s below +1.2 °C). Only 30 Mar is a storm: the season's top drift day (24 drift hours, free-air wind 18 m/s, 8-15 mm snow the day before). So the crash day isn't chosen by storms; the bias comes from what is lost after it (the rest of the season on those slopes, storms included).
- **Crash-fix test: fails** (user's go, 2026-12-31; GitHub Actions run 52949571900, `RUCKSACK_DRIFT_WIDEN=1,3`). The runner's 4th recovery step goes back 1, then 3 days before the crash day and turns drift off from there through the crash day. All 3 ICON-EU runs still failed on the same days (24 Dec, 5 Jan, 30 Mar; access violation, exit 3221225477); the other 13 runs came out as before. In each of the 3, a SNOWPACK restart from the saved state stalled at start (no processor time, nothing logged after "Run on meteo station"). That is the same stall seen on this PC at 08:27, and it hung the first cloud try (run 52923572387) for 3 hours before it was stopped. **Stall guard** added to the runner (`STALL_S`): a SNOWPACK try that uses no processor time for 10 minutes is stopped as a failed try. A running SNOWPACK always uses processor time, so no result changes; a stuck try costs 10 minutes instead of 2 hours. So these crashes can't be worked around by restarting, and the 4th step stays off.
- **Decision for the user:** the go rule needs both parts; the runner part failed, and the crash fix didn't help. Options: a full round on ECMWF only (all ECMWF runs completed), or keep both setups and accept the ICON-EU crashes (each counts up to its break).
- **Decided (user, 2026-12-31): the drift full round runs on ECMWF only** (the iswr setup, as in the small run). Why: every ECMWF run finished its season, so drift is compared with no drift on the same setup and slopes; an ICON-EU run that crashes loses the rest of its season, and the 30 Mar crash falls on the season's top drift day, which would understate drift on the days that matter. ICON-EU stays in every comparison without drift. The re-score compares each set with drift against the same ECMWF setup without drift, and shows the earlier rows (all setups, no drift) beside it. The round still waits on the model choice after the AVAPRO test (the user's order of work).

**After the full round: every variation re-scored (user, 2026-12-31, fixed before the round runs).** Not only AVAPRO: every set scored so far is scored again with drift, against the same set without drift.
- **Sets:** 1-10 and the hybrids 9a-9e (set 10 is gr-v1's weak-layer rule, PWL-lite in 9a-9e), AVAPRO's four flags, and the literature signals (P77, LWCi). All are scored by the same final rule: level 3+ ≥ 90 %, level 4+ ≥ 98 %, level 1 ≤ ⅔ of level 3+.
- **Fair pairs:** drift runs only the ECMWF and ICON-EU setups, so each "without drift" row uses the same two setups from the stored runs. The usual three-setup row is shown beside it for reference.
- **Wind rules** (M4, E3, and the wind load in PWL and PWL-lite) are scored twice, on the 10 m wind and on the free-air wind, so the drift effect and the wind effect can be told apart.
- **Data:** 2024-25 (a tuning season), 2025-26 (seen, slope by slope) and the 11 unseen regions in 2025-26. Each is reported separately; 2021-24 has no free-air wind.
- **Needed first:** AVAPRO on the drift runs (it needs a per-slope time series), fixed and checked on the small run's output before the full round.
- **Decided (user, 2027-01-01): "keep ours and start drift run".** Set 1 stays the model after the AVAPRO test. AVAPRO's per-slope series is not added to the drift runs, so AVAPRO's four flags are left out of the drift re-score (n/a there); every other set is re-scored as fixed above.

**The full round as run (fixed 2027-01-01, before it starts).** GitHub Actions ([workflow](../.github/workflows/eu-drift.yml)), the ECMWF setup only (`RUCKSACK_DRIFT_SETUPS=ecmwf_ifs_iswr_p1.2`), the v5 runner with the stall guard, the 4th recovery step off.
- **Regions:** every region of `points-2024.json` (47, Apennines included) and `points-2025.json` (44; the four regions of the small run are finished here), and the 11 unseen regions (`points-2025-holdout.json`), whose run without drift is `runs/eu/model-holdout`. 98 region-seasons in 7 jobs, at most 15 of GitHub's 20 slots (8 here).
- **Control:** SI-3 2025-26, finished on this PC in the small run, reruns in the same batch. The batch is used only if its signals come out identical to this PC's (profiles identical, or, if they differ in the last digit, the signals computed from them identical).
- **On this PC after the merge:** `eu_drift.py --finish-only` writes the signals and the drift surplus (WSf, WSo) for each region-setup; then the re-score.
- **Inputs:** the free-air wind for ES-PE, ES-CL, ES-GU and IT-MeteoMont-14-1 (2024-26) was fetched here first and added to the `eu-data` branch, so the cloud and this PC read the same weather.

**The runs (2027-01-01, GitHub Actions run 53052781522, 01:05-02:09; signals here 02:18-03:08, `runs/eu/drift-finish.log`).** All 8 jobs succeeded (27-62 min each). Control passed: all 8 SI-3 profiles identical to this PC's. All 98 region-seasons merged; the planner finds nothing left.

| Data | Runs that finish the season | Days without drift |
|---|---|---|
| 2024-25 | 137 of 152 (90 %, below the small run's 95 % bar) | 26 of 32,072 (0.08 %) |
| 2025-26 | 133 of 136 (98 %) | 31 of 28,696 (0.11 %) |
| 11 unseen regions, 2025-26 | 21 of 22 (95 %) | 2 of 4,642 (0.04 %) |

- **Failed runs (19):** 2024-25: FR-72, FR-66, ES-GA, ES-CL, ES-CT-PA, ES-CT-PP, ES-CT-TF, ES-CT-L-04, ES-CT-L-03 and IT-MeteoMont-13-3 (silent crashes, access violation, 18 Jan to 20 Apr, most in late March-April); FR-65 and SI2 (`Sum theta > 1`), RO-4 (temperature out of bound), AD-01's two runs (vapour transport error; temperature out of bound), all 23 Feb or later except FR-65 (17 Jan). 2025-26: SI-7, RO-4, ES-CT-PR (silent crashes, 19 Mar to 12 Apr). Unseen: RO-2 (temperature out of bound, 27 Feb). These crashes repeat exactly (small run), so they aren't rerun.
- **Decided (user, 2027-01-01, "Go a"): score all three as they are.** A failed run counts up to the day it broke, as in the small run. Its slopes then have no drift signal while the run without drift still has one, so the crashes can only hide a drift gain, never make one; 2024-25 is marked "90 % finished, drift gain likely understated", with the slope-days lost listed.

**How the re-score is done (fixed 2027-01-01, before scoring; [scorer](../trial/eu_drift_rescore.py), `runs/eu/drift-rescore.md`).**
- **Columns per set:** (1) the usual three setups without drift, 10 m wind (reference); (2) ECMWF without drift, 10 m wind; (3) ECMWF with drift, 10 m wind; (4) ECMWF without drift, free-air wind; (5) ECMWF with drift, free-air wind. The drift effect is (3) against (2) and (5) against (4); the wind effect is (4) against (2).
- **Same region-days in every column:** the region-days the drift run covers (Dec-Apr, bulletin present, as in every score).
- **Free-air wind** (ECMWF IFS 850-700 hPa at the band's height, as in the wind checks), in place of the 10 m wind in: M4 (the small run's free-air M4: ≥ 5 mm snow in the 72 h, then ≥ 3 h ≥ 7.7 m/s after the first snow hour, slopes within 67.5° of downwind); E3 (≥ 3 h ≥ 7.7 m/s in the 72 h); PWL-lite (through M4); gr-v1's PWL (its "loaded by wind" test run on the free-air wind; a slope's profile is read again only on days where that test changes).
- **Parts:** 2024-25 and 2025-26 without the Apennines, the 11 unseen regions, and the Apennines 2024-26 alone (holdout A, as in the AVAPRO test).
- **Left out:** AVAPRO's set (n/a, above); every other set 1-10, 9a-9e and the literature set.

**Re-score result (2027-01-01; full tables in `runs/eu/drift-rescore.md`).** Level 3+ / level 4+ / level 1 region-days flagged (%), ECMWF only, on the region-days the drift run covers (2024-25: 5,108; 2025-26: 4,743; unseen: 1,641). 2024-25 is 90 % finished, so its drift gain is likely understated (3.1 % of its slope-days have no drift value; 2025-26 0.6 %, unseen 1.9 %).

| Set (plain meaning) | Data | No drift | With drift |
|---|---|---|---|
| 1. Ours, frozen (10 m wind; it has no wind rule) | 2024-25 | 80.1 / 94.3 / 37.9 | 79.5 / 92.5 / 31.9 |
| | 2025-26 | 80.6 / 96.0 / 41.5 | 82.4 / 96.3 / 44.7 |
| | unseen | 72.8 / 95.0 / 46.1 | 78.1 / 95.0 / 53.5 |
| 9c. Ours plus wind with snow and warming (free-air wind) | 2024-25 | 87.5 / 96.2 / 41.3 | 88.2 / 96.2 / 37.9 |
| | 2025-26 | 86.5 / 96.6 / 44.3 | 86.3 / 96.3 / 47.1 |
| | unseen | 84.9 / 100 / 48.2 | 85.3 / 100 / 55.1 |
| 9d. gr-v1-lite plus wind and warming (free-air wind) | 2024-25 | 87.2 / 96.2 / 28.0 | 88.0 / 96.2 / 34.1 |
| | 2025-26 | 83.6 / 96.6 / 29.1 | 85.0 / 96.3 / 34.1 |
| | unseen | 81.0 / 100 / 37.3 | 83.5 / 100 / 43.1 |
| 10. gr-v1 headline (free-air wind) | 2024-25 | 77.2 / 94.3 / 20.2 | 77.5 / 92.5 / 26.4 |
| | 2025-26 | 75.0 / 94.5 / 23.4 | 78.3 / 96.3 / 24.6 |
| | unseen | 66.7 / 95.0 / 31.8 | 72.0 / 95.0 / 36.9 |

- **Drift adds little, and costs about as much on level 1.** On the headline sets it moves level 3+ by −0.6 to +5.3 points and level 1 by −6 to +7.4; level 4+ stays within 2 points (the 2024-25 drops are 2 of 106 days, on slopes whose runs broke). It raises the profile-based snow rules on every slope (M5, new snow: +9 to +14 points level 3+, with level 1 up too), so in SNOWPACK drift acts as "more snow on the slope", not as a wind-slab separator. Sets with more profile rules gain most and pay most: set 2 (all our signals) 2025-26 87.6 → 93.7 level 3+, but level 1 48.7 → 63.7; literature set 84.7 → 95.1, level 1 53.9 → 79.2.
- **The free-air wind matters more than drift.** Without drift, the free-air wind in place of the 10 m wind raises set 9c's level 3+ by about 4-6 points (2024-25 81.7 → 87.5, 2025-26 82.9 → 86.5, unseen 78.9 → 84.9) for about 2-3 points of level 1 (38.5 → 41.3, 41.7 → 44.3, 46.3 → 48.2). Set 9d gains more on level 3+ (+5 to +7.5) and pays more on level 1 (+7 to +9).
- **No ECMWF-only column passes the final rule**, with or without drift (a single setup never did; the region-day rule counts on three setups). In the reference column (three setups, 10 m, no drift) only 9c on the unseen regions passes (90.7 / 100 / 56.7).
- **Not decided here:** whether drift or the free-air wind goes into the model is the user's call. Either change would be a new rule version, tuned on 2021-24 only (the tuning plan), and 2021-24 has no free-air wind.

### GitHub Actions proof (method fixed 2026-12-31, user, before the first cloud run)

**Why:** the drift full round needs far more processor time than this PC has free; the repository is public, so GitHub's 4-core Windows runners are free, up to 20 at once ([workflow](../.github/workflows/eu-drift.yml), [helper](../trial/eu_ci.py)). Cloud and PC results may be mixed only if they are identical: earlier, 0.1-1 cm differences flipped signals.
- **Runner:** Windows, SLF's SNOWPACK 3.7.0 installer, Python 3.12.10, the PC's exact package versions (`ci/requirements-lock.txt`), the AWSOME tools at the same commits with the same patch, and the PC's own weather caches (`ci/eu-input/`). It runs SNOWPACK only (`eu_drift.py --no-finish`); signals, drift surplus and scores are computed on the PC.
- **Proof:** the drift small run's SI-3 (all 4 runs finished here) and ES-CT-RF (2 of its ICON-EU runs crashed here), 2025-26, both setups.
- **Passes if** every profile's data section (everything after `[DATA]`; the header can name the machine) is identical to this PC's. Then cloud runs replace PC runs freely. **If not:** the cloud only takes whole rounds, with their "without drift" baselines run there too, and the user decides.

**Result (2026-12-31, run 52920890708): passes.** All 48 profiles (2 regions × 2 setups × 2 bands or rotations × 4 slopes, where present) are identical to this PC's, data line for data line. The runner logs match too: the same breaks, resets and removed snow, and ES-CT-RF's two ICON-EU runs crash on the same days (24 Dec, 5 Jan). Speed: the whole job took 15 minutes (SNOWPACK installed in 12 s, packages in 80 s, the 12 runs in 4 minutes on 4 cores). So cloud and PC runs can be mixed freely.

**The AVAPRO rerun on GitHub Actions (user, 2026-12-31; fixed before its proof run).** The rest of the 2021-24 rerun moves to the cloud ([workflow](../.github/workflows/eu-perslope.yml)): each job runs `eu_round.py --per-slope --archive-profiles` for its regions, so SNOWPACK, the signals with AVAPRO's flags and the archived profiles are all made on the runner; the weather caches come from the `eu-data` branch. Regions finished here are kept and never overwritten (`eu_ci.py merge`).
- **Mini-proof first:** RO-1 2021-22 (finished here after the 00:33 restart, both setups). **Passes if** every profile and AVAPRO time series is identical to this PC's, and both signals files are equal. If not: the rerun stays on this PC and the user decides.

**Mini-proof result (2026-12-31, runs 52924883267 and 52926848300): not identical, so it fails as written; the user decides.**
- **The signals are identical:** both setups' signals files, every rule on every slope and day, AVAPRO's four flags included.
- **The profiles differ only in the last printed digit of tiny numbers:** 64 to 565 of about 190,000 data lines per profile, all in four output columns (codes 0901-0904) holding rates around a millionth or smaller (for example 3.165463e-05 against 3.165462e-05). Snow depth, layers, temperatures, densities and grain types match. AVAPRO's time series differ only where a zero is printed as -0.000.
- **Why:** floating-point rounding in the last digit, which depends on the processor model. GitHub's runners don't all have the same processor: the first try's ECMWF setup was identical, the second try's wasn't. So even all-cloud runs aren't guaranteed bit-identical with each other.
- **Decision (user, 2026-12-31): "signals identical" is the test,** for the AVAPRO rerun and the drift full round. Every cloud batch also reruns one region finished on this PC (the control: RO-1 2021-22); the batch is used only if the control's signals files are identical to this PC's. The paused local rerun was stopped (its finished regions kept, its scheduled task deleted) and 2021-24's remaining regions go to GitHub Actions.

### Holdout C: fresh test data (proposed 2026-12-31; approved by the user the same day; nothing in it has been read)

**Why:** both holdouts are spent, and every season 2021-26 of the Greece-like regions has been seen. Data is fresh only if no decision has looked at it; a new folder doesn't make seen data fresh.

**What the archive holds** ([script](../trial/eu_inventory.py), `runs/eu/holdout-c/inventory.md`). One day per season was read for its region ids only, with no danger level, problem or text kept:
- **No season before 2021-22:** the EAWS archive starts there. Older seasons can't be used.
- **The Greece-like pool is used up.** The Greece-like regions we haven't scored (Marche and Umbria in IT-57, some MeteoMont, SI and RO ids) were left out by the 2,000 m rule, or are renamed ids of regions already used.
- **Never scored:** the Carpathians (Slovakia 5-8 regions, Poland 1-3, Czechia 2), the Alps (Austria, Switzerland, Bavaria, the Italian and French Alps, the Alpine MeteoMont regions), Norway, Sweden, Finland, Iceland and Scotland.

**Proposal:**
- **Holdout C = the Carpathians,** 2022-23 to 2025-26. The nearest climate to Greece among the fresh regions: inland, around 49° N, with tops at 2,000-2,650 m in the Tatras. Regions pass by the same 2,000 m rule (eu_regions.py), which likely leaves the Tatras regions of Slovakia and Poland and drops Czechia's Krkonoše (1,603 m). Free-air wind and drift only for 2024-26.
- **Opened once,** after the drift round's choice, on the shortlisted models fixed in the docs before opening. Scored by the final rule; no change after.
- **The Alpine comparison stays as fixed** (after the freeze; a different snow climate, reported apart, never used to change a rule). The Nordic regions and Scotland are left out: maritime or arctic, mostly below 2,000 m.
- **Forward test:** the 2026-27 season, frozen models scored at fixed dates.
- **Sealed now:** `eu_bulletins.py` refuses to download the Carpathian and Alpine providers unless they're named in `RUCKSACK_UNSEAL`.

### French wind-slab labels (method fixed 2026-12-31, user, before any label is read into a score)

**Why:** Météo-France's bulletins in the EAWS archive carry danger levels but no structured problems; wind slab appears only in the French text. Reading it adds a third country with aspects to the wind-slab checks, which now rest on Spain and Slovenia ([script](../trial/eu_fr_windslab.py), output `runs/eu/bulletins/labels-fr-ws-<season>.json`; the scored labels files are not changed).
- **Bulletin day:** as the other labels (the bulletin in force at 09:00 UTC, latest publication).
- **Wind slab named** if the bulletin's `avalancheActivity.comment` (case and accents ignored) contains any of: "plaque(s) à vent", "neige(s) ventée(s)", "sous le vent", "à l'abri du vent", "accumulation(s)", "congère(s)", "transport", "soufflée". A bare "plaque" doesn't count: French bulletins use it for any slab.
- **Aspects:** `customData.MeteoFrance.avalancheProneLocation.aspects`. These are the bulletin's prone slopes for all problems, not only wind slab, so the named-vs-other check is coarser for France than for Spain and Slovenia. **Band:** the whole region (no elevation on the text).
- **Hand check before use:** 30 region-days with a match and 30 without, drawn at random (fixed seed) from 2024-25 and 2025-26, read by me against the full comment. Used only if at least 25 of 30 in each group are read the same way; the count is reported.

**v1 result (2026-12-31, seed 1; `runs/eu/fr-windslab-sample.md`): fails, not used.** Wind slab on 64-66 % of French region-days.
- **With a match, 25 of 30 agree.** The 5 that don't: "accumulation" in spring gliding or wet-snow text (3), and storm-snow slabs with no wind (2).
- **Without a match, only 19 of 30 agree.** The 11 misses all describe slabs built by the wind in loose phrases ("plaques… avec le vent fort d'ouest", "neige récente ventée", "là où le vent a déposé"), which the fixed phrases don't catch.

**v2 (fixed 2026-12-31 after v1's result, before its sample is drawn):** a sentence names wind slab if it contains "plaque(s)" and any of: "vent", "venté(e)(s)", "foehn", "souffl…", "transport…", "accumul…", "congère(s)", "chasse-neige". The day is labelled if any sentence of `avalancheActivity.comment` does. v1's phrases are dropped: "plaque" is required in the same sentence, which removes v1's spring false matches. Same aspects, band and hand check, on a fresh sample (seed 2, which excludes the region-days already read in seed 1).

**v2 result (2026-12-31, seed 2; `runs/eu/fr-windslab-sample-v2.md`): misses the bar by one, not used.** Wind slab on 61-62 % of French region-days.
- **With a match, 30 of 30 agree:** every matched day describes slabs built by the wind.
- **Without a match, 24 of 30 agree (needs 25).** The 6 misses name the wind and the slab in different sentences ("rares plaques en neige dure. Formées lors des épisodes de foehn"), or say "accumulations" or "instabilités" for the slab.
- **Reading:** the labels are reliable where they say wind slab, but about one "no wind slab" day in five is really a wind-slab day. Used as labels, that would make wind rules look less selective in France than they are. Whether to accept v2 as it is, with that caveat, is the user's call. A third word list would be tuning to two samples already read.
- **Decision (user, 2026-12-31): France is dropped.** The French labels are not used in any wind check; the wind checks stay on Spain and Slovenia (and Italy where usable).

### Rule sets to compare (fixed 2026-12-30, user: "find the best rule set", before any of the new sets is scored)

Every set is scored the same way: a region-day is flagged when any rule of the set fires on any slope-point in any setup, judged by the final rule (level 3+ ≥ 90 %, level 4+ ≥ 98 %, level 1 ≤ ⅔ of level 3+). The best set is the one that passes; if none passes, the one with the highest level-3+ rate whose level-1 rate is no higher, and the reverse (as the go / no-go). Tuning scores are 2021-24 without the Apennines (holdout A); 2025-26 is reported as a second look, labelled "seen"; holdouts A and B are scored once at the end.

**Field rules (E), from the rules of thumb in the app ([`app/src/lib/fieldRules.js`](../app/src/lib/fieldRules.js), Avalanche Safety in Greece).** Where a rule gives no number, the number below is ours, fixed here:
- **E1 new snow:** about 30 cm → M5 (≥ 30 cm in 72 h). **E2 rate:** over 50 cm in 12 h → M5r.
- **E3 wind with snow:** wind during the snowfall or 1-3 days after, "even 10 cm": ≥ 10 cm new snow in 72 h and 10 m wind ≥ 7.7 m/s (`LI-1997`) for ≥ 3 h on that day or in the 72 h before (new snow, wind slab).
- **E4 warming or rain after snowfall:** ≥ 10 cm new snow (younger than 3 days) at the day's or the previous day's 09:00 UTC reading, and on the day (UTC) either ≥ 3 rain hours (air above the setup's rain line, ≥ 0.5 mm/h) or a highest air temperature at slope height above 0 °C and ≥ 5 °C above the day before (wet snow, gliding snow; new snow).
- **E5 snow on an ice crust** → M1d. **E6 weak layers, north and thin snow:** A-22 on N, NE or NW slopes with snow depth ≤ 100 cm (persistent weak layers).
- **PWL-lite (`PWLl`, added 2026-12-30 with the hybrids):** gr-v1's PWL without the profiles, for the seasons whose profiles were not kept: A-22 on the slope, and the slope loaded in the 7 days to the reading: daily new snow (`hn24`) summing to ≥ 20 cm over the day and the 6 before, or M4 (wind loading on this slope) on the day or the 4 before, or ≥ 3 rain hours in the 7 days (as gr-v1's `weather_loaded`). It cannot check gr-v1's depth window (top 20-94 cm, 150 cm after 50 cm of new snow), so it fires at least as often as PWL. Whether it stands in for PWL is checked on 2025-26 and holdout B, where both exist.
- **Hypotheses first on a small set (user, 2026-12-30):** a rule that needs a full rerun (about 2 days) is first checked on a small run; the full rerun follows only if the small run supports it. For gr-v1 the small check is PWL-lite against the exact PWL on 2025-26. **Decision rule (fixed 2026-12-30, after 9a was scored on 2021-24 and 2025-26, before set 10 was scored):** the 2021-24 slope-by-slope rerun is worth proposing only if set 10 (exact PWL) on 2025-26, Apennines left out, either passes the final rule, or beats 9a (PWL-lite) on the same run by at least 2 points on level 3+ without a level-1 rate more than 2 points higher, or by at least 5 points lower on level 1 without a level 3+ more than 1 point lower. Otherwise PWL-lite stands in for PWL on 2021-24 and no rerun is proposed.
- E3, E4 and E6 are computed from the stored signals (new snow, snow depth, A-22) and the cached weather at slope height ([`trial/eu_sets.py`](../trial/eu_sets.py)), so they can be scored on all seasons without SNOWPACK.

| # | Set | What fires | Data it needs |
|---|---|---|---|
| 1 | Ours, frozen (variant I) | M2, M5, M5r, M6, A-22, M3c | all seasons (stored signals) |
| 2 | Ours, all signals (variant H) | 1 + M1d, M7a, M14 | all seasons |
| 3 | AVAPRO as shipped | AVnap, AVpap, AVdap, AVwap | 2025-26 only (profiles) |
| 4 | Literature | P77, LWCi | 2025-26 only (profiles) |
| 5 | Field rules | E1-E6 | all seasons |
| 5b | Field rules without our numbers (user, 2026-12-30) | E1, E2, E5: E3, E4 and E6 left out, since their numbers are ours, not the source's | all seasons |
| 6 | Field rules, weather only | E1-E4 | all seasons |
| 6b | Field rules, weather only, without our numbers | E1, E2 (M5, M5r) | all seasons |
| 7 | Baseline: new snow only | M5 | all seasons |
| 8 | Baseline: always on | every day | for reference: shows what rule 3 rules out |
| 9 | Hybrids | built from the best parts of 1-6 once they are scored, each fixed here before it is scored (9a-9d below) | as its parts |
| 9a | Hybrid: ours with gr-v1-lite (fixed 2026-12-30, after sets 1-8 were scored on 2021-24, before any hybrid) | M2, M5, M5r, PWLl, M3c: set 10 with PWL-lite in place of PWL | all seasons |
| 9b | Hybrid: ours with north thin weak layers | M2, M5, M5r, E6, M3c: A-22 and M6 replaced by E6 | all seasons |
| 9c | Hybrid: ours plus wind and warming | set 1 + E3, E4 | all seasons |
| 9d | Hybrid: gr-v1-lite plus wind and warming | 9a + E3, E4 | all seasons |
| 9e | Hybrid: 9d plus a weak layer at the base at any time (fixed 2026-12-30, after 9a-9d were scored, before 9e) | 9d + M6, loaded or not: a basal weak layer (depth hoar on the ground) counts even without fresh load, one higher up only when loaded. (A loaded M6 would add nothing: M6 fires only with A-22, so it is inside PWL-lite.) | all seasons |
| 10 | gr-v1 headline (added 2026-12-30, user, before anything was scored) | M2, M5, M5r, PWL, M3c: the Greek forecast's rules gr-v1 (commit dd309d4), where A-22 and M6 are replaced by PWL, a persistent weak layer (persistent grain, punstable ≥ 0.77) with its top 20-94 cm deep (150 cm after 50 cm of new snow) and loaded in the last 7 days (20 cm of new snow, wind loading on the slope or rain). Used as written in `gr_forecast.py`; the runner refuses a later rules version. gr-v1's two-setup agreement applies to its problems, not its headline, so it is not part of this set | 2025-26 slope by slope (PWL added from the archived profiles, `eu_round.py --add-pwl`) and holdout B; 2021-24 only after a rerun |

### Test 7c method: drift with a warmer switch and stronger wind (fixed 2026-12-03, before the run)

**Why.** The diagnostics above suggest two reasons test 7b's drift fires so little. The user chose both changes (2026-12-03). **This is a post-hoc test on the same 15 bulletins** that motivated it: a pass is provisional and must be confirmed on new labels (comparison regions, D-24, or the 2026-27 season).

**Changes from test 7b, nothing else:**
- **Temperature switch:** drift is off only when the air is at or above the rain line, +1.2 °C (was 0 °C). Anything the model treats as snow can drift.
- **Drift wind, two runs side by side** as a low and high estimate of ridge wind:
  - **7c-W2:** ICON-EU free-air wind at the slope's elevation (as in 7b);
  - **7c-W3:** ICON-EU 700 hPa wind, about 3,000 m.

Same setup, crash retries, broken-run rule, signals (WSf, WSo, WSow, W2 for comparison), scoring and pass criteria as test 7b. Each wind run is judged on its own. If both pass, the lower wind is preferred (fewer assumptions). Outputs: `runs/asg-drift-7c-W2/`, `runs/asg-drift-7c-W3/`.

**Next (each needs its method fixed first):**
- Score W2 as the wind-slab trigger, with the drift signal as confirmation of the aspect, on new labels: the comparison regions (D-24) or the 2026-27 season.
- For live use: handle slopes going bare and building up again (section 7).

### Test 7c in detail (2026-12-04)

Raw output: `runs/asg-drift-7c-W2/report.md`, `runs/asg-drift-7c-W3/report.md`. Old (continuous, v3) runner, so test 8's restart flaw doesn't apply (test 8b). **Post-hoc on the same 15 bulletins as test 7b.**

**Runs kept** (broken-run rule as in 7b). 7c-W2: 118 in full, 17 cut short, 9 dropped (22 failed). 7c-W3: 115 in full, 24 cut short, 5 dropped (27 failed; Parnassos ECMWF has 7 of 12 cut short).

| Signal | 7b (0 °C, W2) | 7c-W2 (+1.2 °C, W2) | 7c-W3 (+1.2 °C, 700 hPa) |
|---|---|---|---|
| WSf: bulletin periods (chance) | 23 % (9 %) | 27 % (11 %) | **42 % (22 %)** |
| WSf: daily fire rate | 1.6 % | 2.0 % | 5.2 % |
| WSf: named vs other | 21 vs 6 % | 24 vs 6 % | 31 vs 12 % |
| WSo: bulletin periods (chance) | 13 % (5 %) | 16 % (6 %) | 34 % (16 %) |
| WSo: daily fire rate | 1.0 % | 1.4 % | 4.3 % |
| WSo: named vs other | 13 vs 2 % | 17 vs 3 % | 33 vs 8 % |
| W2 rule: bulletin periods (chance) | 64 % (34 %) | 62 % (34 %) | 63 % (35 %) |
| **Pass** | none | **none** | **none** |

Every drift signal fails criterion 1 (≥ 50 % and ≥ 2× chance). Criteria 2 and 3 pass throughout.

**Reading.**
- **The warmer switch alone (W2) changes little:** drift hits rise from 23 to 27 %, and chance rises with them.
- **The stronger wind (W3) doubles the drift, but everywhere.** WSf hits rise to 42 %, but the chance rate rises from 11 to 22 % and the fire rate from 2 to 5 %. The signal fires more, not more selectively: about 2× chance in every setup. The aspect contrast gets weaker in ratio (W2: 4×, W3: 2.6×).
- **What W3 gains, by kind of bulletin** ([sources](sources/avalanche-safety-greece.md)):
  - *Storm forecasts:* 29 Nov 2024 (WSf 79 %, chance 32 %), 8 Dec 2024 (79 %, 28 %), 14 Jan 2025 (96 %, 28 %).
  - *Old drifts plus warming,* 13–17 Jan 2026: WSow 67 % (chance 14 %), the clearest match of ASG's reactivation story so far.
  - *Fresh drifts on named aspects:* 4–6 Jan 2026 E, 90 % against 18 % elsewhere.
- **Still missed in every setup:** 15–20 Feb 2024 (N/NE, 44 points, nothing fires, W2 included), 18–20 Mar 2026 (W/SW), 19–22 Mar 2025 and 20–22 Apr 2026.
- **W2, the weather rule, stays the strongest single trigger** (62–64 %), still just under 2× chance.

**What it means.** Stronger drift wind isn't a fix: it trades precision for reach at a constant ratio. Any further change to the switch or the wind would be tuning on the same 15 bulletins. The candidate stays as test 7b left it: **W2 as the trigger, drift (WSo with W3, 33 vs 8 % on aspect) as the aspect check**, to be scored on new labels. Ridge wind remains open until station data (A-27).

**Decision (user, 2026-12-04):** the W2 trigger with drift as the aspect check is scored on the **2026-27 season**, with better data: the NOA station archive once access arrives, and the live runs. Not on the comparison regions first. Its method is fixed before the season's bulletins are looked at.

**2026-27 field labels** are collected in [`trial/labels/greece-2026-27.json`](../trial/labels/greece-2026-27.json) as they appear, before the method is fixed (so the method must not be tuned on them). First entry (added 2026-12-14): a skier-triggered wind slab on 9 Dec 2026 in the Lefka Ori, north side, 1,550 m, E-NE lee of a col, after 3 days of cold snowfall and wind turning N-NE to W-SW (Avalanche Safety in Greece). Scoring it needs a Lefka Ori point below the usual 2,000 m slopes.

## 6. Current settings and thresholds

**Variant shortlist,** after tests 1–5:
1. ECMWF IFS, longwave from shortwave, rain line +1.2 °C (best on Vardousia).
2. ICON-EU, same settings.
3. Tirol.

Kept for the spread but weaker: the ICON-EU variants with −0.5 °C and the cloud-cover variants. Out: ECMWF with −0.5 °C.

**Thresholds in use** (all candidates, none accepted):

| Threshold | Value | Source | Used for |
|---|---|---|---|
| Layer instability | punstable ≥ 0.77 | Mayer et al. 2022 / AWSOME `pwl` (⚠ paper not yet in the bibliography) | A-22, M6 |
| Persistent grains | FC, DH, SH, FCxr | Swiss grain code | A-22, M1, M6, M7 |
| "At the crust" | within 3 cm | fixed for test 5 | M1, M2, M7 |
| New snow on a crust | everything above it ≤ 7 days old | post-hoc, test 5 | M1 |
| Rain/snow line | +1.2 °C | test 1 | all runs |
| Wet snow | mean liquid water in the top 50 cm ≥ 1 % | Mitterer et al. 2016 (LWC index 0.33), cited from memory: ⚠ not yet in the bibliography or checked | M3 |
| Snow transport | ICON-EU free-air wind at slope height ≥ 7.7 m/s for ≥ 3 h, with ≥ 5 mm of snow (was 10 m wind until test 7) | `LI-1997` (A-18), A-27 | M4 |
| New-snow amount | ≥ 30 cm in 72 h | ASG; `SCHWEIZER-2021` | M5 |
| New-snow rate | ≥ 50 cm in 12 h, anywhere in the 72 h before | ASG (field rule of thumb, not in our sources) | M5r |
| Thick crust | ≥ 3 cm | fixed for test 6 | M7 |

## 7. Known weak points

- **Slab density too low** (A-10): the model gives 85–117 kg/m³ for snow the report calls heavy and moist.
- **Wind transport between slopes** (A-11, A-28): stock SNOWPACK 3.7.0 can drift snow from windward to lee virtual slopes (test 7b), but the drifted snow is too light, there's one lee slope per wind direction, and runs break when a slope goes bare. Wind slab is still judged mainly from the weather (W2). Test 7c: a warmer switch and stronger wind make the drift fire more, but not more selectively.
- **Ridge wind** (A-03): 10 m model wind is smoothed. Test 7: it's about a third of the free-air wind on snow days. ICON-EU 850/700 hPa wind is now used (A-27). ECMWF has no upper-air wind in Open-Meteo's archive.
- **AVAPRO's surface-only window** (A-15): it misses buried persistent layers. The whole-profile search (A-22) covers this.
- **SNOWPACK 3.7.0 crash** (access violation) in some ICON −0.5 °C runs. Reported per station.
- **Drift runs break when a slope goes bare** (test 7b, A-28): 31 of 144 failed. **Needed before going live:** the operational run must handle a slope that goes bare and builds up again from later-season snowfall (user, 2026-12-03). Options: clear a slope below about 1 cm to bare ground and restart it from zero, or restart the run from the last good state with that slope reset. **Test 8 (2026-12-04):** 7-day pieces with a 1 cm bare reset finish 139 of 144 runs, but a restart from saved state doesn't reproduce the continuous run (55 % of slope-days within 0.5 cm), so this runner isn't usable yet (A-30). **Test 8c (2026-12-05):** one run per season, restarted only where it breaks, passes: 139 of 144 complete, clean runs match the continuous runner exactly, and restarts touch 14.5 % of slope-days (flagged). This is the live drift runner. Still open: the 5 spring silent crashes in ICON-EU runs.
- **SNOWPACK 3.7.0 can hang after an error** instead of exiting (test 8c). Any runner must watch for `[E]` lines and kill a hung process, and must not count standby time as run time.
- **Benchmarks are thin:** one accident, plus one team's bulletins. Comparison regions (D-24) are the real test.

## 8. Road to the final OK

1. **Test the ASG mechanisms on their bulletin days** (test 6), then the remaining candidates. M8 needs dust data. M9–M13 are terrain and text rules with a literature check only.
2. **Run against the comparison regions** (D-24): hits and false alarms per problem, on every day, not only bulletin days. This is the real quiet-day test.
3. **More Greek cases** (D-27), and station and resort data.
4. **Expert sign-off** (D-39): one list of every candidate rule, each with its assumptions, test results and model signal.
5. **Release gate** (D-38): G1–G7, then a staged opening problem by problem.

*Keep this page current: add a test-log row and update section 6 whenever a test finishes or a setting changes.*
