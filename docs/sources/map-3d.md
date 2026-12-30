# 3D maps: how to give the Rucksack maps 3D terrain

Read 2026-12-30. These notes are for a possible 3D view of the main map, and maybe the report's location picker. Every claim is traced to a source in the list at the end. **Unverified** marks a claim we couldn't check in a primary source. Where we measured something ourselves (tile sizes, what a page loads), we say so. Quotes are kept to one short phrase per source.

**What we read.** The MapLibre GL JS changelog, API docs and 3D terrain example; the MapLibre style spec (terrain, sky, sources, layers); Mapterhorn's data access, FAQ, TileJSON and attribution files; the Copernicus DEM page and the Sentinel data legal notice; the Tilezen/AWS Terrain Tiles docs; EOX cloudless licence page; MapTiler terrain and pricing pages; ArcGIS Location Platform pricing; deck.gl, CesiumJS and three.js repos; GitHub Pages limits; PMTiles CLI docs; swisstopo's slope-class notice. We also opened meteo.gr's mountain forecast app in a browser and looked at what it loads. **Not readable:** Esri's attribution rules page and ArcGIS's tiled elevation docs (empty to our fetcher), the full Mapterhorn coverage page, and the Hellenic Cadastre's DEM licence.

---

## 0. What we have today

- **MapLibre GL JS 6.20.0** (package.json `^6.20.0`, lock file 6.20.0) and **maplibre-contour 0.2.0**.
- **Base style "Relief"** (`app/src/lib/mapbase.js`): OpenFreeMap vector tiles, plus a `hillshade` layer and contours. Both come from one `raster-dem` source, `dem`. It is `encoding: 'terrarium'`, `tileSize: 512`, `maxzoom: 12`. Its tiles come through maplibre-contour's shared, cached protocol (`dem.sharedDemProtocolUrl`), not straight from the network.
- **Elevation tiles**: Mapterhorn, `https://tiles.mapterhorn.com/{z}/{x}/{y}.webp`, `DEM_MAX_Z = 12` (`app/src/lib/overlays.js`).
- **Terrain filter** (`overlays.js`): slope, aspect and elevation are computed in the browser from the same DEM tiles. They are painted as a raster source through the `rk-terrain://` protocol.
- **Rotation and pitch are off on purpose.** `createMap` sets `dragRotate: false, pitchWithRotate: false, maxPitch: 0`, and turns off touch and keyboard rotation.
- **Markers** are HTML `maplibregl.Marker`s (pins, GPS dot). Ranges and blurred areas are GeoJSON fill and line layers.
- **Service worker** (`app/vite.config.js`): Mapterhorn and CyclOSM tiles are kept `CacheFirst` (3000 entries, 30 days). OpenFreeMap tiles are `StaleWhileRevalidate`. Only tiles already viewed are cached; there is no bulk download.
- **Note:** `app/src/lib/terrain.js` does **not** use Mapterhorn. A report's elevation, slope and aspect come from Open-Meteo's elevation API (Copernicus **GLO-90**, 5 points 90 m apart). Only the map overlays use Mapterhorn's GLO-30 tiles.

## 1. The reference: meteo.gr "Πρόγνωση Βουνών"

**Where.** https://www.meteo.gr/mountains/. meteo.gr announced it on 15 Dec 2026 as a forecast for Greek mountains and ski centres "σε πολύ υψηλή ανάλυση" (meteo.gr article 4424). The article doesn't describe the map. Everything below comes from what the page loads (we looked on 2026-12-30). We studied it as a reference only. It is another organisation's site and code.

**Library.**
- **MapLibre GL JS 5.24.0**, self-hosted (`/mountains/vendor/maplibre-gl.js?v=5.24.0`).
- **pmtiles.js 4.5.0**, for its own road and place tiles.
- It is not Cesium, deck.gl, Leaflet or three.js: none of those globals exist, and there is one `maplibregl-canvas`.
- It installs as a PWA: its manifest says `display: standalone`, and it registers a service worker.

