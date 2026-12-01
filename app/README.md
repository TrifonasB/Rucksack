# Rucksack observations app (development MVP)

Field observations of snow and avalanches in the Greek mountains, first used by a small group of IFMGA guides (D-38). Design: [docs/observations.md](../docs/observations.md) (O-01 to O-29). Accounts: [docs/setup/observations-accounts.md](../docs/setup/observations-accounts.md).

Published at https://trifonasb.github.io/Rucksack/ by `.github/workflows/observations-app.yml`.

## What works in this version

- **Main screen is the map (O-20):** full screen. The default background, "Relief", is the OpenStreetMap standard map with its colours muted (forest a pale grey-green), plus our own shaded relief and contours, drawn from the GLO-30 elevation tiles. Both get stronger as you zoom in: the relief stays light when zoomed out, and contours start at zoom 11 (100 m), then 50 m, 20 m and 10 m, with a bold line at every larger step. You can switch to CyclOSM, OpenTopoMap or Sentinel-2 satellite. Viewed tiles are kept for offline use: OSM tiles for a week, refreshed in the background, as its tile policy asks. Published observations as pins for the last 7 days (default), 30 days or the season: circles for conditions, squares for pits, red where signs of instability or avalanches were reported; blurred positions get a ~1 km circle. Tap a pin for a summary, "more" for the full report. Menu: drafts, account, review (reviewers), language. GPS button shows your position.
- **One ➕ to report (O-21):** takes the GPS position at once and shows it on a map preview; tap or drag to move it (the first tap on a zoomed-out map zooms in); expand the map to full screen; latitude, longitude and elevation shown, with "back to GPS". **Conditions / weather** is the default, **Snow pit & tests** the option.
- **Quick and detailed forms (O-22):**
  - Conditions quick: signs of instability, new snow, surface, wind transport. Detailed adds sky, precipitation, wind, air temperature, foot / ski penetration and avalanches seen (count, size, type, trigger, aspect, elevation).
  - Pit quick: total depth; layers from the surface down with thickness, hand hardness and crust / ice / facets / wet marks; ECT. Detailed adds grain type and size, wetness, density, snow temperatures, CT, Rutschblock and PST, fracture character. Results in standard notation (`ECTP 11 @40cm↓`); stored as JSON mirroring CAAML v6 (O-18). ⓘ slots for the test instructions (O-23).
- Photo, video and voice in every report (kept on the phone until upload exists). Everything is saved on the phone as you go and works without signal.
- Elevation, slope and aspect from the Copernicus 90 m model, correctable under "details"; the public position can be rounded to about 1 km.
- Google sign-in; public nickname. Send: the report goes to the database as `submitted` and becomes public after review (O-08).
- **Review screen** (reviewers only): waiting / published / rejected, all details, warning flags for implausible values, publish or reject with a note, back to waiting, mark an observer verified.
- Greek and English.

- **Terrain overlays (O-24)** in the map sheet: slope angle (27–30° amber, then 30–35, 35–40, 40–45, > 45°), aspect (8 colours, flat ground left clear) and terrain above 1,600 / 1,800 / 2,000 / 2,200 m, each switchable and combinable, with a legend. Computed in the browser from Copernicus GLO-30 elevation tiles served by Mapterhorn; slope and aspect from map zoom 10. Known cosmetic issue: faint lines at some tile edges.

- **Range outlines (O-27, O-28):** the 14 ranges as dashed outlines with their names (from zoom 8); a banner says there is no danger rating yet. Tapping a range or its name opens the range panel: approximate summit and area, "No rating yet", and recent observations inside the range for the chosen period (O-24 option 1). Outlines are a draft from `tools/ranges/build_ranges.py`, to be corrected.

- **Terrain filter (O-24):** in the map sheet, slopes of at least 27 / 30 / 35 / 40° facing the aspects chosen on a compass rose, above an optional elevation, painted red; the legend sums it up (e.g. "N NE E · ≥ 30° · > 1800 m"). Set by hand now; later the forecast fills it ("where today's problems are"). The range panel has "Zoom to range".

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

Run each file in `supabase/migrations/` once, in order, in the Supabase SQL Editor (0001 schema, 0002 review, 0003 conditions and pit reports, 0004 consent and account deletion). To make yourself a reviewer:

```sql
insert into public.reviewers (user_id)
select id from auth.users where email = '<your sign-in email>';
```
