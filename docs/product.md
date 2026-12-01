# Rucksack — product overview

Status: agreed design, 2026-11-28. Decisions are numbered P-xx (product), D-xx ([conditions](conditions.md)), G-xx ([gear](gear.md)) and T-xx ([trips](trips.md)).

## Vision

One app for mountaineers, Greece first, built on **three pillars on one map**:

1. **Gear** — your closet, packing lists, and honest reviews from real use, not marketing. → [gear.md](gear.md)
2. **Planning and trips** — place, date, conditions, gear list, logistics, safety on the trip, close-out after. → [trips.md](trips.md)
3. **Conditions** — the snow-safety hazard screen, later community field reports. → [conditions.md](conditions.md)

The idea started from gear reviews: marketing never tells you whether gear works for *your* activity in *your* weather. Planning followed from that, and the deadly avalanches of last winter in Greece and Europe made conditions a pillar of its own.

## Product decisions

- **P-01 — Everything is pinned to a place and time, and gets its weather automatically.** Every trip, activity, gear review and field report records where and when; the app attaches the real weather (temperature, wind, wind chill, precipitation, snow) from the Open-Meteo archive, adjusted for elevation. A jacket review then reads "used on Olympus, 2,600 m, −12 °C, wind 55 km/h, snowing" without the reviewer typing any weather.
- **P-02 — One product, one repository.** The snow-safety screen is the Conditions pillar.
- **P-03 — Audience.** Greek mountaineers first (climbers, ski tourers, winter hikers, clubs), in Greek and English. Other countries only once Greece works.
- **P-04 — Money.** Free at launch, with caps on AI use. Designed so it can move to freemium. Going commercial (freemium, affiliate links) requires Open-Meteo's paid plan.
- **P-05 — Who builds it.** A personal project, built in free time. Hence small, independently useful slices.
- **P-06 — Useful alone first.** Closet, lists, trips, your own reviews and conditions all work without a community. The community is seeded with the author, climbing partners and club before going public. Community views (gear browser, favourites) appear once an item has enough reviews (for example 3+).
- **P-07 — Personal data.**
  - Profile fields are collected only when a feature uses them, marked optional, with the purpose shown: body weight for pack-weight share and calorie estimates; clothes size for gear fit; certificates for guide accounts, badges and responders.
  - No passwords stored: sign in with Google, Apple or passkeys through an established login service.
  - Location is private by default.
- **P-08 — Not built.**
  - Activity tracking (pace, elevation, stats): other apps and watches do it well; we import their results (T-20).
  - Our own offline base maps: navigation apps do it well; we export routes to them (T-09).
- **P-09 — Platforms.** Android and web first from one codebase, iOS later from the same code, wearables last. The phone app is for adding gear, planning and going on trips; the website for desk planning, the conditions overview and public gear pages.
- **P-10 — Tech stack.**
  - Front end: Vue 3 + Capacitor (web, Android, iOS).
  - Back end: Python (FastAPI), the same language as the snow-science side.
  - Database: PostgreSQL + PostGIS.
  - Maps: MapLibre, OpenStreetMap data, Copernicus elevation model.
- **P-11 — Licences.** Code **AGPL-3.0** (changed from MIT on 2026-11-30, so Rucksack can build on the AGPL-3.0 AWSOME tools: see [conditions.md](conditions.md), D-35; anyone who runs a modified version, including as a website or app, must publish its source); rules, reasoning and docs CC BY 4.0; the user-built gear catalog ODbL (G-07). Attribution for Open-Meteo, OpenStreetMap, Copernicus, snowreport.gr and EAWS bulletin providers.
- **P-12 — Later features get their own design session** when we reach them; this document only places them on the roadmap.
- **P-13 — Permissions and requests.** Anything needing someone's permission goes on [contacts.md](contacts.md); the author makes the contact.

## Release plan

### Release 1, shipped in slices

Each slice is useful on its own.

1. **Conditions** — snow-safety screen v1 ([conditions.md](conditions.md)).
2. **Gear closet** — photo recognition, AI-checked manual entry, shared catalog, weights, notes and reviews ([gear.md](gear.md)).
3. **Trip planning** — place and date, checklist templates, gear from the closet, pack weight, logistics, GPX with steep-slope marking, notifications before the trip, GPX export ([trips.md](trips.md)).
4. **On the trip** — safety position pings, check-in and overdue alerts, "Add report", SOS ([trips.md](trips.md)).
5. **After the trip** — close-out, reviews at any depth, culprit inference; activities by hand or GPX/FIT import; gear usage counters ([trips.md](trips.md), [gear.md](gear.md)).

### Version 2 — community

- Field reports and ECT stability tests (model: Avalanche Canada's Mountain Information Network).
- Gear browser with organic reviews, "real weather comfort", community favourites.
- Friends, feed and sharing.
- SNOWPACK with wind drift between slopes, and observed pits as model input (SNOWPACK itself moved to release 1, conditions.md D-35).

### Version 3

- Machine learning for conditions (see conditions.md section 9).
- Nearby responders for SOS (T-17).
- **Partner programme:** refuges, clubs, associations and guides get every feature free, special accounts, priority in posts and promotion (for example of refuges). The long-term aim is to change how rescue works in Greece.
- Badges (Ultralight, Alpinist, …).
- Integrations: Health Connect, Strava, Garmin (when it reopens applications), Suunto, COROS.
- Wearables.
- Offline maps, including 3D.

## Competitive gap

As of 2026-11-28:
- **Gear-list apps** (LighterPack, Packstack, PackWizard): no trips, conditions or reviews against real weather.
- **Map apps** (AllTrails, Komoot, Gaia): thin Greek mountain coverage, no gear, no snow.
- **Hazard tools:** Skitourenguru is Alps only, onX is US only.
- **Greek apps** (Topoguide, Anavasi): maps and routes, sold region by region.

Nobody combines these, nobody rates gear against the weather it was used in, Greece has no avalanche service, and there's no structured Greek network for condition reports.
