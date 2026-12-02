# Rucksack — backlog

Decision IDs refer to [product.md](product.md) (P), [conditions.md](conditions.md) (D), [gear.md](gear.md) (G) and [trips.md](trips.md) (T). Requests to other people are on [contacts.md](contacts.md).

## Next up

1. **Bibliography, built together** (D-19) — [bibliography.md](bibliography.md).
   - Tier 1 (standards and frameworks): accepted 2026-11-28.
   - Tier-1 open items resolved 2026-11-28: matrix and size tables transcribed, EAWS-SCALE read, CAAML v6.0.0 confirmed, key numbers extracted. Still unverified: the rest of the TECHEL-2026 HTML; the sections to cite in STATHAM-2018 and MULLER-2025.
   - Tier 2 (snowpack and weather basics): accepted 2026-11-29, including the follow-up (Greek work, snow and avalanche climate, DOI checks).
   - Papers that couldn't be read online are listed in [papers-to-obtain.md](papers-to-obtain.md); the author gets copies.
   - Tier 4 adds T2-4: classify the Greek snow climate from Rucksack's own output.
   - Next: tier 3, starting with the new-snow mechanism.
2. **SNOWPACK model testing** (D-35, D-37; log in [model-testing.md](model-testing.md)). Done: the Vardousia trial, AVAPRO, `punstable`, the Tirol setup, and the M1 test. Running: the ASG mechanisms on their bulletin days (test 6). Next:
   - slab density and deposition dates for 24 Dec (A-10);
   - the Chelmos 2022 case and the other Greek cases (D-27);
   - bulletin days in the comparison regions (D-24; A-05, A-07–A-09, A-17).
3. **Observations app, first draft** ([observations.md](observations.md), O-01–O-17): PWA in Vue, Supabase (database, login) + Cloudflare R2 (media), Google + email login, keep-alive job. **User:** create the accounts following [setup/observations-accounts.md](setup/observations-accounts.md) (steps 1–2 first; 3 when the build reaches media). Launch with Google sign-in only; email login (step 4) waits for the domain (O-14, O-10).
4. **Assumptions register** ([assumptions.md](assumptions.md), D-36): keep it current; every rule cites the assumptions it depends on.
5. **Avalanche Safety in Greece bulletins** ([sources/avalanche-safety-greece.md](sources/avalanche-safety-greece.md), A-25): mechanisms M1–M14 all stay candidates (D-39) and each becomes an assumption with a test. First test, done 2026-12-01: on the M1 dates SNOWPACK mostly has new snow on a fresh crust without facets, so M1 is not covered by the facet rule (A-22) and is kept as A-26. Also:
   - an **icy-surface / fall warning** in briefings, separate from avalanche problems (falls on ice after small slides, long rescue times);
   - their climate observations feed the Greek snow-climate classification (T2-4).
6. Rule sessions, one avalanche problem at a time (D-19). The rules estimate stability, frequency and size per problem, then apply the EAWS Matrix (bibliography, tier 1 key finding).
7. **Expert sign-off (D-39), after all tests:** one list of every candidate rule (M1–M14, A-22 and the rest), each with its assumptions, test results and model signal, sent to experts for a final OK.

## Release 1

### Slice 1 — Conditions

- Pick coordinates and elevations for 2–3 bands on each of the 14 ranges (D-09, D-10).
- Open-Meteo client and local cache (D-11, D-12, D-14). Check whether ECMWF IFS 0.25° provides freezing level and pressure-level wind on the Historical Forecast API.
- SNOWPACK chain from `trial/` into the pipeline: every range and band, the shortlist of setups, a scheduled run (D-35, D-29). The simple snow model (D-23) has been dropped.
- Rules engine with a thresholds settings file and explanations (D-18 – D-22).
- snowreport.gr reader (D-15); Parnassos ski centre page as backup.
- NOAA IMS and Copernicus snow cover readers (D-16).
- Test harness: EAWS archive reader, analogue-region points, scoring (D-24 – D-26).
- Greek case studies (D-27).
- Overview, briefings, static site, disclaimer (D-03 – D-08).
- GitHub Actions schedule (D-29).

### Slice 2 — Gear closet

- Closet and shared catalog with merging and moderation (G-01, G-02).
- Photo recognition with confirm step (G-03).
- AI-checked manual entry with cited spec card and cache (G-04, G-05).
- Brand seeding from Wikidata; UIAA import once permitted (G-06).
- Notes and reviews from the gear list (G-10).

### Slice 3 — Trip planning

- Trips with place and date, checklist templates, packing from the closet, pack weight (T-01 – T-03).
- Logistics estimates and water/food sources (T-04).
- GPX upload, slope angles, hazard cross-check, online route map (T-05, T-07).
- Notifications before the trip (T-06).
- GPX export with warnings (T-09).

### Slice 4 — On the trip

- Trip plan for safety, safety pings, check-in and overdue alerts (T-08, T-10 – T-12).
- "Add report" button with location capture (T-13).
- SOS screen and curated organisation contacts (T-14 – T-16).

### Slice 5 — After the trip

- Close-out and culprit inference (T-18, G-08, G-09).
- Activities by hand and GPX/FIT import (T-19, T-20).
- Gear usage counters and retiring items (G-11).

### Cross-cutting

- Sign-in with Google, Apple, passkeys; optional profile fields with purposes (P-07).
- Caps on AI use (P-04).
- Add LICENSE files: AGPL-3.0 for code, CC BY 4.0 for docs and rules, ODbL for the catalog (P-11, G-07). Needed before any AWSOME code is copied in.
- Greek and English UI (P-03).
- **Native mobile apps (later):** open the phone's own camera with its gallery button and photo/video switch in one screen (not possible from the web app: Android opens the camera in a locked single-shot mode for web pages). Until then the web app has separate Photo and Video buttons (camera) and a Gallery button: Android 13+ opens its photo picker without a camera option, so one button can't do both (2026-12-02).

## Version 2 — community

- Field reports and ECT tests (model: Avalanche Canada's Mountain Information Network).
- Gear browser: organic reviews, "real weather comfort", community favourites.
- Friends, feed and sharing (respecting T-21).

### SNOWPACK extensions

- SNOWPACK itself moved to release 1 (D-35, trial passed 2026-11-30).
- For version 2:
  - wind drift between slopes (the NVE SNOWPACK branch, A-11);
  - observed pits as SNOWPACK input (CAAML, D-37 step 4).
- The Swiss ML models (D-33) can use the same output.

## Version 3

- Machine learning for conditions: compare our own model with the Swiss models (D-32 – D-34).
- Nearby responders (T-17).
- Partner programme: refuges, clubs, associations, guides (product.md).
- Badges.
- Integrations: Health Connect, Strava, Garmin, Suunto, COROS (T-20, T-21).
- Wearables.
- Offline maps, including 3D.
- Per-route risk score, Skitourenguru-style (T-05).

## Later still

- Ask NOA for data access to the meteo.gr station network (contacts.md).
- Webcam archiving, with permission (contacts.md).
- Route- and couloir-specific points for conditions.
- Affiliate "buy" links as a funding option (G-06).
