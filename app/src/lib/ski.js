// Ski lifts and pistes on the map (author, 2026-12-31: "can you add the ski resort lines and pists on
// the map?"). From OpenStreetMap, shipped with the app as ski-gr.geojson (tools/osm_ski.py): the map's
// tiles carry lift stations as points only, and no pistes.
// Pistes in the European colours the Greek resorts use (green, blue, red, black), each over a light edge
// so the black ones show on a dark background; off-piste and touring routes dashed; lifts as a dark line
// with a white edge, as on resort maps.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.

/** Piste classes: OSM piste:difficulty (downhill) or piste:type → names and colour. */
export const PISTE_CLASSES = {
  novice: { name: ['Πίστα αρχαρίων (πράσινη)', 'Beginner piste (green)'], color: '#2e9e4f' },
  easy: { name: ['Εύκολη πίστα (μπλε)', 'Easy piste (blue)'], color: '#2f7de1' },
  intermediate: { name: ['Μέτρια πίστα (κόκκινη)', 'Intermediate piste (red)'], color: '#e03a3a' },
  advanced: { name: ['Δύσκολη πίστα (μαύρη)', 'Difficult piste (black)'], color: '#161616' },
  expert: { name: ['Πολύ δύσκολη πίστα', 'Expert piste'], color: '#161616', dash: true },
  freeride: { name: ['Εκτός πίστας (freeride)', 'Off-piste route (freeride)'], color: '#f08c1a', dash: true },
  downhill: { name: ['Πίστα (χωρίς βαθμό)', 'Piste (no grade)'], color: '#7d8a96' },
  nordic: { name: ['Πίστα αντοχής', 'Cross-country trail'], color: '#8e6bd6', dash: true },
  skitour: { name: ['Διαδρομή ορειβατικού σκι', 'Ski touring route'], color: '#b05fc4', dash: true },
}
export const LIFT = { name: ['Αναβατήρας', 'Ski lift'], color: '#1c2630', edge: '#f2f5f7' }
const LIFT_KINDS = {
  cable_car: ['Τελεφερίκ', 'Cable car'], gondola: ['Γόνδολα', 'Gondola'], mixed_lift: ['Μικτός αναβατήρας', 'Mixed lift'],
  chair_lift: ['Εναέριος αναβατήρας (καθίσματα)', 'Chairlift'], drag_lift: ['Συρόμενος αναβατήρας', 'Drag lift'],
  't-bar': ['Συρόμενος αναβατήρας (T)', 'T-bar'], 'j-bar': ['Συρόμενος αναβατήρας (J)', 'J-bar'],
  platter: ['Συρόμενος αναβατήρας (δίσκος)', 'Button lift'], rope_tow: ['Συρόμενο σχοινί', 'Rope tow'],
  magic_carpet: ['Κυλιόμενος διάδρομος', 'Magic carpet'],
}

/** A feature's piste class key. */
export const pisteClass = (p) => (p.k === 'downhill' ? (PISTE_CLASSES[p.d] ? p.d : 'downhill') : p.k)
const classExpr = ['case', ['==', ['get', 'k'], 'downhill'],
  ['match', ['get', 'd'], ['novice', 'easy', 'intermediate', 'advanced', 'expert', 'freeride'], ['get', 'd'], 'downhill'], ['get', 'k']]
const colorExpr = ['match', classExpr, ...Object.entries(PISTE_CLASSES).flatMap(([k, c]) => [k, c.color]), '#7d8a96']
const dashed = Object.keys(PISTE_CLASSES).filter((k) => PISTE_CLASSES[k].dash)
const isPiste = ['==', ['get', 't'], 'piste']
const isLift = ['==', ['get', 't'], 'lift']
const lineOnly = ['==', ['geometry-type'], 'LineString']
const width = (a, b) => ['interpolate', ['linear'], ['zoom'], 11, a, 16, b]

