# Rucksack — Observations app (first draft)

Status: decisions agreed 2026-11-30 (O-01 to O-18). Part of [product.md](product.md); moves part of version 2 (field reports) forward so Greek observations start this season.

**Why now:** the season is starting, and Greek field observations are what most open assumptions need before they can be accepted ([assumptions.md](assumptions.md), especially A-01, A-04, A-07, A-09, A-10, A-20).

## Decisions

- **O-01 — Scope: observations only.** A focused field-observation tool, not the full app. Observations land in the database the full app will use later.
- **O-02 — Made for snow, storms and gloves.**
  - Very large touch targets, high contrast, few taps, readable in bright snow and in a storm; usable with gloves (big buttons, no small sliders or tiny pickers).
  - **Two ways to report:**
    1. **On site — capture first, describe later.** One tap starts a draft: GPS position and time are taken automatically; the user can just shoot **photos, video or a voice note**, and leave. Back home (or in the hut) they **review, add details and submit**.
    2. **After the fact.** Pick the location on a map, attach photos, video and observations.
  - **As much as possible is filled in automatically** (see O-15 under discussion); the user only adds what a machine can't know.
  - **Two depths:** a quick observation (signs of instability, new snow, surface, photos, notes) as the default, and a full snow pit as an option.
  - **Points and badges** reward contributions, more for the most useful input (scheme: O-11 under discussion).
- **O-03 — Platform:** an installable web app (PWA) in Vue; works offline, saves drafts on the phone and uploads when there's signal; Android and iPhone.
- **O-04 — Data storage:** Supabase (hosted PostgreSQL + PostGIS, login, row-level security, file storage). ⚠ Free-tier limits and terms to verify before building, especially for video.
- **O-05 — Accounts:** quick sign-in with existing accounts (Google and others, see O-14 under discussion) or an emailed link; no passwords stored (P-07). Public nickname, private email. Login needed to submit, not to read.
- **O-06 — Open data:** observations public on a map and downloadable under CC BY 4.0. Exact location public by default; observers can blur it to about 1 km; observers can delete their reports.
  - **No download button in the app (2026-12-01):** it doesn't help mountaineers using the app. The data stay CC BY 4.0; researchers and partners get them on request (later possibly a periodic dataset in the repo).
- **O-07 — Forms follow the standards, but only what people actually record.**
  - In practice Greek mountaineers mostly do **hand hardness** and the **ECT**; few identify grain types.
  - So the pit form centres on layers with **thickness and hand hardness**, simple layer marks anyone recognises (**crust, ice, sugary/facets, wet**), and **stability tests (ECT first, CT optional)** in standard notation, e.g. `ECTP 11 @40cm↓`.
  - Grain type and size are optional, for those who know them (Fierz 2009 classes).
  - **A video with spoken description counts as a full report.** Instead of a complicated form, an observer can film the pit or the slope and talk through it; the author reviews it (and later possibly an automatic transcription, see O-13). Such reports earn extra points.
  - Labels in Greek and English, EAWS terms throughout.
- **O-08 — Quality:** the author reviews each new observer's first reports before they go public; implausible values are flagged; certified people (guides, instructors, rescue teams) can be marked "verified observer"; every observation is labelled "unverified field report".
- **O-09 — Legal minimum before launch:** privacy notice and consent at sign-up, the "not a bulletin" disclaimer, terms making submissions CC BY 4.0; Greek and English.
  - **Built 2026-12-01:** `privacy.html` and `terms.html` (version 2026-12-01); a notice before Google sign-in; after the first sign-in a consent screen with nickname and three separate ticks (privacy and processing; CC BY 4.0 publication with the nickname; not a bulletin, decision is mine); consent recorded with the server's time and the version, and asked again whenever the version changes; the database refuses reports without consent; "Delete account" removes the account and every report. **Still to do before a wider release:** the lawyer check (contacts.md).
- **O-10 — Rollout:** week 1 the author and trusted partners; then clubs, guides, EOOA instructors. GitHub Pages address for now, a proper domain later.
  - **Refined 2026-12-01 (D-38):** the MVP is a development tool for a **small group of well-trained IFMGA guides**. A wider release waits until the system scales, is safe for the public, and passes the D-38 benchmarks again, strictly.