**Techniques (seen in its style and its minified code):**
- **2D by default, 3D on a button.** Two buttons, "Επίπεδος χάρτης" and "Τρισδιάστατος χάρτης", switch between `setTerrain(null)` and `setTerrain({source: 'dem', exaggeration})`. Its starting state has `t3d` false.
- **Zoom-dependent exaggeration.** About 1.5 when zoomed out, easing to 1.4 between zoom 11 and 14. The relief is lifted more when you see a whole range than close up.
- **Pitch.** `maxPitch: 72`, and its code lowers the limit towards 60 between zoom 12 and 14.
- **Sky and fog.** `setSky` with a blue sky, a pale horizon and fog colour, and `atmosphere-blend` fading from 1 to 0 between zoom 10 and 12. So the haze shows at regional scale and goes away close up.
- **Hillshade.** `hillshade-method: 'multidirectional'`, with four light directions and altitudes (40/35/35/30°) and four shadow and highlight colours. It also has `color-relief` layers (hypsometric tint) that can be turned on.
- **Several DEM sources, one set of tiles.** `dem` for terrain, `demh` for hillshade and relief, and `demc` (tile size 384) for the zoomed-out view. All use the same Terrarium URL. This matches MapLibre's own advice to keep terrain and hillshade on separate sources (MapLibre 3D terrain example).
- **"Lite" mode for weak phones.** Chosen automatically when the browser says Save-Data is on, or the device has fewer than 4 CPU cores or less than 4 GB memory, and the user can override it. In lite mode:
  - DEM `tileSize` is 512 instead of 256, so fewer, larger tiles.
  - DEM `maxzoom` is 10 instead of 12.
  - `pixelRatio` is 1 instead of up to 2.
- **Dark base, forecast on top.** Its own snow, rain, temperature and wind grids come as gzipped binary files, drawn over the relief. Labels use self-hosted Noto Sans glyphs. Roads and places come from a self-hosted PMTiles file, credited "© OpenMapTiles © OpenStreetMap contributors".

**Data sources (as the page shows them):**
- **Terrain.** Self-hosted Terrarium PNG tiles. Their `dem.json` says: source "Copernicus DEM GLO-30", bounding box 15.6–30.2° E, 32.6–43.4° N, zoom 2–12, 15,441 tiles, 1,695 MB, built 2026-11-16, with the full DLR/Airbus Copernicus notice. On the map it is credited "Relief: Copernicus DEM GLO-30".
- **Weather.** The forecast is from the National Observatory of Athens' numerical model, as its welcome screen says. The model's name and grid are **unverified**: the article doesn't give them.
- **Data cost.** Its first 3D view of Greece (zoom 6, desktop) loaded 14 DEM tiles, about 1 MB, so about 70 KB a tile (our measurement).

**What makes it good, in short:**
1. The relief is the map. It is a dark, calm base with strong multidirectional shading, so mountains read at once.
2. 3D is a choice, not the default.
3. Exaggeration and haze change with zoom, so it is dramatic at range scale and honest up close.
4. It holds back on weak phones and on Save-Data.
5. It uses the same 30 m DEM we already use (GLO-30). The look comes from styling, not from better data.

## 2. 3D terrain in MapLibre GL JS

| Feature | What it does | First GL JS version | Ours (6.20.0)? |
|---|---|---|---|
| `terrain` / `map.setTerrain({source, exaggeration})` | Drapes the map on a mesh from a `raster-dem` source. `exaggeration` default 1, range 0 to ∞ | 2.2.0 | yes |
| `raster-dem` `encoding: 'terrarium' \| 'mapbox'` | Decodes the DEM tiles | 0.43.0 | yes |
| `encoding: 'custom'` (+ red/green/blue factor, base shift) | Any RGB height encoding | 3.4.0 | yes |
| `TerrainControl` | A ready-made terrain on/off button | in the API docs; first version **unverified** | yes (in the 6.x docs) |
| `sky` / `map.setSky` (`sky-color`, `horizon-color`, `fog-color`, `fog-ground-blend`, `horizon-fog-blend`, `sky-horizon-blend`, `atmosphere-blend`) | Sky above the horizon and fog on far terrain. The spec calls it experimental | 4.5.0 (merged with atmosphere in 5.0.0) | yes |
| Fog without terrain | Fog in flat Mercator too | 6.22.0 | **no**, needs an upgrade |
| `hillshade-method` (`standard`, `basic`, `combined`, `igor`, `multidirectional`), arrays for direction, altitude and colours | Better hillshade; several lights in multidirectional | 5.5.0 | yes |
| `color-relief` layer | Colour by elevation (`elevation` expression) | 5.6.0 | yes |
| `maxPitch` | Default 60; up to 180, but above 60 is "experimental" | (long-standing) | yes |
| `touchPitch` | Two-finger drag to tilt. Default true | (long-standing) | yes, but our `maxPitch: 0` blocks it |
| `NavigationControl({visualizePitch: true})` | The compass shows the tilt; tap to reset | (long-standing) | yes |
| Marker `opacityWhenCovered` | A marker behind a hill fades (default 0.2) | (6.x docs) | yes |
| `map.queryTerrainElevation(lngLat)` | Height at a point, times exaggeration; `null` when terrain is off | (6.x docs) | yes |