export function skiSource() {
  return { type: 'geojson', data: new URL(`${import.meta.env.BASE_URL}ski-gr.geojson`, location.href).href,
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' }
}

const name = (lang) => (lang === 'en' ? ['coalesce', ['get', 'ne'], ['get', 'n'], ''] : ['coalesce', ['get', 'n'], ''])
const along = (lang, size) => ({ 'symbol-placement': 'line', 'text-field': name(lang), 'text-font': ['Noto Sans Regular'],
  'text-size': size, 'text-max-angle': 35, 'text-padding': 4 })
const labelPaint = { 'text-color': '#e8edf1', 'text-halo-color': 'rgba(12,20,28,0.9)', 'text-halo-width': 1.2 }

/** The layers: piste areas, pistes (edge, then colour), lifts (edge, then line), names along them, and a
 *  wide transparent line over all to take a tap. From zoom 11, where a resort is a few hundred pixels. */
export function skiLayers(lang) {
  const pl = ['all', isPiste, lineOnly]
  return [
    { id: 'ski-area', type: 'fill', source: 'ski-gr', minzoom: 11, filter: ['all', isPiste, ['==', ['geometry-type'], 'Polygon']],
      paint: { 'fill-color': colorExpr, 'fill-opacity': 0.22 } },
    { id: 'ski-piste-edge', type: 'line', source: 'ski-gr', minzoom: 11, filter: pl,
      layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': 'rgba(255,255,255,0.75)', 'line-width': width(2.6, 6) } },
    { id: 'ski-piste', type: 'line', source: 'ski-gr', minzoom: 11, filter: ['all', pl, ['!', ['in', classExpr, ['literal', dashed]]]],
      layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': colorExpr, 'line-width': width(1.4, 3.6) } },
    { id: 'ski-piste-dash', type: 'line', source: 'ski-gr', minzoom: 11, filter: ['all', pl, ['in', classExpr, ['literal', dashed]]],
      layout: { 'line-join': 'round' }, paint: { 'line-color': colorExpr, 'line-width': width(1.4, 3.6), 'line-dasharray': [2, 1.5] } },
    { id: 'ski-lift-edge', type: 'line', source: 'ski-gr', minzoom: 11, filter: isLift,
      paint: { 'line-color': LIFT.edge, 'line-width': width(2.6, 5) } },
    { id: 'ski-lift', type: 'line', source: 'ski-gr', minzoom: 11, filter: isLift,
      paint: { 'line-color': LIFT.color, 'line-width': width(1.2, 2.4) } },
    { id: 'ski-label', type: 'symbol', source: 'ski-gr', minzoom: 14, filter: lineOnly,
      layout: { ...along(lang, 10), 'symbol-sort-key': ['case', isLift, 0, 1] }, paint: labelPaint },
    { id: 'ski-hit', type: 'line', source: 'ski-gr', minzoom: 11,
      paint: { 'line-color': '#000', 'line-opacity': 0, 'line-width': 16 } },
  ]
}
export const SKI_DRAWN = ['ski-area', 'ski-piste-edge', 'ski-lift']
export const SKI_TAP = ['ski-hit', 'ski-area']

export function setSkiLang(map, lang) {
  if (map.getLayer('ski-label')) map.setLayoutProperty('ski-label', 'text-field', name(lang))
}

/** What a tapped feature is: title (lift type or piste class) and its name. */
export function skiText(p, en) {
  const i = en ? 1 : 0
  const title = p.t === 'lift' ? (LIFT_KINDS[p.k] || LIFT.name)[i] : PISTE_CLASSES[pisteClass(p)].name[i]
  return { title, name: en ? p.ne || p.n : p.n }
}

/** Legend items for the ski features in view, in a fixed order. */
export function skiLegend(features, en) {
  const keys = new Set(features.map((f) => (f.properties.t === 'lift' ? 'lift' : pisteClass(f.properties))))
  const i = en ? 1 : 0
  const items = Object.entries(PISTE_CLASSES).filter(([k]) => keys.has(k))
    .map(([, c]) => ({ shape: c.dash ? 'dash' : 'line', color: c.color, label: c.name[i] }))
  if (keys.has('lift')) items.push({ shape: 'lift', color: LIFT.color, label: LIFT.name[i] })
  return items
}
