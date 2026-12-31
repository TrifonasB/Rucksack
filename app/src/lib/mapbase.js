// The map (O-20): MapLibre with our own toned-down topographic style, plus raster alternatives.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
//
// "Relief" (default) is drawn by us from open data, so every colour is ours:
//   - streets, water, forest, paths, places and peaks: OpenFreeMap vector tiles (OpenMapTiles schema,
//     free, no key: https://openfreemap.org);
//   - shaded relief and contour lines: Mapterhorn's Copernicus GLO-30 elevation tiles, the same ones
//     the slope and aspect overlays use. Contours are made in the browser (maplibre-contour).
// Zoom levels are MapLibre's (one less than Leaflet's for the same view).
import * as maplibregl from 'maplibre-gl'
// MapLibre 6 runs its worker as a separate ES module; let Vite bundle it (with its shared chunk) and
// tell MapLibre where it is, since the default "sibling of the main module" path breaks under bundling.
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import mlcontour from 'maplibre-contour'

maplibregl.setWorkerUrl(workerUrl)
import { poiImage, poiLayers, poiSource, setPoiLang } from './pois.js'
import { setSkiLang, skiLayers, skiSource } from './ski.js'
import { DEM_ATTRIBUTION, DEM_MAX_Z, DEM_URL, registerTerrainProtocol, reliefThumbnail, setGlowOn, setGlowRanges, setSnowGrid } from './overlays.js'

export const GREECE = [22.0, 39.0] // [lon, lat]
export const START_ZOOM = 6

// One elevation source shared by contours, hillshade and the overlays (cached once)
// sparse: Mapterhorn leaves out tiles over open sea (404); fall back to a lower zoom instead of failing
const dem = new mlcontour.DemSource({ url: DEM_URL, encoding: 'terrarium', maxzoom: DEM_MAX_Z, minzoom: 0, sparse: true, worker: true, cacheSize: 200,
  timeoutMs: 30000 }) // the default 10 s dropped tiles on a busy phone (blank squares in the 3D view)
/** An elevation tile from the shared cache: { width, height, data: Float32Array of metres }. */
export const getDemTile = (z, x, y, abort) => dem.getDemTile(z, x, y, abort)
let protocolsReady = false
function setupProtocols() {
  if (protocolsReady) return
  dem.setupMaplibre(maplibregl)
  registerTerrainProtocol(maplibregl, (z, x, y, abort) => dem.getDemTile(z, x, y, abort))
  protocolsReady = true
}

// "Night" (author, 2026-12-30: a dark map, the terrain light, the snow strong): a blue-black land with
// faint relief, a blue sea, light text; the white is kept for the snow (the `snow` layer), colour for the
// ranges, overlays and pins.
const C = {
  land: '#18222c', // under the elevation tint; the land colour where no elevation tile has loaded yet
  // Faint tints over the elevation tint: forest a touch greener, towns a touch lighter
  wood: '#22322a', grass: '#202a24', rock: '#2e3842', ice: '#e8f2fa', urban: '#2b333b',
  // The sea and lakes blue (author, 2026-12-31: "make the water blue to have more contrast with land"),
  // dark enough that the snow and the danger colours stay the strongest
  water: '#15406a', waterLine: '#2f6fa6', waterText: '#9cc3e4',
  road: '#56616c', roadCase: '#2a333c', minor: '#3a444e', track: '#6a604f', path: '#86715a',
  border: '#69717b', text: '#d7dee4', textSoft: '#9fadb8', halo: 'rgba(12,20,28,0.9)',
  contour: '#9fb3c4', peak: '#c7d2db', building: '#27313a', buildingLine: '#323d47',
}
// Land tinted by height: slightly lighter upwards, so the mountains stand out a little from the plains
const ELEVATION_TINT = ['interpolate', ['linear'], ['elevation'],
  0, '#141d26', 600, '#1a2530', 1200, '#23313d', 1800, '#2c3b48', 2400, '#354552']

// The snow: white above the day's snowline, painted in the browser from the elevation tiles (the
// `snow` painter in overlays.js) so it is sharp at every zoom and the line can differ from place to
// place. The line comes from the forecast job's snowlines row (migration 0015): the satellite's,
// corrected by the model inside the ranges. Until one is loaded, no snow.
// Under it the ranges' glow (setRangeGlow), its own layer so it can fade out as you zoom in.
const SNOW_TILES = (v) => [`rk-terrain://snow/{z}/{x}/{y}?v=${v}`]
const GLOW_TILES = (v) => [`rk-terrain://glow/{z}/{x}/{y}?v=${v}`]
let paintVersion = 0
/** Repaint a painted layer after its data or switch changed. */
function repaintTerrain(map, id = 'snow') {
  map.getSource(id)?.setTiles((id === 'glow' ? GLOW_TILES : SNOW_TILES)(++paintVersion))
}
/** Load the latest snowline map (today's, or the day before's) and paint it. Returns the row (day,
 *  issued_at, ranges: { id: { m, model, sat, conf } } for the range sheet's note), or null when none. */