Sources: style spec (terrain, sky, sources, layers); MapLibre API (Map, MapOptions, TerrainControl, MarkerOptions); changelog.

**Fixes since our version that matter for phones** (changelog):
- **6.21.0:** terrain fog is drawn only once.
- **6.22.0:** terrain tiles need fewer allocations and textures; hillshade uses less GPU memory per tile and has no per-tile DEM texture; fog works without terrain.
- **6.23.0:** fog works on the globe with terrain; the atmosphere no longer washes out light map colours. This matters for our pale "Relief" palette.
- **6.10.0:** fixed hillshade artifacts on mobile GPUs at high zoom.
- Latest release: **6.23.1**.
- 6.0.0 needs **WebGL2** (WebGL1 was dropped). We already run 6.x, so this changes nothing for us.

**Can our Mapterhorn tiles feed 3D terrain? Yes.**
- Mapterhorn's TileJSON says `encoding: "terrarium"`, `tileSize: 512`, with lossless WebP tiles (Mapterhorn data access; TileJSON).
- MapLibre's own 3D terrain example uses Mapterhorn's TileJSON for both terrain and hillshade.
- Two ways to wire it:
  - **(a)** Call `setTerrain({source: 'dem'})` on our existing source.
  - **(b)** Add a second `raster-dem` source, `terrain`, with the same `tiles: [dem.sharedDemProtocolUrl]`. MapLibre's example uses separate sources "to improve render quality", and meteo.gr does the same. Through the shared protocol, (b) costs no extra network: maplibre-contour serves the tiles from its cache.
  - maplibre-contour's README shows the shared URL on a `raster-dem` source, but doesn't mention terrain. Whether it works for terrain is **unverified** until tested. If it fails, point the terrain source straight at the Mapterhorn URL; the service worker still caches it.
- **Zoom limit.** For Greece, Mapterhorn has no tile above z12: we got a 404 at z13 over Olympus. Our `DEM_MAX_Z = 12` is right. MapLibre overzooms the z12 mesh past that.

**Licence and attribution:**
- **Mapterhorn** adds no licence of its own. It picks sources under CC-BY-like terms, so its tiles can be used commercially and non-commercially. Credit to Mapterhorn itself isn't required, but it asks for it (FAQ). Its TileJSON attribution is "© Mapterhorn" with a link.
- **Source for Greece.** Mapterhorn's `attribution.json` lists no Greek national source (no `gr…` entry; Cyprus has 1 m). So for Greece it is **Copernicus GLO-30**, under the "COPERNICUS full, free and open license".
- **Copernicus DEM notice** (Copernicus DEM page): public distribution must carry the DLR/Airbus notice. **Adapted** products must instead say they were "produced using Copernicus WorldDEM-30".
  - Our Credits page carries the DLR/Airbus line.
  - Hillshade, slope colours and contours are arguably adaptations. Adding a "produced using Copernicus WorldDEM-30" line to `Credits.vue` would cover them. That reading of the licence is ours (**unverified** with Copernicus).
- 3D terrain shows the same data, so it adds no new attribution.

