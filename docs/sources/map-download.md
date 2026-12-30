# Map download size and GitHub limits (offline areas, step 7 of map-3d.md)

Written 2026-12-30. Numbers marked *estimate* are our arithmetic, not measurements of a real download.

## 1. How much map the mountains need

**Elevation tiles (Mapterhorn, Copernicus GLO-30, 512 px lossless WebP).**
- Our 43 range outlines (`app/public/ranges.geojson`, drafts: ground above 1,200 m around each summit) cover **about 8,730 km²**.
- One tile's side at about 39.5° N: **7.5 km at z12, 15 km at z11, 30 km at z10, 60 km at z9** (Earth's circumference × cos(lat) / 2^z).
- Tiles needed to cover every range, edges included (*estimate*, sum per range of the outline's size plus a ring of edge tiles, less tiles shared by neighbours):

| Zoom | Tiles | Size each (measured over Olympus, map-3d.md §3) | Total |
|---|---|---|---|
| 12 | ~400 | 103–160 KB | ~50 MB |
| 11 | ~150 | 103–160 KB | ~20 MB |
| 10 | ~60 | 103–160 KB | ~8 MB |
| 9 | ~30 | 190–215 KB | ~6 MB |
| **All** | **~640** | | **~85 MB** (likely 65–110 MB) |

- **One range** (*estimate*): Olympus-sized (~400 km²) about 25 tiles, **~3–4 MB**; a small range (~40 km²) about 8 tiles, **~1 MB**.
- For comparison, meteo.gr's whole-Greece pyramid (z2–12, sea included, PNG) is 15,441 tiles and 1,695 MB (its own `dem.json`).
- The outlines are drafts. Wider outlines (lower approaches, valleys) would grow this. Doubling the area roughly doubles the z12 part.

**The rest of an offline map** (*unverified*, not measured):
- OpenFreeMap vector tiles (roads, paths, names) go to z14. One range at z14 is about 150–200 small tiles. At an assumed 20–60 KB each, that is several MB per range, so possibly more than its elevation tiles.
- Contours, hillshade, slopes and 3D are drawn on the phone from the elevation tiles, so they add nothing to download.
- Satellite (Esri) is left out: whether its terms allow storing tiles offline is *unverified*, and its tiles count against the free monthly quota.

**On the phone.** The service worker already keeps viewed Mapterhorn tiles for 30 days (up to 3,000 tiles, shared with CyclOSM). A few saved ranges (~100 tiles each with vector tiles) fit in that. How long phones keep that storage (Safari in particular) is *unverified*.

## 2. GitHub limits that apply

| Limit | Value | Source |
|---|---|---|
| Published Pages site | 1 GB | GitHub Pages limits |
| Pages bandwidth | 100 GB a month, **soft** | same |
| Pages deploy | times out after 10 minutes | same |
| Builds per hour | 10, soft; **not** for custom Actions workflows (ours) | same |
| Rate limiting | possible, HTTP 429, no number given | same |
| Pages artifact (`upload-pages-artifact`) | officially 1 GB; 10 GB "unofficial absolute maximum" | its README |
| A file in the repo | warning over 50 MiB, **blocked over 100 MiB** | About large files on GitHub |
| Repository | ideally < 1 GB, < 5 GB strongly recommended | same |
| Git LFS files on Pages | not stated | — |
| HTTP Range requests on Pages | **not stated** by GitHub or Protomaps. Protomaps lists Pages as a PMTiles host "if your PMTiles file fits" | Protomaps cloud storage docs |

## 3. What fits

- **A mountains-only PMTiles extract (~85 MB) fits** the 1 GB site and stays under the 100 MiB file block.
- **But don't commit it to the repo.** Git keeps every old version, so each refresh adds ~85 MB to the history forever. Better: the deploy workflow fetches the extract (`pmtiles extract` from Mapterhorn's planet file with a bounding box, as Mapterhorn's data-access page suggests; `--dry-run` shows the size first) and adds it to the Pages artifact, cached between deploys so every push doesn't download it again.
- **Bandwidth is the real ceiling.**
  - If phones *save ranges* from our copy (~4 MB each with vector tiles, *estimate*), 100 GB a month allows **~25,000 range downloads a month**.
  - If the *everyday map* streamed elevation from our copy instead of Mapterhorn (~3–5 MB a session, *estimate*), that is **~20,000–30,000 map sessions a month**.
  - For the guide group both are far off. For a public release (D-38) a CDN with no bandwidth cap (for example Cloudflare R2, which Mapterhorn itself uses) is the safer home.
- **Range requests must be tested before relying on Pages for PMTiles.** A small test file on the live site, read with a `Range` header, settles it.

## 4. Recommendation

1. **First step, no hosting:** a "Save this range" button that pre-fetches that range's z9–12 elevation tiles (~25 tiles, ~1–4 MB) and its vector tiles into the existing service-worker cache, from the same servers the map already uses. Small load on Mapterhorn (tens of tiles per tap). Mapterhorn's page says nothing about pre-fetching, so ask them before release.
2. **Later, if needed:** our own mountains-only PMTiles on Pages, built in the deploy workflow (not committed), once range requests on Pages are confirmed.
3. **Public release:** move tiles to a CDN without a monthly bandwidth cap.

## 5. Hellenic Cadastre terms (Κτηματολόγιο, "Όροι Χρήσης")

Read at https://www.ktimatologio.gr/oroi-xrisis (last updated 28/12/2021). The share link given resolved to a Google search page, so the terms were read from the Cadastre's own site.
- Reproducing its services and data is allowed **if the source is cited** with "Πηγή δεδομένων: Ν.Π.Δ.Δ. ΕΛΛΗΝΙΚΟ ΚΤΗΜΑΤΟΛΟΓΙΟ".
- Modified data must say it was modified. Distorting the original is not allowed.
- **Resale** needs prior written permission. Otherwise commercial and non-commercial use are not told apart.
- Apps, websites, caching and automated download are **not mentioned**. No licence (CC BY, law 4727/2020) is named.
- Open data on its INSPIRE geoportal carries **each dataset's own licence**, which wasn't read. Whether the 5 m DEM is downloadable there, or only viewable, is *unverified*.
- So: the general terms don't block using the 5 m DEM with a credit, but the DEM's own licence and access still need checking (an email to the Cadastre).

## Sources

- GitHub Pages limits. https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits
- About large files on GitHub. https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github
- actions/upload-pages-artifact README. https://github.com/actions/upload-pages-artifact
- GitHub Actions limits. https://docs.github.com/en/actions/reference/limits
- Protomaps, PMTiles on cloud storage. https://docs.protomaps.com/pmtiles/cloud-storage
- Mapterhorn data access. https://mapterhorn.com/data-access
- Ελληνικό Κτηματολόγιο, Όροι Χρήσης. https://www.ktimatologio.gr/oroi-xrisis
- Tile sizes and meteo.gr's pyramid: `docs/sources/map-3d.md` §1 and §3.
