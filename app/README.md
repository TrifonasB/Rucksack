# Rucksack observations app (development MVP)

Field observations of snow and avalanches in the Greek mountains, first used by a small group of IFMGA guides (D-38). Design: [docs/observations.md](../docs/observations.md) (O-01 to O-29). Accounts: [docs/setup/observations-accounts.md](../docs/setup/observations-accounts.md).

Published at https://trifonasb.github.io/Rucksack/ by `.github/workflows/observations-app.yml`.

## What works in this version

- **Main screen is the map (O-20):** full screen, drawn with **MapLibre GL**.
  - **Default background, "Relief":** our own toned-down style in `src/lib/mapbase.js`, so every colour can be changed there.
    - Base data from OpenFreeMap vector tiles (OpenStreetMap data; free, no key).
    - Light grey land, pale water, a faint hint of forest, roads in greys, footpaths dashed brown, peaks with their heights, names in Greek or English with the app language.
  - **Relief and contours:** drawn from the Mapterhorn GLO-30 elevation tiles.
    - The shaded relief is light when zoomed out and stronger close up.
    - Contours are generated in the browser (`maplibre-contour`). They start at zoom 10 with 100 m lines, then go to 50, 20 and 10 m, with a stronger line and a height label at each larger step.
  - **Other backgrounds:** CyclOSM (which has its own relief and contours) and satellite. OpenTopoMap and Sentinel-2 were removed on 2026-12-02 (CyclOSM covers the first, Esri's much sharper imagery replaces the second).
  - **Satellite (Esri World Imagery),** only when the build has an ArcGIS key (`VITE_ARCGIS_KEY`, from the GitHub variable `ARCGIS_KEY`; setup: `docs/setup/observations-accounts.md`, step 6). Its style loads only when chosen and is kept a week (each load is a "session", 1,000 free a month). The Hellenic Cadastre's orthophotos were considered first, but their server doesn't allow other sites' apps to load them (no CORS), and the photos carry a watermark.
  - **Offline:** viewed tiles are kept for offline use; OpenFreeMap tiles for a week, refreshed in the background.
  - **No rotation**, to keep the map simple on a phone.
  - **Credits:** short and compact. They are shown in full when the map opens and fold into an ⓘ button at the first pan or zoom, as the OpenStreetMap attribution guidelines allow. The full texts, including the Copernicus GLO-30 acknowledgement, are on the **Credits** page (☰ menu, `#/credits`). "Powered by Esri" stays visible while the satellite background is on. Published observations as pins for the last 7 days (default), 30 days or the season: circles for conditions, squares for pits, red where signs of instability or avalanches were reported; blurred positions get a ~1 km circle. Tap a pin for a summary, "more" for the full report. Menu: drafts, account, review (reviewers), language. GPS button shows your position.
- **One ➕ to report (O-21):** takes the GPS position at once and shows it on a map preview; tap or drag to move it (the first tap on a zoomed-out map zooms in); expand the map to full screen; latitude, longitude and elevation shown, with "back to GPS". **Conditions / weather** is the default, **Snow pit & tests** the option.
- **Quick and detailed forms (O-22):**
  - Conditions quick: signs of instability, new snow, surface, wind transport. Detailed adds sky, precipitation, wind, air temperature, foot / ski penetration and avalanches seen (count, size, type, trigger, aspect, elevation).
  - Pit quick: total depth; layers from the surface down with thickness, hand hardness and crust / ice / facets / wet marks; ECT. Detailed adds grain type and size, wetness, density, snow temperatures, CT, Rutschblock and PST, fracture character for CT. Results in standard notation (`ECTP 11 @40cm↓`); stored as JSON mirroring CAAML v6 (O-18). ⓘ slots for the test instructions (O-23).
- Photo, video and voice in every report (kept on the phone until upload exists). Everything is saved on the phone as you go and works without signal.
- Elevation, slope and aspect from the Copernicus 90 m model, correctable under "details"; the public position can be rounded to about 1 km.
- Google sign-in; public nickname. Send: the report goes to the database as `submitted` and becomes public after review (O-08).
- **Review screen** (reviewers only): waiting / published / rejected, all details, warning flags for implausible values, publish or reject with a note, back to waiting, mark an observer verified.
- Greek and English.

- **Map settings pane:**
  - The background is chosen from one row of thumbnails (Relief, Topo, Satellite), Google-Maps style, all showing the same spot on Olympus.
    - The Topo and Satellite thumbnails are live tiles from their own servers.
    - The Relief thumbnail is drawn in the browser from the cached elevation tile.
  - Switches for what the map shows: range names, range highlight, field reports (remembered on the phone). With names and reports both on, names show when zoomed out and reports from zoom 9.
  - Below it is the terrain filter, with an on/off switch. The separate slope, aspect and "terrain above" layers were removed on 2026-12-02, because the filter does the same job.

- **Ranges (O-27, O-28):** 43 Greek ranges, each filled with a warm tint (lighter close up, faint under a terrain overlay), with their names in pills; names that would overlap are hidden, higher ranges first. A banner says there is no danger rating yet. Tapping a range's name opens the range panel (a tap elsewhere just moves the map): approximate summit and area, "No rating yet", and recent observations inside the range for the chosen period (O-24 option 1). Outlines are a draft from `tools/ranges/build_ranges.py`, to be corrected.

- **Terrain filter (O-24):** in the map sheet, slopes of at least 27 / 30 / 35 / 40° facing the aspects chosen on a compass rose, above an optional elevation, painted red; the legend sums it up (e.g. "N NE E · ≥ 30° · > 1800 m"). Set by hand now; later the forecast fills it ("where today's problems are"). The range panel has "Zoom to range".
  - Computed in the browser from Copernicus GLO-30 elevation tiles served by Mapterhorn, delivered to MapLibre as raster tiles through an `rk-terrain://` protocol (`src/lib/overlays.js`); shares the cached elevation tiles with the relief and contours.
  - Slope and aspect come from lightly smoothed heights, and the tiles are scaled smoothly, so the edges don't break into blocks. It shows from map zoom 9.
  - Known cosmetic issue: faint lines at some tile edges.

- **Consent (O-09):** privacy policy and terms pages; a notice before sign-in; after the first sign-in a consent screen (nickname + three ticks) recorded with version and server time, asked again when the version (`CONSENT_VERSION` in `src/lib/supabase.js`) changes; reports are refused without consent; "Delete account" on the account screen. Needs `supabase/migrations/20261201000004_consent.sql`.

## Not yet

- Danger and avalanche-terrain overlays; the forecast filling the terrain filter (O-24).
- Uploading photos, video and voice (Cloudflare R2, setup step 3).
- Test instruction texts (O-23), points and badges (O-11), the lawyer check of the legal texts (O-09), live updates and alerts (O-29).

## Develop

```
cd app
npm install
npm run dev        # http://localhost:5173/Rucksack/ (pass --port if 5173 is taken)
npm run build
```

`app/.env` holds only public values (Supabase URL and publishable key). Secrets never go in this folder.

## Database

Run each file in `supabase/migrations/` once, in order, in the Supabase SQL Editor (0001 schema, 0002 review, 0003 conditions and pit reports, 0004 consent and account deletion, 0005 usage figures for the weekly free-tier watch, O-30). To make yourself a reviewer:

```sql
insert into public.reviewers (user_id)
select id from auth.users where email = '<your sign-in email>';
```