export async function loadSnow(map, supabase) {
  const since = new Date(Date.now() - 2 * 864e5).toISOString().slice(0, 10)
  const { data, error } = await supabase.from('snowlines').select('day, issued_at, grid, ranges').gte('day', since)
    .order('day', { ascending: false }).limit(1)
  if (error || !data?.length) return null
  setSnowGrid(data[0].grid)
  repaintTerrain(map)
  const { grid, ...row } = data[0]
  return row
}
/** The ranges' glow on the Relief map: `features` the ranges (once loaded), `on` the highlight switch. */
export function setRangeGlow(map, features, on) {
  if (features) setGlowRanges(features)
  setGlowOn(on)
  repaintTerrain(map, 'glow')
}
const FONT = ['Noto Sans Regular']
const FONT_BOLD = ['Noto Sans Bold']
const FONT_ITALIC = ['Noto Sans Italic']

// Place names: Greek or English, falling back to the local name
export function nameField(lang) {
  return lang === 'en'
    ? ['coalesce', ['get', 'name_en'], ['get', 'name:latin'], ['get', 'name']]
    : ['coalesce', ['get', 'name:el'], ['get', 'name']]
}

const R = { metadata: { 'rk:group': 'relief' } }
const lineWidth = (stops) => ['interpolate', ['exponential', 1.4], ['zoom'], ...stops]