- **O-11 — Points and badges that never reward risk.**
  - Points are awarded **after review**, weighted by usefulness: quick observation < pit with hardness and ECT < narrated video; a bonus for clear, useful reports.
  - **Never** points for steep or dangerous terrain, bad weather or being first after a storm.
  - Badges for steady contribution: first report on a mountain, a whole season of reports, 5 different ranges, pit contributor, verified observer.
  - No public points leaderboard in season one; public profiles show badges only.
  - The pit screen reminds: "Dig pits on safe, representative slopes, never in avalanche terrain to earn points."
- **O-12 — Media.**
  - Compressed on the phone before upload: video 720p at about 1 Mbps (about 8 MB per minute), photos resized to about 2,048 px.
  - Limits: video up to 90 s, voice notes up to 3 min.
  - Media stored on **Cloudflare R2** (10 GB free, no download charges) through one-time upload links granted after login; Supabase holds the database, logins and thumbnails.
  - **Upload over mobile data is the default**; a setting lets the user switch to Wi-Fi only.
  - Drafts stay on the phone until sent (offline storage). ⚠ Test video capture on real iPhones (known bitrate and rotation quirks).
- **O-13 — Transcription: none for now.** The author reviews narrated videos and voice notes directly; few reports are expected in season one. Automatic transcription later (hosted, about $0.003 per minute, or Whisper run locally).
- **O-14 — Sign-in:** Google, plus a login link by email through a free sending service (Resend or Brevo; Supabase's own email only reaches the project team). Facebook later if users ask; Apple only with a store app ($99/year developer account).
  - **Launch with Google only (2026-12-01).** The email link needs our own domain (Brevo rewrites Gmail senders and Gmail files them as spam), and the domain comes later (O-10). Email login is added when the domain exists ([setup/observations-accounts.md](setup/observations-accounts.md), step 4).
- **O-15 — Filled in automatically, always correctable.** From the GPS fix or the point picked on the map: elevation, slope angle and aspect (Copernicus elevation model), mountain and range, time and date, and the weather at that place and time from Open-Meteo (P-01). The main screens stay simple; **every automatic value can be overwritten on a separate "details" screen** (e.g. GPS on the wrong side of a ridge).
- **O-16 — Observations are compared with the model behind the scenes; observers are not shown predictions.** Showing the model's view before or while reporting would bias observers. Each observation is compared with what SNOWPACK simulated for that place and time, for the assumptions register only. An observer may be shown the comparison **after** their report is submitted and reviewed.
  - **Amended 2026-12-01:** experienced observers know the expected danger before they leave home (as observers everywhere read their bulletin), so hiding the model from them buys little. Bias is handled in the form instead: the forms record what was **seen and measured**, not danger or stability judgements; the report screens never display the danger layer; each report records automatically whether the danger layer was visible to the observer that day.
- **O-19 — Who sees the danger layer (agreed 2026-12-01).** Until the rules pass their tests ([conditions.md](conditions.md) D-24–D-28; the exact release gate is being agreed), the danger layer on the main map is shown **only to reviewers and verified observers**, marked "experimental — model under test, not a bulletin". Opening it to everyone is a separate decision taken on the test results, after the disclaimer and the lawyer check (O-09).
- **O-20 — Main screen is the map (agreed 2026-12-01).**
  - Full-screen map. Background **CyclOSM** (attribution "CyclOSM | © OpenStreetMap contributors"; light use under the OSM tile policy, fine for the guide group); layer toggle with **OpenTopoMap** (contours) and **Sentinel-2 cloudless** satellite. Later an optional slope layer (> 30°, T-05).
  - *Updated 2026-12-02:* the map runs on MapLibre with our own "Relief" style as the default: OpenFreeMap data, our relief and contours from GLO-30, toned down. CyclOSM and Sentinel-2 remain as alternatives. **OpenTopoMap was removed**, since CyclOSM covers the same topographic need. The slope layer exists (O-24).
  - *Satellite, 2026-12-02:* Esri World Imagery (well under 1 m in most of Greece, mostly summer photos) is added as a high-resolution background once an ArcGIS key exists. **Sentinel-2 was then removed** (author's decision, same day), so Esri is the only satellite background. Its key is restricted to the live site, so it can't be tested on a local dev server unless localhost is added to the key.
    - The Hellenic Cadastre's orthophotos were the first choice, but were dropped for now. Their open WMS works only in EPSG:4326, sends no CORS headers (so a WebGL map can't load it), and stamps a watermark. Their terms allow reproduction with "Πηγή δεδομένων: Ν.Π.Δ.Δ. ΕΛΛΗΝΙΚΟ ΚΤΗΜΑΤΟΛΟΓΙΟ" but don't mention use in an app.
    - A possible later request to them: enable CORS on `wmsopen`, or give permission for a relay.
  - **Danger layer** painted on the map (shown per O-19); drawing details in the next decision round.
  - **Observation pins**, default last 7 days, chips 7 days / 30 days / season; pin style by report type, red when signs of instability were reported; tap → short summary, "more" → full report.
  - **Menu** top right: drafts (with count), account, review (reviewers), language. No bottom tab bar.
  - Scaling note for the wider release (D-38): own tile hosting or a paid provider, and offline map areas.
- **O-21 — One ➕ button to report (agreed 2026-12-01).**
  - Always takes the GPS position and shows it on a **map preview** at the top of the report; the observer can move it on the map (tap or drag), which also covers reports made after the fact. An **expand** button makes the map full screen for easier handling. Latitude, longitude and elevation are shown under the map.
  - **Conditions / weather** is the default report; **Snow pit & tests** is an option on the same screen.
  - Photo, video and voice in both.
- **O-22 — Quick and detailed forms (agreed 2026-12-01).** Each report opens as a one-screen quick form; a "Detailed" switch keeps what was entered. The detailed pit form (grain type and size, temperatures, density, CT / Rutschblock / PST; CAAML v6) is built together with the quick one, because the first users are IFMGA guides.
- **O-23 — Test instructions later (agreed 2026-12-01).** ⓘ slots next to every test field now; the texts (safe pit site, digging, hand hardness, ECT, CT) are written for the wider release and reviewed by one of the guides.
- **O-24 — Map overlays (agreed 2026-12-01).** Each can be switched on and combined:
  - **slope angle** (< 27°, 27–30° amber per T-05, 30–35, 35–40, 40–45, > 45°), **aspect** (8 colours), **elevation bands**: from the Copernicus 30 m model (A-21 applies). **Built 2026-12-01 differently from planned:** computed in the browser, tile by tile, from Mapterhorn's public Terrarium tiles (Copernicus GLO-30 for Greece; public web-app use and caching allowed, no rate limit "currently"), so nothing is downloaded or hosted. Scale note for the wider release (D-38): self-host the Greek extract (PMTiles) in case Mapterhorn adds limits;
  - **avalanche danger** per range and elevation band (not per slope: EAWS-SCALE), shown per O-19 / D-38;
  - **"where today's problems are"**: slopes over 30° matching the day's problem aspects and elevations, presented as terrain where the problem applies, not as a level per slope;
  - **avalanche terrain** (release areas and runouts; AWSOME `avapra` / `terragrids`, D-37 step 5), after a check against known Greek avalanche paths (an assumption to register).
  - Proposed build order: slope / aspect / elevation → danger (when the first rules exist) → problem terrain → avalanche terrain.
  - *2026-12-02, author's decision:* the separate slope, aspect and "terrain above" layers were removed. The **terrain filter** (slopes of at least X°, chosen aspects, above an optional elevation) does the same job in one layer, and is also the form the "where today's problems are" layer will take.
    - The map settings pane now has three parts: the background as one row of thumbnails (Relief, Topo, Satellite, Google-Maps style); switches for what the map shows; and the filter with an on/off switch.
    - **What the map shows (author's request, 2026-12-02):** switches for range names, range highlight (the tint) and field reports, remembered on the phone. With names and reports both on, names show when zoomed out and reports from map zoom 9; either alone shows at every zoom.
      - Open point: while reports replace the names close in, the range panel can't be opened there (only a name opens it). Options: open it by tapping the range itself only when the names are hidden, or keep names visible alongside the pins.
  - Observations and danger, proposed: (1) recent observations shown in the range panel now; (2) reviewer adjustment with a written reason ("adjusted by observation") with the danger layer; (3) automatic adjustment later, as a rule through D-36 / D-38.
- **O-25 — Range panel (agreed 2026-12-01).** Tapping a range shows, in EAWS information-pyramid order: level per elevation band; avalanche problems with their aspect-elevation rose; stability, frequency and size behind each level; the "why" of every rule that fired (D-21); recent observations in the range; "Experimental — model under test, not a bulletin".
- **O-26 — Time (agreed 2026-12-01).** The map shows **today only**. A separate **forecast screen** shows the results day by day (design to follow).
- **O-27 — Before the model exists (agreed 2026-12-01).** Range outlines are shown with "No rating yet", so the layout is in place from the start.
- **O-28 — Range outlines (agreed 2026-12-01).** Drawn from the elevation model (area above about 1,200 m around each of the 14 ranges, D-09); the author corrects them on the map.
  - **First draft built 2026-12-01** by `tools/ranges/build_ranges.py` → `app/public/ranges.geojson`: Copernicus GLO-30 (Mapterhorn, ~150 m grid), area ≥ 1,200 m connected to each summit, ground shared by neighbouring ranges split by nearest summit, capped at 25 km. Marked `draft: true` until corrected. Correction: edit the file in geojson.io (or describe the change) and the script's output is replaced by the corrected file.
  - **29 more ranges on the map (2026-12-02, at the author's request: the map should be about the mountains):** Orvilos, Kerkini (Belles), Menoikio, Vrontous, Pangaio, Tzena, Varnountas, Vitsi, Askio, Grammos, Pieria, Ossa, Pelion, Mitsikeli, Lakmos, Koziakas, Agrafa, Velouchi, Kaliakouda, Oiti, Elikonas, Dirfys, Panachaiko, Erymanthos, Ziria, Mainalo, Parnonas, Psiloritis, Dikti. 43 in all.
    - The model still covers only the 14 ranges of D-09; the new ones are marked `model: false`. Extending the model to them is an open decision.
    - Each seed is checked against the known summit height. Three outlines are still flagged for correction: Kerkini (its seed finds 1,850 m on the Greek side, against the 2,029 m border summit), Koziakas and Agrafa (no summit coordinates found; seeds approximate). Vermio's seed was moved to its Wikipedia coordinates, which changed its outline.
  - **Look (2026-12-02):**
    - Each range is filled with a warm tint, with no border; a thin white hairline separates neighbouring ranges.
    - The tint is stronger zoomed out and lighter close up, and fades while a terrain overlay is on, so the overlay's colours stay true.
    - Names are map labels in dark pills; overlapping ones are hidden, higher ranges first.
    - Only a tap on a name opens the range, so taps elsewhere still move the map.
- **O-30 — Warn before any free tier runs out (agreed 2026-12-02).** No service may start charging unnoticed.
  - Services that can bill get their own billing alert, set by the author in their dashboard. Today that is only Cloudflare R2, once it is switched on.
  - A weekly GitHub Actions job (`usage-watch`) checks Supabase's database, file storage and monthly users against the free plan. It fails at 70%, which emails the author.
  - Each new service is added to the table in [setup/observations-accounts.md](setup/observations-accounts.md) ("Usage alerts") before it is used, with its limits and its alert.
- **O-29 — Live map and range alerts (note, 2026-12-01; not designed yet).** New observations should update the map live, and could notify users who are in, or follow, the same range (for example "whumpfs and shooting cracks reported on N slopes at 2,100 m, Vardousia, 20 min ago").
  - Technically: live database updates to open apps (Supabase Realtime); Web Push notifications to installed apps (needs permission; on iPhone only for apps added to the home screen).
  - Open questions for the design round:
    - **Unreviewed or reviewed?** Speed matters for alerts, but O-08 publishes only after review. Possibly: alert immediately for verified observers' reports, after review for others, always labelled.
    - **Who gets them:** users who choose ranges to follow (no location tracking) versus users currently near the range (needs their position, a privacy question).
    - **What triggers an alert:** every observation, or only signs of instability and avalanches seen.
    - **Avoiding alarm fatigue and over-reliance:** an alert is a field report, not a bulletin; no alert never means safe.
    - **Link to the danger layer:** live observations feed option (2)/(3) of O-24.
  - Scale note for the wider release (D-38): Realtime connections and push volume limits on the free plan.
- **O-18 — Snow pits are stored as CAAML v6 profiles** (the standard snow-profile format), so they can be exchanged with other services and, through AWSOME's `Caamofile`, start SNOWPACK runs from an observed Greek pit (D-37). The simple form (thickness, hardness, crust/ice/facets/wet marks, ECT) maps onto CAAML v6; quick observations and media are stored alongside.
- **O-17 — Keep the backend live.** Supabase free projects pause after 7 days without activity and do **not** resume on their own (the owner restores them from the dashboard; long-paused projects can't be restored there).
  - **Now:** a scheduled GitHub Actions job makes a small real database request every 2–3 days and checks that the app is up; if not, it emails the author. ⚠ Confirm that such a request counts as activity before relying on it; the alert covers a miss either way.
  - **When it matters:** move to Rucksack's own server (FastAPI + PostgreSQL/PostGIS, P-10), not Supabase Pro. Supabase is plain PostgreSQL, so the data moves with a dump and restore.