## 3. Free or open DEM and imagery sources for a static site

| Source | What | Licence / attribution | Key? | Limits | Greek mountains |
|---|---|---|---|---|---|
| **Mapterhorn terrain** (`tiles.mapterhorn.com`) | Terrarium, lossless WebP, 512 px; also PMTiles downloads | No extra licence; credit asked; plus each source's own notice (Copernicus for Greece) | no | No rate limiting today. For bulk use, it says to download PMTiles extracts | GLO-30 (30 m), up to z12. We measured z10–12 tiles over Olympus at **103–160 KB** (one edge tile 39 KB), z8–9 at 190–215 KB. `Cache-Control: max-age=604800` (7 days) |
| **Mapterhorn imagery** (`tiles.mapterhorn.com/imagery/…`) | True colour, lossy WebP, 512 px | Sources: Copernicus GLO-30, **Copernicus Sentinel-2 (10 m)**, SWISSIMAGE, NASA Blue Marble. Sentinel needs "Copernicus Sentinel data [Year]" ("Contains modified…" if changed) | no | as above | Sentinel-2 at 10 m. Tiles over Olympus exist to **z13** (404 at z14), 54–102 KB each (our measurement). That is a "satellite" view with no key and no quota |
| **AWS Terrain Tiles** (Tilezen/Mapzen, `elevation-tiles-prod`) | Terrarium PNG (also normal maps, GeoTIFF) | Mixed sources, each with its own credit. In Europe that's EU-DEM ("Produced using Copernicus data and information funded by the European Union - EU-DEM layers") plus SRTM, GMTED, ETOPO1 | no | AWS Open Data; no limit stated | Which source wins in Greece is **unverified**. Probably EU-DEM or SRTM (~30 m). Older than GLO-30; no reason to switch |
| **MapTiler terrain** (`terrain-rgb-v2`) | Terrain RGB; 30 m world, 5 m in "selected European countries" | MapTiler logo required on Free | **yes** | Free: 5k map sessions and 100k requests a month, "personal, or non-commercial use"; then the service "will pause until the next month". 3D tilt limited to 65° | 30 m. Whether Greece is one of the 5 m countries is **unverified** (probably not). A key on a public static site is visible to anyone |
| **EOX Sentinel-2 cloudless** | Cloud-free Sentinel-2 mosaic | Non-commercial: CC BY-NC-SA 4.0 with an EOX + Copernicus credit shown on the map. Commercial: a paid EOX licence | not stated | rate limits not stated | 10 m. Mapterhorn's imagery gives the same satellite at 10 m without the NC-SA strings. The licence of each yearly mosaic is **unverified** (the page has one framework only) |
| **Esri World Imagery** (already in the app) | Aerial photos | "Powered by Esri" plus provider credits (the app shows them now). Esri's own attribution rules page didn't load for us (**unverified** here) | **yes** (ArcGIS Location Platform) | Free each month: 2 M basemap tiles and 1,000 basemap sessions; elevation 50,000 points | Sharpest imagery. Esri's elevation tiles are LERC, not Terrarium, so they can't feed `raster-dem` without re-encoding (**unverified**; docs page empty to us) |
| **Copernicus DEM GLO-30 / GLO-90** (raw) | 30 m / 90 m DEM, TanDEM-X 2011–2015 | Free licence; DLR/Airbus notice, or "produced using Copernicus WorldDEM-30" if adapted | no (download) | — | Absolute vertical error < 4 m (90 %); relative < 2 m on slopes up to 20 %, < 4 m above. To serve it ourselves we'd make Terrarium tiles, as meteo.gr did |
| **Hellenic Cadastre 5 m DEM** (Κτηματολόγιο, 2007–2009) | National DEM | A Cadastre slide lists it as open data; a gov.gr page says you apply to the Cadastre for it. **Licence unverified** | — | — | 5 m would be the only real step up from 30 m for Greek slopes. Worth an email before planning on it |

**What this means for us.** Keep Mapterhorn for terrain. It is already wired in, has no key, is the same GLO-30 that meteo.gr serves itself, and MapLibre's own example uses it. Mapterhorn imagery is a key-free satellite option worth a look later. It is not needed for 3D.