function reliefLayers(lang) {
  const name = nameField(lang)
  const roads = (classes) => ['all', ['==', ['geometry-type'], 'LineString'], ['match', ['get', 'class'], classes, true, false]]
  return [
    { ...R, id: 'elevation-tint', type: 'color-relief', source: 'dem', paint: { 'color-relief-color': ELEVATION_TINT } },
    { ...R, id: 'landcover-wood', type: 'fill', source: 'omt', 'source-layer': 'landcover',
      filter: ['==', ['get', 'class'], 'wood'], paint: { 'fill-color': C.wood, 'fill-opacity': ['interpolate', ['linear'], ['zoom'], 6, 0.15, 12, 0.3] } },
    { ...R, id: 'landcover-grass', type: 'fill', source: 'omt', 'source-layer': 'landcover',
      filter: ['match', ['get', 'class'], ['grass', 'farmland'], true, false], paint: { 'fill-color': C.grass, 'fill-opacity': 0.2 } },
    { ...R, id: 'landcover-rock', type: 'fill', source: 'omt', 'source-layer': 'landcover',
      filter: ['match', ['get', 'class'], ['rock', 'sand'], true, false], paint: { 'fill-color': C.rock, 'fill-opacity': 0.6 } },
    { ...R, id: 'landcover-ice', type: 'fill', source: 'omt', 'source-layer': 'landcover',
      filter: ['==', ['get', 'class'], 'ice'], paint: { 'fill-color': C.ice } },
    { ...R, id: 'landuse-urban', type: 'fill', source: 'omt', 'source-layer': 'landuse', minzoom: 9,
      filter: ['match', ['get', 'class'], ['residential', 'suburb', 'neighbourhood', 'commercial', 'industrial'], true, false],
      paint: { 'fill-color': C.urban, 'fill-opacity': 0.45 } },
    // The ranges' glow fades as you zoom in: the ranges are what you look for from far, the ground close up
    { ...R, id: 'glow', type: 'raster', source: 'glow',
      paint: { 'raster-resampling': 'linear', 'raster-fade-duration': 0,
        'raster-opacity': ['interpolate', ['linear'], ['zoom'], 7, 1, 9, 0.75, 11, 0.4, 13, 0.15, 15, 0.05] } },
    { ...R, id: 'snow', type: 'raster', source: 'snow',
      paint: { 'raster-resampling': 'linear', 'raster-fade-duration': 0 } },
    { ...R, id: 'hillshade', type: 'hillshade', source: 'dem',
      // Several lights (main one from the north-west), so ridges and valleys read from every side
      paint: {
        'hillshade-method': 'multidirectional',
        'hillshade-exaggeration': ['interpolate', ['linear'], ['zoom'], 5, 0.2, 8, 0.3, 11, 0.4, 13, 0.48],
        'hillshade-illumination-direction': [315, 270, 0, 225],
        'hillshade-illumination-altitude': [40, 35, 35, 30],
        // Dark shadows and a faint cool light: relief reads on the dark land and on the snow
        'hillshade-shadow-color': ['rgba(0,0,0,0.6)', 'rgba(0,0,0,0.4)', 'rgba(0,0,0,0.4)', 'rgba(0,0,0,0.3)'],
        'hillshade-highlight-color': ['rgba(200,220,235,0.22)', 'rgba(200,220,235,0.12)', 'rgba(200,220,235,0.12)', 'rgba(200,220,235,0.08)'],
      } },
    { ...R, id: 'water', type: 'fill', source: 'omt', 'source-layer': 'water', paint: { 'fill-color': C.water } },
    { ...R, id: 'waterway', type: 'line', source: 'omt', 'source-layer': 'waterway', minzoom: 9,
      paint: { 'line-color': C.waterLine, 'line-width': lineWidth([9, 0.5, 15, 2]) } },
    // From zoom 10, where the thresholds start: below it the source is not asked for tiles at all
    { ...R, id: 'contours', type: 'line', source: 'contours', 'source-layer': 'contours', minzoom: 10,
      paint: {
        'line-color': C.contour,
        'line-opacity': ['interpolate', ['linear'], ['zoom'], 10, ['match', ['get', 'level'], 1, 0.26, 0.13], 13, ['match', ['get', 'level'], 1, 0.42, 0.22]],
        'line-width': ['match', ['get', 'level'], 1, 1, 0.6],
      } },
    { ...R, id: 'boundary-country', type: 'line', source: 'omt', 'source-layer': 'boundary',
      filter: ['all', ['==', ['get', 'admin_level'], 2], ['!=', ['get', 'maritime'], 1]],
      paint: { 'line-color': C.border, 'line-width': 1.2, 'line-dasharray': [3, 2] } },
    { ...R, id: 'road-path', type: 'line', source: 'omt', 'source-layer': 'transportation', minzoom: 11,
      filter: roads(['path']), paint: { 'line-color': C.path, 'line-width': lineWidth([11, 0.6, 16, 1.6]), 'line-dasharray': [3, 2] } },
    { ...R, id: 'road-track', type: 'line', source: 'omt', 'source-layer': 'transportation', minzoom: 11,
      filter: roads(['track']), paint: { 'line-color': C.track, 'line-width': lineWidth([11, 0.6, 16, 2]), 'line-dasharray': [4, 2] } },
    { ...R, id: 'road-minor', type: 'line', source: 'omt', 'source-layer': 'transportation', minzoom: 10,
      filter: roads(['minor', 'service', 'tertiary']), paint: { 'line-color': C.minor, 'line-width': lineWidth([10, 0.5, 16, 4]) } },
    { ...R, id: 'road-major-case', type: 'line', source: 'omt', 'source-layer': 'transportation', minzoom: 6,
      filter: roads(['motorway', 'trunk', 'primary', 'secondary']),
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': C.roadCase, 'line-width': lineWidth([6, 0.6, 10, 2, 16, 9]) } },
    { ...R, id: 'road-major', type: 'line', source: 'omt', 'source-layer': 'transportation', minzoom: 8,
      filter: roads(['motorway', 'trunk', 'primary', 'secondary']),
      layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': C.road, 'line-width': lineWidth([8, 0.5, 10, 1.2, 16, 7]) } },
    { ...R, id: 'building', type: 'fill', source: 'omt', 'source-layer': 'building', minzoom: 14,
      paint: { 'fill-color': C.building, 'fill-outline-color': C.buildingLine } },
    // ---- labels (the overlays are inserted below this point) ----
    { ...R, id: 'label-water', type: 'symbol', source: 'omt', 'source-layer': 'water_name',
      layout: { 'text-field': name, 'text-font': FONT_ITALIC, 'text-size': 12 },
      paint: { 'text-color': C.waterText, 'text-halo-color': C.halo, 'text-halo-width': 1 } },
    { ...R, id: 'label-contour', type: 'symbol', source: 'contours', 'source-layer': 'contours', minzoom: 12,
      filter: ['>', ['get', 'level'], 0],
      layout: { 'symbol-placement': 'line', 'text-field': ['concat', ['to-string', ['get', 'ele']], ' m'], 'text-font': FONT, 'text-size': 10 },
      paint: { 'text-color': C.contour, 'text-halo-color': C.halo, 'text-halo-width': 1 } },
    { ...R, id: 'label-path', type: 'symbol', source: 'omt', 'source-layer': 'transportation_name', minzoom: 13,
      filter: ['match', ['get', 'class'], ['path', 'track'], true, false],
      layout: { 'symbol-placement': 'line', 'text-field': name, 'text-font': FONT, 'text-size': 10 },
      paint: { 'text-color': C.path, 'text-halo-color': C.halo, 'text-halo-width': 1 } },
    { ...R, id: 'label-peak', type: 'symbol', source: 'omt', 'source-layer': 'mountain_peak', minzoom: 10,
      filter: ['match', ['get', 'class'], ['saddle', 'ridge', 'cliff', 'arete'], false, true], // those: lib/pois.js
      layout: {
        'text-field': ['format', '▲ ', {}, ['coalesce', name, ''], {}, '\n', {},
          ['case', ['has', 'ele'], ['concat', ['to-string', ['get', 'ele']], ' m'], ''], { 'font-scale': 0.85 }],
        'text-font': FONT, 'text-size': 11, 'text-anchor': 'top', 'text-offset': [0, -0.5],
      },
      paint: { 'text-color': C.peak, 'text-halo-color': C.halo, 'text-halo-width': 1.2 } },
    { ...R, id: 'label-village', type: 'symbol', source: 'omt', 'source-layer': 'place', minzoom: 10,
      filter: ['match', ['get', 'class'], ['village', 'hamlet'], true, false],
      layout: { 'text-field': name, 'text-font': FONT, 'text-size': 11 },
      paint: { 'text-color': C.textSoft, 'text-halo-color': C.halo, 'text-halo-width': 1.2 } },
    { ...R, id: 'label-town', type: 'symbol', source: 'omt', 'source-layer': 'place', minzoom: 7,
      filter: ['match', ['get', 'class'], ['town', 'city'], true, false],
      layout: { 'text-field': name, 'text-font': FONT, 'text-size': ['interpolate', ['linear'], ['zoom'], 7, 11, 12, 14] },
      paint: { 'text-color': C.text, 'text-halo-color': C.halo, 'text-halo-width': 1.4 } },
    { ...R, id: 'label-country', type: 'symbol', source: 'omt', 'source-layer': 'place', maxzoom: 7,
      filter: ['==', ['get', 'class'], 'country'],
      layout: { 'text-field': name, 'text-font': FONT_BOLD, 'text-size': 13, 'text-transform': 'uppercase', 'text-letter-spacing': 0.1 },
      paint: { 'text-color': C.textSoft, 'text-halo-color': C.halo, 'text-halo-width': 1.4 } },
  ]
}
export const FIRST_LABEL = 'label-water'

// Raster alternatives (their own style, relief and labels)
const RASTERS = {
  cyclosm: {
    tiles: ['a', 'b', 'c'].map((s) => `https://${s}.tile-cyclosm.openstreetmap.fr/cyclosm/{z}/{x}/{y}.png`), maxzoom: 18,
    attribution: '<a href="https://www.cyclosm.org">CyclOSM</a> | © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  },
  // Satellite with no key and no quota: Mapterhorn's imagery, Copernicus Sentinel-2 at 10 m
  // (tilejson.json: 512 px WebP; tiles over Greece to z13, zoomed in past that). Blurrier than Esri up
  // close, but enough to see forest, rock and snow cover (docs/sources/map-3d.md §3)
  sentinel: {
    tiles: ['https://tiles.mapterhorn.com/imagery/{z}/{x}/{y}.webp'], tileSize: 512, maxzoom: 13,
    attribution: '<a href="https://mapterhorn.com/attribution">© Mapterhorn</a> | Contains modified Copernicus Sentinel data',
  },
}

// Esri World Imagery (sharp aerial photos, mostly summer). Needs an ArcGIS Location Platform API key
// (VITE_ARCGIS_KEY, from the GitHub variable ARCGIS_KEY at build time). Its style is fetched only when
// the background is chosen, and kept a week, because each style request counts as a "basemap session"
// (1,000 free a month); tiles count separately (2 million free a month). Pay-as-you-go stays off, so
// the free tier can't turn into a bill (O-30).
const ARCGIS_KEY = import.meta.env.VITE_ARCGIS_KEY
const ESRI_STYLES = ['arcgis/imagery/standard', 'arcgis/imagery'] // first that answers; only its raster sources are used
const ESRI_CREDIT = 'Powered by <a href="https://www.esri.com">Esri</a>'
const ESRI_CACHE_DAYS = 7

export const BASES = {
  relief: { short: ['Ανάγλυφο', 'Relief'], label: ['Ανάγλυφο (Rucksack)', 'Relief (Rucksack)'] },
  cyclosm: { short: ['Τοπογραφικός', 'Topo'], label: ['Τοπογραφικός (CyclOSM)', 'Topographic (CyclOSM)'] },
  sentinel: { short: ['Δορυφόρος', 'Satellite'], label: ['Δορυφορικός (Sentinel-2)', 'Satellite (Sentinel-2)'] },
  ...(ARCGIS_KEY ? { esri: { short: ['Δορυφόρος HD', 'Satellite HD'], label: ['Δορυφορικός, υψηλή ανάλυση (Esri)', 'Satellite, high resolution (Esri)'] } } : {}),
}

// Thumbnails for the background picker, all of the same spot (Olympus) so they compare at a glance.
// Raster ones are a live tile from their own server (nothing of theirs is stored by us); the Relief
// one is drawn in the browser from the cached elevation tile covering the same ground.
const THUMB_AT = { lat: 40.09, lon: 22.36 }
function tileXY(z) {
  const n = 2 ** z
  const x = Math.floor(((THUMB_AT.lon + 180) / 360) * n)
  const y = Math.floor(((1 - Math.asinh(Math.tan((THUMB_AT.lat * Math.PI) / 180)) / Math.PI) / 2) * n)
  return { x, y }
}
let reliefThumb = null
export async function baseThumbnail(key) {
  if (key === 'relief') {
    if (!reliefThumb) {
      setupProtocols()
      const z = 11 // a 512 px elevation tile at z11 covers the same ground as a 256 px map tile at z12
      const { x, y } = tileXY(z)
      reliefThumb = dem.getDemTile(z, x, y).then((tile) => reliefThumbnail(tile, z, y))
      reliefThumb.catch(() => { reliefThumb = null })
    }
    return reliefThumb
  }
  if (key === 'sentinel') { // a 512 px tile at z11 covers the ground of a 256 px one at z12
    const t = tileXY(11)
    return `https://tiles.mapterhorn.com/imagery/11/${t.x}/${t.y}.webp`
  }
  const { x, y } = tileXY(12)
  if (key === 'cyclosm') return `https://a.tile-cyclosm.openstreetmap.fr/cyclosm/12/${x}/${y}.png`
  if (key === 'esri') return `https://ibasemaps-api.arcgis.com/arcgis/rest/services/World_Imagery/MapServer/tile/12/${y}/${x}?token=${encodeURIComponent(ARCGIS_KEY)}`
  return null
}

function buildStyle(lang) {
  const sources = {
    omt: { type: 'vector', url: 'https://tiles.openfreemap.org/planet' },
    dem: { type: 'raster-dem', encoding: 'terrarium', tiles: [dem.sharedDemProtocolUrl], tileSize: 512, maxzoom: DEM_MAX_Z, attribution: DEM_ATTRIBUTION },
    // The same tiles again for the 3D surface (MapLibre draws better with terrain and hillshade on separate
    // sources). Through the shared protocol it costs no extra download, and nothing loads until 3D is on.
    terrain: { type: 'raster-dem', encoding: 'terrarium', tiles: [dem.sharedDemProtocolUrl], tileSize: 512, maxzoom: DEM_MAX_Z },
    // A coarser surface that weak phones start with in 3D (see setMap3d)
    'terrain-light': { type: 'raster-dem', encoding: 'terrarium', tiles: [dem.sharedDemProtocolUrl], tileSize: 512, maxzoom: 10 },
    contours: {
      // To zoom 14, the last threshold; closer in its lines are drawn larger, not computed again
      type: 'vector', minzoom: 10, maxzoom: 14,
      tiles: [dem.contourProtocolUrl({
        // zoom: [minor, major] in metres; none below zoom 10
        thresholds: { 10: [100, 500], 11: [50, 250], 12: [20, 100], 14: [10, 50] },
        contourLayer: 'contours', elevationKey: 'ele', levelKey: 'level', overzoom: 1,
      })],
    },
    // Painted from the elevation tiles: the ranges' glow and the snow (loadSnow, setRangeGlow)
    snow: { type: 'raster', tiles: SNOW_TILES(0), tileSize: 512, maxzoom: DEM_MAX_Z,
      attribution: 'Snow: <a href="https://earthdata.nasa.gov/gibs">NASA GIBS</a> (VIIRS)' },
    glow: { type: 'raster', tiles: GLOW_TILES(0), tileSize: 512, maxzoom: DEM_MAX_Z },
    'pois-gr': poiSource(),
    'ski-gr': skiSource(),
  }
  const rasterLayers = []
  for (const [key, r] of Object.entries(RASTERS)) {
    sources[`raster-${key}`] = { type: 'raster', tiles: r.tiles, tileSize: r.tileSize ?? 256, maxzoom: r.maxzoom, attribution: r.attribution }
    rasterLayers.push({ id: `raster-${key}`, type: 'raster', source: `raster-${key}`, metadata: { 'rk:group': key },
      layout: { visibility: 'none' } })
  }
  return {
    version: 8,
    glyphs: 'https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf',
    sources,
    layers: [
      { id: 'background', type: 'background', paint: { 'background-color': C.land } },
      ...rasterLayers,
      ...reliefLayers(lang),
      ...skiLayers(lang),
      ...poiLayers(lang),
    ],
  }
}

function storedBase() {
  try { return localStorage.getItem('base') } catch { return null }
}
export function initialBase() {
  const b = storedBase()
  return BASES[b] ? b : 'relief'
}
export function rememberBase(b) {
  try { localStorage.setItem('base', b) } catch { /* private mode */ }
}

async function esriStyle() {
  try {
    const c = JSON.parse(localStorage.getItem('esri-style') || 'null')
    if (c && Date.now() - c.at < ESRI_CACHE_DAYS * 86400000) return c.style
  } catch { /* no cache */ }
  for (const path of ESRI_STYLES) {
    const url = `https://basemapstyles-api.arcgis.com/arcgis/rest/services/styles/v2/styles/${path}?token=${encodeURIComponent(ARCGIS_KEY)}`
    const r = await fetch(url)
    if (!r.ok) continue
    const style = await r.json()
    if (!Object.values(style.sources || {}).some((s) => s.type === 'raster')) continue
    try { localStorage.setItem('esri-style', JSON.stringify({ at: Date.now(), style })) } catch { /* full or private */ }
    return style
  }
  throw new Error('Esri imagery style not available (check the ArcGIS key)')
}

/** Add Esri's imagery (raster sources only) under the relief layers, hidden; once per map. */
async function addEsri(map) {
  if (map.getLayer('esri-0')) return
  const style = await esriStyle()
  let n = 0
  for (const [id, src] of Object.entries(style.sources)) {
    if (src.type !== 'raster') continue
    const credit = src.attribution ? `${src.attribution} | ${ESRI_CREDIT}` : `Esri and its data providers | ${ESRI_CREDIT}`
    const { url, tileSize, maxzoom, minzoom } = src
    // Esri's style points at an ArcGIS MapServer, which isn't TileJSON: build its tile template ourselves
    const tiles = src.tiles ?? (url && /\/MapServer\/?$/.test(url)
      ? [`${url.replace(/\/$/, '')}/tile/{z}/{y}/{x}?token=${encodeURIComponent(ARCGIS_KEY)}`] : null)
    if (!tiles) continue
    map.addSource(`esri-${id}`, { type: 'raster', tiles, tileSize: tileSize ?? 256,
      ...(maxzoom != null ? { maxzoom } : {}), ...(minzoom != null ? { minzoom } : {}), attribution: credit })
    map.addLayer({ id: `esri-${n++}`, type: 'raster', source: `esri-${id}`, metadata: { 'rk:group': 'esri' },
      layout: { visibility: 'none' } }, 'landcover-wood')
  }
}

/** Show one background: the relief style's layers, or one raster. */
export async function setBase(map, key) {
  if (key === 'esri') await addEsri(map)
  for (const layer of map.getStyle().layers) {
    const g = layer.metadata?.['rk:group']
    if (g) map.setLayoutProperty(layer.id, 'visibility', g === key ? 'visible' : 'none')
  }
  // Esri requires "Powered by Esri" to stay visible, so it doesn't fold away with the other credits
  map.getContainer().classList.toggle('base-esri', key === 'esri')
}

/** Switch the relief style's labels between Greek and English. */
export function setMapLang(map, lang) {
  const name = nameField(lang)
  for (const id of ['label-water', 'label-path', 'label-village', 'label-town', 'label-country']) {
    if (map.getLayer(id)) map.setLayoutProperty(id, 'text-field', name)
  }
  if (map.getLayer('label-peak')) {
    map.setLayoutProperty('label-peak', 'text-field', ['format', '▲ ', {}, ['coalesce', name, ''], {}, '\n', {},
      ['case', ['has', 'ele'], ['concat', ['to-string', ['get', 'ele']], ' m'], ''], { 'font-scale': 0.85 }])
  }
  setPoiLang(map, lang)
  setSkiLang(map, lang)
}

/** Metres above sea at [lon, lat], from the elevation tiles (z12, as the overlays); null where none. */
export async function elevationAt(lon, lat) {
  const z = DEM_MAX_Z, n = 2 ** z
  const fx = ((lon + 180) / 360) * n
  const fy = ((1 - Math.asinh(Math.tan((lat * Math.PI) / 180)) / Math.PI) / 2) * n
  const x = Math.floor(fx), y = Math.floor(fy)
  try {
    const t = await dem.getDemTile(z, x, y)
    const px = Math.min(t.width - 1, Math.floor((fx - x) * t.width))
    const py = Math.min(t.height - 1, Math.floor((fy - y) * t.height))
    const v = t.data[py * t.width + px]
    return Number.isFinite(v) ? Math.round(v) : null
  } catch { return null }
}

/**
 * A map with the Rucksack style, the chosen background, no rotation (simpler on a phone).
 * Credits are compact: shown in full when the map opens and folded into an ⓘ button at the first pan
 * or zoom, as the OpenStreetMap attribution guidelines allow; the full texts are on #/credits.
 */
export function createMap(container, { center = GREECE, zoom = START_ZOOM, lang = 'el', base = initialBase() } = {}) {
  setupProtocols()
  const map = new maplibregl.Map({
    container, center, zoom, style: buildStyle(lang),
    attributionControl: { compact: true },
    // Right-drag (3D only, see setMap3d): left-right turns, up-down tilts
    dragRotate: false, pitchWithRotate: true, maxPitch: 0,
  })
  map.touchZoomRotate.disableRotation()
  map.keyboard.disableRotation()
  const esri = document.createElement('a')
  esri.className = 'esri-badge'
  esri.href = 'https://www.esri.com'
  esri.target = '_blank'
  esri.rel = 'noopener'
  esri.textContent = 'Powered by Esri'
  map.getContainer().appendChild(esri)
  // Collapse the credits on the first zoom too (MapLibre's compact control folds them on drag only)
  const fold = () => {
    const el = map.getContainer().querySelector('.maplibregl-ctrl-attrib.maplibregl-compact-show')
    if (el) el.classList.remove('maplibregl-compact-show')
  }
  map.once('zoomstart', fold)
  // The points of interest's badges, drawn when a layer first asks for one (lib/pois.js)
  map.on('styleimagemissing', (e) => {
    if (!e.id.startsWith('poi-') || map.hasImage(e.id)) return
    const img = poiImage(e.id.slice(4))
    if (img) map.addImage(e.id, img.image, img.options)
  })
  // Mapterhorn has no elevation tiles over open sea (404): expected, not an error. Log everything else.
  map.on('error', (e) => {
    const msg = String(e.error?.message ?? e.error ?? '')
    const elevationSource = e.sourceId === 'dem' || String(e.sourceId).startsWith('terrain') || e.sourceId === 'contours' || String(e.sourceId).startsWith('ov-')
    if (msg.includes('404') && (elevationSource || msg.includes('mapterhorn'))) return
    console.error(e.error || e)
  })
  map.once('style.load', () => setBase(map, base).catch((e) => { console.error(e); setBase(map, 'relief') }))
  return map
}

// 3D: on the main map (off by default, remembered on this phone) and in the location picker's full
// screen view (not remembered). Relief is lifted by one fixed amount, so mountains stand out (author,
// 2026-12-30). It used to ease from ×1.4 to ×1.2 with zoom, but each change made MapLibre rebuild the
// whole 3D surface mid-gesture (flicker, jumping layers, black frames), so it is set once. Heights read
// from the 3D map include the lift, so never use them for a report (terrain.js gives a report's elevation).
//
// 3D draws the map into textures before draping it, so it is drawn at pixel ratio 2 at most (as
// meteo.gr does): on a density-3 phone that more than halves the graphics memory, which otherwise runs
// out and the browser drops the map (a black screen). 2D keeps the phone's full sharpness.
//
// Weak phones (Save-Data on, or fewer than 4 cores or 4 GB memory, where the browser says so) get a
// light 3D for the whole session: a coarser surface (elevation tiles to zoom 10) at pixel ratio 1,
// true height, no sky or haze.
const PITCH_3D = 50
const MAX_PITCH_3D = 60
export const TERRAIN_LIFT = 1.3
const MAX_RATIO_3D = 2
// A night sky over the horizon, and haze on far ground when a whole range is in view; both fade out
// by zoom 12, so close-up terrain stays clear. Seen only when the map is tilted.
const SKY = {
  'sky-color': '#0d1824', 'horizon-color': '#2a3a4a', 'fog-color': C.land,
  'sky-horizon-blend': 0.6, 'horizon-fog-blend': 0.7,
  'fog-ground-blend': ['interpolate', ['linear'], ['zoom'], 8, 0.5, 12, 1],
  'atmosphere-blend': ['interpolate', ['linear'], ['zoom'], 10, 1, 12, 0],
}
export function stored3d() {
  try { return localStorage.getItem('map3d') === '1' } catch { return false }
}
export function weakDevice() {
  const n = navigator
  if (n.connection?.saveData) return true
  if (n.hardwareConcurrency && n.hardwareConcurrency < 4) return true
  if (n.deviceMemory && n.deviceMemory < 4) return true
  return false // a value the browser doesn't give means "not weak"
}
// `tilt`: the pitch to ease to. The app opens on all of Greece, where a tilt shows the horizon as far as
// Austria, so it opens in 3D flat (tilt 0) and tilts on zooming to a range (author, 2026-12-30).
export function setMap3d(map, on, { remember = true, light = weakDevice(), tilt = PITCH_3D } = {}) {
  if (remember) try { localStorage.setItem('map3d', on ? '1' : '0') } catch { /* private mode */ }
  map.getContainer().classList.toggle('map-3d', on)
  const was3d = !!map._rkLift
  map._rkLift = null
  stopOrbit(map)
  if (on && !was3d) map._rkFullRatio = map.getPixelRatio() // the 2D sharpness, given back when 3D ends
  const full = map._rkFullRatio ?? map.getPixelRatio()
  const ratio3d = Math.min(full, MAX_RATIO_3D)
  if (on) {
    // The terrain is set here once and never changed while in use
    map._rkLift = true
    if (light) {
      // Weak phones stay light for the whole session: nothing is rebuilt while in use, and the extras
      // (lift, sky and haze) are left out (author, 2026-12-30: they are nice to have, not function)
      map.setPixelRatio(1)
      map.setTerrain({ source: 'terrain-light', exaggeration: 1 })
    } else {
      if (map.getPixelRatio() !== ratio3d) map.setPixelRatio(ratio3d)
      map.setTerrain({ source: 'terrain', exaggeration: TERRAIN_LIFT })
      map.setSky(SKY)
    }
    map.setMaxPitch(MAX_PITCH_3D)
    // Phone: two fingers dragged up or down tilt, twisted turn. Computer: right-drag (or Ctrl + drag)
    // left-right turns, up-down tilts
    map.dragRotate.enable()
    map.touchZoomRotate.enableRotation()
    map.keyboard.enableRotation()
    if (tilt) map.easeTo({ pitch: tilt, duration: 800 })
  } else {
    map.setTerrain(null)
    if (map._rkFullRatio && map.getPixelRatio() !== map._rkFullRatio) map.setPixelRatio(map._rkFullRatio)
    map._rkFullRatio = null
    map.dragRotate.disable()
    map.touchZoomRotate.disableRotation()
    map.keyboard.disableRotation()
    map.easeTo({ pitch: 0, bearing: 0, duration: 600 })
    map.once('moveend', () => { if (!map._rkLift) { map.setPitch(0); map.setMaxPitch(0) } })
  }
}

// Slow turn around the centre of the view (3D only), e.g. after zooming to a range. Any touch, click or
// wheel on the map or its buttons stops it (the compass too); `onStop` lets the page update its button.
const ORBIT_DEG_PER_S = 4
export function startOrbit(map, onStop) {
  stopOrbit(map)
  if (!map._rkLift) return
  const box = map.getContainer()
  let last = null
  const step = (now) => {
    if (!map._rkOrbit) return
    if (last == null) last = now // the frame clock, not performance.now(): it can start slightly earlier
    map.setBearing((map.getBearing() + ((now - last) / 1000) * ORBIT_DEG_PER_S) % 360)
    last = now
    map._rkOrbit.frame = requestAnimationFrame(step)
  }
  const stop = (e) => { if (!e?.target?.closest?.('[data-orbit]')) stopOrbit(map) } // its own button toggles it
  map._rkOrbit = { frame: requestAnimationFrame(step), stop, onStop }
  for (const ev of ['pointerdown', 'wheel', 'keydown']) box.addEventListener(ev, stop, { capture: true, passive: true })
}
export function stopOrbit(map) {
  const o = map._rkOrbit
  if (!o) return
  map._rkOrbit = null
  cancelAnimationFrame(o.frame)
  const box = map.getContainer()
  for (const ev of ['pointerdown', 'wheel', 'keydown']) box.removeEventListener(ev, o.stop, { capture: true })
  o.onStop?.()
}
export const orbiting = (map) => !!map._rkOrbit

export function hasInstability(o) {
  return (o.signs || []).some((s) => s !== 'none') || (o.avalanches || []).length > 0
}

// Pit reports are squares, conditions are circles; red when signs of instability or avalanches were seen.
export function pinElement(o) {
  const el = document.createElement('div')
  el.className = `pin ${o.kind === 'pit' ? 'pin-pit' : 'pin-cond'} ${hasInstability(o) ? 'pin-red' : ''}`
  return el
}

export function gpsElement() {
  const el = document.createElement('div')
  el.className = 'pin-me'
  return el
}

/** A circle of `radius` metres around [lon, lat], as a GeoJSON polygon (blurred positions). */
export function circlePolygon([lon, lat], radius, n = 48) {
  const ring = []
  const dLat = radius / 111320
  const dLon = radius / (111320 * Math.cos((lat * Math.PI) / 180))
  for (let i = 0; i <= n; i++) {
    const a = (i / n) * 2 * Math.PI
    ring.push([lon + dLon * Math.cos(a), lat + dLat * Math.sin(a)])
  }
  return { type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [ring] } }
}

/** Bounding box [[w, s], [e, n]] of a GeoJSON feature. */
export function featureBounds(f) {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity
  const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates
  for (const p of polys) for (const [x, y] of p[0]) { w = Math.min(w, x); e = Math.max(e, x); s = Math.min(s, y); n = Math.max(n, y) }
  return [[w, s], [e, n]]
}

export { maplibregl }
