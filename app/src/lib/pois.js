// Points of interest on the map (author, 2026-12-31: "add the mountain refuges ... add all of them").
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
//
// Two sources, both OpenStreetMap:
//   - the OpenFreeMap vector tiles the map already loads (OpenMapTiles `poi` layer): ski lifts and ski
//     areas, drinking water, viewpoints, campsites, car parks, signposts; saddles, ridges and cliffs
//     from the `mountain_peak` layer. Most are in a tile from zoom 14 only.
//   - pois-gr.geojson, shipped with the app (tools/osm_pois.py): refuges, unstaffed huts and mountain
//     shelters (shown from zoom 11), springs and caves.
// Each kind gets a round badge (an icon drawn here, as the app's line icons); a tap shows its name and
// height. The tiles carry no height for their points, so it comes from the elevation tiles then.

/** Kind → names, badge colour and line icon (24 × 24 grid, as components/Icon.vue). */
export const POI_KINDS = {
  refuge: { name: ['Καταφύγιο', 'Mountain refuge'], color: '#c0392b',
    paths: ['M4 11l8-6 8 6', 'M6 9.5V19h12V9.5', 'M10 19v-5h4v5'] },
  hut: { name: ['Ανοιχτό καταφύγιο, χωρίς φύλακα', 'Unstaffed hut'], color: '#9a6b3f',
    paths: ['M4 11l8-6 8 6', 'M6 9.5V19h12V9.5', 'M10 19v-5h4v5'] },
  shelter: { name: ['Στέγαστρο', 'Shelter'], color: '#9a6b3f', paths: ['M3 18L12 6l9 12', 'M7 18h10'] },
  lift: { name: ['Σταθμός αναβατήρα', 'Ski lift station'], color: '#2f6db5',
    paths: ['M3 6.5L21 3', 'M12 5v3.5', 'M7.5 8.5h9V17h-9z', 'M7.5 12.5h9'] },
  skiarea: { name: ['Χιονοδρομικό κέντρο', 'Ski resort'], color: '#2f6db5',
    paths: ['M12 3v18', 'M4.2 7.5l15.6 9', 'M4.2 16.5l15.6-9', 'M9.5 4.5L12 7l2.5-2.5', 'M9.5 19.5L12 17l2.5 2.5'] },
  water: { name: ['Πόσιμο νερό', 'Drinking water'], color: '#1f86c7',
    paths: ['M12 3c3 4.5 6 7.5 6 11a6 6 0 0 1-12 0c0-3.5 3-6.5 6-11z'] },
  spring: { name: ['Πηγή', 'Spring'], color: '#15978a',
    paths: ['M12 3c2.5 3.5 4.5 6 4.5 8.5a4.5 4.5 0 0 1-9 0C7.5 9 9.5 6.5 12 3z', 'M3 19.5c3-2 6 2 9 0s6 2 9 0'] },
  cave: { name: ['Σπήλαιο', 'Cave'], color: '#6d5c4b',
    paths: ['M3 20c0-9 4-15 9-15s9 6 9 15', 'M9 20c0-4 1.3-7 3-7s3 3 3 7'] },
  guidepost: { name: ['Πινακίδα μονοπατιού', 'Signpost'], color: '#a37a2c',
    paths: ['M12 3v18', 'M12 5.5h6.5l2 2.25-2 2.25H12', 'M12 12H5.5l-2 2.25 2 2.25H12'] },
  viewpoint: { name: ['Θέα', 'Viewpoint'], color: '#7b5ea7',
    paths: ['M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z', 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z'] },
  camp: { name: ['Κάμπινγκ', 'Campsite'], color: '#3f8f4f', paths: ['M3 19L12 5l9 14z', 'M9.5 19l2.5-5 2.5 5'] },
  parking: { name: ['Πάρκινγκ', 'Car park'], color: '#4a6a88', paths: ['M8.5 20V4h4.5a4.5 4.5 0 0 1 0 9H8.5'] },
  saddle: { name: ['Διάσελο', 'Saddle'], color: '#5d6d7c', paths: ['M3 8.5c3.5 0 5 7 9 7s5.5-7 9-7'] },
}

/** The badge for a kind, for map.addImage (24 px at pixel ratio 2). */
export function poiImage(kind) {
  const k = POI_KINDS[kind]
  if (!k) return null
  const s = 48
  const c = document.createElement('canvas')
  c.width = c.height = s
  const g = c.getContext('2d')
  g.beginPath(); g.arc(s / 2, s / 2, s / 2 - 2, 0, 2 * Math.PI)
  g.fillStyle = k.color; g.fill()
  g.lineWidth = 3; g.strokeStyle = 'rgba(255,255,255,0.9)'; g.stroke()
  g.translate(10, 10); g.scale(28 / 24, 28 / 24) // the 24-grid icon in the middle 28 px
  g.strokeStyle = '#fff'; g.lineWidth = 2.4; g.lineCap = 'round'; g.lineJoin = 'round'
  for (const d of k.paths) g.stroke(new Path2D(d))
  return { image: g.getImageData(0, 0, s, s), options: { pixelRatio: 2 } }
}

/** The badge as an image URL, for the legend. */
const urls = {}
export function poiImageUrl(kind) {
  if (urls[kind]) return urls[kind]
  const img = poiImage(kind)
  if (!img) return ''
  const c = document.createElement('canvas')
  c.width = img.image.width; c.height = img.image.height
  c.getContext('2d').putImageData(img.image, 0, 0)
  return (urls[kind] = c.toDataURL())
}

// The tiles' poi subclasses we show, and their kinds
// (refuges and shelters come from the file: the tiles have refuges from zoom 14 only, and bus shelters)
const TILE_MAIN = { station: 'lift', winter_sports: 'skiarea' }
const TILE_MINOR = { drinking_water: 'water', viewpoint: 'viewpoint', camp_site: 'camp', parking: 'parking', guidepost: 'guidepost' }
const kindOf = (map) => ['concat', 'poi-', ['match', ['get', 'subclass'], ...Object.entries(map).flat(), 'none']]
const tileFilter = (map) => ['all', ['==', ['geometry-type'], 'Point'],
  ['match', ['get', 'subclass'], Object.keys(map), true, false],
  // "station" only as a lift station (not a railway one), "guidepost" only as an information one
  ['any', ['!=', ['get', 'subclass'], 'station'], ['==', ['get', 'class'], 'aerialway']],
  ['any', ['!=', ['get', 'subclass'], 'guidepost'], ['==', ['get', 'class'], 'information']]]

const C = { text: '#c9d3db', halo: 'rgba(12,20,28,0.9)', ridge: '#9fadb8' }
const FONT = ['Noto Sans Regular']
const FONT_ITALIC = ['Noto Sans Italic']
export const tileName = (lang) => (lang === 'en'
  ? ['coalesce', ['get', 'name_en'], ['get', 'name:latin'], ['get', 'name']]
  : ['coalesce', ['get', 'name:el'], ['get', 'name']])
export const fileName = (lang) => (lang === 'en' ? ['coalesce', ['get', 'ne'], ['get', 'n'], ''] : ['coalesce', ['get', 'n'], ''])

// Names from zoom 13 (the badge alone before), dropped first when labels collide
const label = (name, from = 13) => ({
  'text-field': ['step', ['zoom'], '', from, name], 'text-font': FONT, 'text-size': 10,
  'text-anchor': 'top', 'text-offset': [0, 1.1], 'text-optional': true, 'text-max-width': 9,
})
const badge = (image) => ({ 'icon-image': image, 'icon-size': ['interpolate', ['linear'], ['zoom'], 11, 0.75, 14, 1], 'icon-padding': 1 })
const textPaint = { 'text-color': C.text, 'text-halo-color': C.halo, 'text-halo-width': 1.2 }

/** The pois-gr.geojson source (absolute URL: MapLibre loads it in its worker). */
export function poiSource() {
  return { type: 'geojson', data: new URL(`${import.meta.env.BASE_URL}pois-gr.geojson`, location.href).href,
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' }
}

/** The layers, over every background (CyclOSM draws some itself, but ours answer a tap). */
export function poiLayers(lang) {
  const tn = tileName(lang), fn = fileName(lang)
  return [
    { id: 'label-ridge', type: 'symbol', source: 'omt', 'source-layer': 'mountain_peak', minzoom: 12,
      filter: ['match', ['get', 'class'], ['ridge', 'cliff', 'arete'], true, false],
      layout: { 'text-field': tn, 'text-font': FONT_ITALIC, 'text-size': 10, 'symbol-placement': 'point' },
      paint: { 'text-color': C.ridge, 'text-halo-color': C.halo, 'text-halo-width': 1 } },
    { id: 'poi-saddle', type: 'symbol', source: 'omt', 'source-layer': 'mountain_peak', minzoom: 12,
      filter: ['==', ['get', 'class'], 'saddle'],
      layout: { ...badge('poi-saddle'), ...label(tn),
        'text-field': ['format', ['coalesce', tn, ''], {}, '\n', {},
          ['case', ['has', 'ele'], ['concat', ['to-string', ['get', 'ele']], ' m'], ''], { 'font-scale': 0.85 }] },
      paint: textPaint },
    { id: 'poi-minor', type: 'symbol', source: 'omt', 'source-layer': 'poi', minzoom: 14,
      filter: tileFilter(TILE_MINOR), layout: { ...badge(kindOf(TILE_MINOR)), ...label(tn, 15) }, paint: textPaint },
    { id: 'poi-file-minor', type: 'symbol', source: 'pois-gr', minzoom: 13,
      filter: ['match', ['get', 't'], ['spring', 'cave'], true, false],
      layout: { ...badge(['concat', 'poi-', ['get', 't']]), ...label(fn, 14) }, paint: textPaint },
    { id: 'poi-file-main', type: 'symbol', source: 'pois-gr', minzoom: 11,
      filter: ['match', ['get', 't'], ['refuge', 'hut', 'shelter'], true, false],
      layout: { ...badge(['concat', 'poi-', ['get', 't']]), ...label(fn),
        'symbol-sort-key': ['match', ['get', 't'], 'refuge', 0, 'hut', 1, 2] }, paint: textPaint },
    { id: 'poi-main', type: 'symbol', source: 'omt', 'source-layer': 'poi', minzoom: 11,
      filter: tileFilter(TILE_MAIN),
      layout: { ...badge(kindOf(TILE_MAIN)), ...label(tn), 'symbol-sort-key': 0 }, paint: textPaint },
  ]
}
export const POI_LAYERS = ['poi-main', 'poi-file-main', 'poi-file-minor', 'poi-minor', 'poi-saddle']

/** Names in the other language. */
export function setPoiLang(map, lang) {
  for (const l of poiLayers(lang)) if (map.getLayer(l.id)) map.setLayoutProperty(l.id, 'text-field', l.layout['text-field'])
}

/** The kind of a tapped feature. */
export function featureKind(f) {
  if (f.layer.id.startsWith('poi-file')) return f.properties.t
  if (f.layer.id === 'poi-saddle') return 'saddle'
  return TILE_MAIN[f.properties.subclass] || TILE_MINOR[f.properties.subclass]
}