## 4. Phone cost and offline use

**What 3D costs (mostly our reasoning; no primary benchmark found, so treat the numbers as **unverified**):**
- **GPU.** Terrain draws every layer into a texture first, then onto a 3D mesh. A pitched view also shows far more of the map, down to the horizon (changelog: render-to-texture, drape textures, tile selection work). Expect steady rendering while panning, more GPU memory, and warm phones on long sessions. MapLibre's maintainers note the map must still redraw whenever the camera moves (issue #96, a general rendering thread, not terrain).
- **Battery.** No primary measurement found (**unverified**). The map only redraws while it moves, so a 3D view that is looked at and then left still costs little. Constant panning in 3D costs most.
- **Data.**
  - In 2D the DEM tiles are already loaded for hillshade and contours, so 3D adds **no new tile type**.
  - What it adds is **more tiles**: a 60–70° pitch shows ground far behind the centre.
  - From our measurements (about 100–160 KB per 512 px Mapterhorn tile in the mountains), a pitched view probably needs 15–30 DEM tiles, so roughly **2–4 MB**, plus the vector and overlay tiles for the same ground. That's an estimate, **unverified**.
  - meteo.gr's first 3D view of all of Greece took about 1 MB of its own tiles.

**Ways to keep it cheap:**
1. **3D on demand only.** 2D stays the default and the choice is remembered. That's meteo.gr's choice, and our map is opened on mobile data.
2. **A lite rule like meteo.gr's.** When `navigator.connection.saveData` is on, or `hardwareConcurrency < 4` or `deviceMemory < 4`, do one of two things: hide the 3D button, or in 3D use `pixelRatio: 1`, a lower terrain `maxzoom` (10–11) and a lower `maxPitch` (about 60). Note `navigator.connection` and `deviceMemory` exist in Chrome on Android but not in Safari (**unverified** here). A missing value should mean "not lite".
3. **Lower DEM zoom for the mesh only.** A separate `terrain` source with `maxzoom: 11` makes a coarser mesh. Hillshade and slopes keep z12. A z12 tile is about 15–20 m a pixel in Greece (`overlays.js`). The mesh doesn't need that to look right, but the slope colours do.
4. **Cap pitch.** Around 60°, the documented "non-experimental" limit (MapLibre `setMaxPitch`). Fewer far tiles load, and labels stay readable.
5. **Offline.**
   - **Today**, viewed Mapterhorn tiles are already cached `CacheFirst` for 30 days. So 3D on ground you have already looked at works offline with no change.
   - **Bulk, done right.** Mapterhorn advises PMTiles extracts for bulk use. Rate limiting is off today, and it doesn't say whether pre-fetching areas through the tile server is welcome. For a "save this area" button, the safer path is a PMTiles extract of the Greek mountains (`pmtiles extract --bbox … --maxzoom 12`), hosted by us.
   - **GitHub Pages limits.** 1 GB per site and 100 GB a month of bandwidth (soft). meteo.gr's whole-Greece pyramid, sea included, is 1.7 GB, so only a mountains-only extract could fit. Whether Pages serves the HTTP range requests PMTiles needs is **unverified**. Test it before planning on it.
   - A per-area download (one range, z9–12) cached in the service worker is the smallest step. It would be a few hundred tiles, tens of MB (estimate, **unverified**).

## 5. UX for this app

- **2D/3D toggle.**
  - One button in the bottom-right control stack ("3D" / "2D"), next to zoom and "my location".
  - Turning 3D on: enable `touchPitch`, raise `maxPitch` to about 60, ease to pitch 45–55, and call `setTerrain`.
  - Turning it off: `setTerrain(null)`, ease to pitch 0 and bearing 0, and set `maxPitch` back to 0. 2D stays exactly as it is now: no accidental tilt.
  - MapLibre's `TerrainControl` does the terrain half, but not the pitch half or our styling. A small custom control, like our locate button, fits better.
- **Gestures in 3D.**
  - Two-finger vertical drag tilts (`touchPitch`, default on).
  - Rotation could stay off even in 3D, so north stays up. Rotating to look up a valley is much of 3D's value, though. Suggest allowing rotation in 3D only, with `NavigationControl({showCompass: true, visualizePitch: true})`. Tapping the compass resets north and tilt.
- **Markers and overlays on the terrain.**
  - HTML markers keep working. Behind a ridge they fade to `opacityWhenCovered` (default 0.2), so a pin hidden by a hill is still hinted at.
  - GeoJSON fills and lines (ranges, blur circles) and raster overlays (the terrain filter) are draped on the surface with the rest of the map. It is all one render-to-texture pass (changelog). We need no code to make them follow the ground.
  - **Exaggeration and placement.** At exaggeration ≠ 1, `queryTerrainElevation` returns metres × exaggeration. Markers stay on the drawn surface, but any height *read* from the map is inflated. Never use it to fill a report's elevation. `terrain.js` stays the source for that.
- **Exaggeration.** meteo.gr uses about 1.5 easing to 1.4. For an avalanche tool, close-up terrain should look as steep as it is. Suggest about 1.4 at range scale (zoom ≤ 10), easing to **1.0 by zoom 13**. That's our recommendation; no source sets it.
- **Sky.** A light `setSky` with `atmosphere-blend` fading out by zoom 12, as meteo.gr does. Wait for MapLibre ≥ 6.23, so the atmosphere doesn't wash out our pale palette (changelog 6.23.0).
- **Slope-angle shading (30–45°).**
  - **Already possible.** The terrain filter paints slopes ≥ a chosen angle by aspect. The location picker shows ≥ 30°.
  - **A classic "slope classes" painter.** Add one next to `filter` in `overlays.js`: 30–35°, 35–40°, 40–45°, > 45° in four colours, as swisstopo does from SLF's advice. swisstopo added a fifth class above 50° in July 2026 (swisstopo notice). The exact class bounds and colours of the swisstopo layer are **unverified**: the legend didn't load for us. 30/35/40/45 is the common CalTopo-style split, also **unverified** here.
  - **Caveat for the "More" text.** A 30 m DEM, smoothed by our `blur(h, size, 1)`, softens short steep pitches. Small couloirs and roll-overs will read flatter than they are. That's our reasoning from the grid size, **unverified** by a study; the Copernicus page gives only the vertical error. Say "slope from a 30 m model; short steep pitches may not show".
  - In 3D, slope colours are draped like any raster, which is where they help most.
- **Main map only, not the location picker.**
  - The picker is small, and its job is a precise tap on the right spot. Tilt makes taps less precise, and a fullscreen-expand already exists.
  - Keep the picker 2D. Maybe offer 3D later in its expanded view only, for checking "is this the right slope?".
  - The main map is where people explore ranges, so 3D belongs there.

## 6. Alternatives, if MapLibre falls short

| Option | Licence | What it gives | Cost for us |
|---|---|---|---|
| **MapLibre GL JS terrain** (what we have) | BSD-3-Clause (our Credits page names MapLibre; licence name **unverified** here) | Terrain, sky, fog, hillshade, colour relief, draped vector, raster and markers | **No new dependency**, no bundle growth. Same style, overlays and protocols |
| **deck.gl `TerrainLayer`** | MIT | Martini mesh from RGB height tiles (`elevationDecoder`; Terrarium factors must be set by hand), optional texture | A second WebGL library on top of MapLibre. Draping our vector style, labels and overlays on its mesh is our own work. How deep its MapLibre integration goes is **unverified** (README only says "integration with major basemap providers"). Bundle size **unverified** (several hundred KB) |
| **CesiumJS** | Apache-2.0 | A full 3D globe; quantized-mesh terrain, 3D Tiles | Its own renderer and data model. Our MapLibre style, contours and protocols would not carry over. Its default terrain and imagery stream from Cesium ion (a separate commercial service; whether a token is needed is **unverified**). Bundle is multi-MB (**unverified**). Highest effort |
| **three.js** | MIT | A general 3D engine; no map tiles or terrain built in (README) | We would build tiling, LOD, labels and picking ourselves. Not sensible for a map |

**Verdict.** MapLibre has everything we need, and meteo.gr shows it is enough for a first-class Greek mountain map. The alternatives only make sense for things MapLibre can't do, such as true 3D models or flying through couloirs at 5 m. We don't have the data for that anyway.

---

## Recommended plan

Smallest useful step first. Each step can ship alone.

| # | Step | Effort | Risk | Files |
|---|---|---|---|---|
| 1 | **Upgrade MapLibre to the latest 6.x (≥ 6.23).** Terrain and hillshade memory fixes, fog without terrain, atmosphere that keeps light colours | XS | Low (same major; check the changelog and run the app) | `app/package.json`, `app/package-lock.json` |
| 2 | **Better 2D relief first.** `hillshade-method: 'multidirectional'` with 3–4 lights, in our own palette. Optionally a faint `color-relief` at low zoom. This is most of meteo.gr's look, at no extra data or GPU cost | S | Low (style only) | `app/src/lib/mapbase.js` |
| 3 | **3D toggle on the main map.** A separate `terrain` `raster-dem` source on the shared DEM URL. A custom 2D/3D control: on = `setTerrain` + `maxPitch` 60 + `touchPitch` + ease to pitch about 50; off = back to today's flat map. Remember the choice. Exaggeration about 1.4 → 1.0 by zoom 13. Test markers, popups and range-label taps in 3D | M | Medium (pitch/rotation settings live in `createMap` and are shared with the picker; markers and popups in 3D need testing) | `app/src/lib/mapbase.js` (`createMap` options, terrain source, toggle helpers), `app/src/views/MainMap.vue` (control, state), `app/src/lib/i18n.js` (labels) |
| 4 | **Lite rule.** Save-Data, < 4 cores or < 4 GB memory: hide 3D or use `pixelRatio: 1`, terrain `maxzoom` 11, pitch ≤ 55. Add a sky with `atmosphere-blend` fading out by zoom 12 | S | Low | `app/src/lib/mapbase.js`, `app/src/views/MainMap.vue` |
| 5 | **Slope-class shading** (30–35 / 35–40 / 40–45 / > 45°) as a new painter and a layer switch, plus the 30 m caveat in its "More" text. Works in 2D and 3D | S–M | Low (same pipeline as `filter`) | `app/src/lib/overlays.js`, `app/src/views/MainMap.vue`, optionally `app/src/components/LocationMap.vue`, `app/src/lib/i18n.js` |
| 6 | **Credits.** Add "produced using Copernicus WorldDEM-30" for the derived layers (hillshade, contours, slopes) | XS | Low | `app/src/views/Credits.vue`, `app/src/lib/overlays.js` (`DEM_ATTRIBUTION`, if changed) |
| 7 | **Offline areas (later).** A "save this area" action that pre-caches z9–12 DEM (and vector) tiles for one range. Or host a mountains-only PMTiles extract ourselves. First, check Mapterhorn's view on pre-fetching, and whether GitHub Pages serves range requests | M–L | Medium (tile policy, storage quota, Pages size limits) | `app/vite.config.js`, a new `app/src/lib/offline.js`, `app/src/views/MainMap.vue` |
| 8 | **Optional: key-free satellite.** Mapterhorn imagery (Sentinel-2, 10 m, to z13) as a background, with the "Copernicus Sentinel data [Year]" credit | S | Low (blurrier than Esri up close) | `app/src/lib/mapbase.js`, `app/src/views/Credits.vue`, `app/vite.config.js` (cache rule) |

The location picker stays 2D in all of this (§5).

---

## Sources

- meteo.gr, 2026. Πρόγνωση καιρού για τα ελληνικά βουνά σε πολύ υψηλή ανάλυση από το meteo.gr (15 Dec 2026). https://www.meteo.gr/article_view.cfm?entryID=4424
- meteo.gr Mountain forecast app (inspected 2026-12-30: loaded scripts, `mtn/terrain/dem.json`, `manifest.json`, style in `assets/js/mountains.min.js`). https://www.meteo.gr/mountains/
- MapLibre GL JS changelog (latest 6.23.1; entries 2.2.0, 3.4.0, 4.5.0, 5.0.0, 5.5.0, 5.6.0, 6.0.0–6.23.0). https://github.com/maplibre/maplibre-gl-js/blob/main/CHANGELOG.md
- MapLibre style spec: terrain https://maplibre.org/maplibre-style-spec/terrain/ ; sky https://maplibre.org/maplibre-style-spec/sky/ ; sources (raster-dem) https://maplibre.org/maplibre-style-spec/sources/ ; layers (hillshade, color-relief) https://maplibre.org/maplibre-style-spec/layers/
- MapLibre GL JS API: Map https://maplibre.org/maplibre-gl-js/docs/API/classes/Map/ ; MapOptions https://maplibre.org/maplibre-gl-js/docs/API/type-aliases/MapOptions/ ; TerrainControl https://maplibre.org/maplibre-gl-js/docs/API/classes/TerrainControl/ ; MarkerOptions https://maplibre.org/maplibre-gl-js/docs/API/type-aliases/MarkerOptions/
- MapLibre GL JS example, 3D Terrain. https://maplibre.org/maplibre-gl-js/docs/examples/3d-terrain/
- MapLibre GL JS issue #96 (rendering performance, battery). https://github.com/maplibre/maplibre-gl-js/issues/96
- maplibre-contour README (shared DEM protocol). https://github.com/onthegomap/maplibre-contour
- Mapterhorn: data access https://mapterhorn.com/data-access ; FAQ https://mapterhorn.com/faq ; attribution https://mapterhorn.com/attribution ; terrain sources https://download.mapterhorn.com/attribution.json ; imagery sources https://download.mapterhorn.com/imagery/attribution.json ; TileJSON https://tiles.mapterhorn.com/tilejson.json and https://tiles.mapterhorn.com/imagery/tilejson.json (tile sizes and the z13/z14 404s measured by us, 2026-12-30)
- Protomaps blog, 2025. Mapterhorn: Terrain (2 Sep 2025). https://protomaps.com/blog/mapterhorn-terrain/
- Copernicus DEM (GLO-30, GLO-90): licence, notice, accuracy. https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM
- European Commission. Legal notice on the use of Copernicus Sentinel Data and Service Information. https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice
- AWS Open Data, Terrain Tiles. https://registry.opendata.aws/terrain-tiles/ ; Tilezen joerd attribution https://github.com/tilezen/joerd/blob/master/docs/attribution.md ; formats https://github.com/tilezen/joerd/blob/master/docs/formats.md
- EOX, EOxCloudless licence summary. https://cloudless.eox.at/documentation/license
- MapTiler terrain https://www.maptiler.com/terrain/ ; MapTiler Cloud pricing https://www.maptiler.com/cloud/pricing/
- ArcGIS Location Platform pricing. https://location.arcgis.com/pricing/
- deck.gl TerrainLayer https://deck.gl/docs/api-reference/geo-layers/terrain-layer ; deck.gl repo https://github.com/visgl/deck.gl
- CesiumJS repo. https://github.com/CesiumGS/cesium
- three.js repo. https://github.com/mrdoob/three.js
- GitHub Pages limits. https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits
- PMTiles CLI. https://docs.protomaps.com/pmtiles/cli
- swisstopo, New slope class (6 Jul 2026). https://www.swisstopo.admin.ch/en/new-slope-class ; dataset "Slope classes over 30 degrees" https://opendata.swiss/en/dataset/hangneigungsklassen-ab-30-grad
- Hellenic Cadastre open data (5 m DEM listed): EuroGeographics slides https://eurogeographics.org/app/uploads/2022/06/5_GR-_Crowdsourced-and-open-data-in-the-Hellenic-cadastre-.pdf ; INSPIRE geoportal access (gov.gr) https://www.gov.gr/en/org/ktimanet/ktematographese/geopule-geokhorikon-dedomenon-inspire-ellenikou-ktematologiou (both seen as search results only; licence not read)
- Not readable (follow-up): Esri attribution rules (https://developers.arcgis.com/documentation/esri-and-data-attribution/), ArcGIS tiled elevation service docs, the Mapterhorn coverage page, the swisstopo slope-class legend, and the Hellenic Cadastre DEM licence.
