// Map backgrounds and pin styles (O-20).
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import L from 'leaflet'
import { contourLayer, hillshadeLayer } from './overlays.js'

export const GREECE = [39.0, 22.0]

export const BASES = {
  // Default: the OpenStreetMap standard map (no relief or contours of its own), softened, with our own
  // shaded relief and contours on top, light when zoomed out (drawn from the GLO-30 elevation tiles).
  relief: {
    label: ['Ανάγλυφο (Rucksack)', 'Relief (Rucksack)'],
    make: () => L.layerGroup([
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19, className: 'base-soft',
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      }),
      hillshadeLayer(),
      contourLayer(),
    ]),
  },
  cyclosm: {
    label: ['CyclOSM', 'CyclOSM'],
    make: () => L.tileLayer('https://{s}.tile-cyclosm.openstreetmap.fr/cyclosm/{z}/{x}/{y}.png', {
      subdomains: 'abc', maxZoom: 18,
      attribution: '<a href="https://www.cyclosm.org">CyclOSM</a> | © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }),
  },
  topo: {
    label: ['Τοπογραφικός (OpenTopoMap)', 'Topographic (OpenTopoMap)'],
    make: () => L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png', {
      subdomains: 'abc', maxZoom: 17,
      attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, SRTM | style © <a href="https://opentopomap.org">OpenTopoMap</a> (CC BY-SA)',
    }),
  },
  satellite: {
    label: ['Δορυφορικός (Sentinel-2)', 'Satellite (Sentinel-2)'],
    make: () => L.tileLayer('https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg', {
      maxZoom: 15,
      attribution: '<a href="https://s2maps.eu">Sentinel-2 cloudless</a> by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2016)',
    }),
  },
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

export function hasInstability(o) {
  return (o.signs || []).some((s) => s !== 'none') || (o.avalanches || []).length > 0
}

// Pit reports are squares, conditions are circles; red when signs of instability or avalanches were seen.
export function pinIcon(o) {
  const red = hasInstability(o)
  const shape = o.kind === 'pit' ? 'pin-pit' : 'pin-cond'
  return L.divIcon({
    className: '',
    html: `<div class="pin ${shape} ${red ? 'pin-red' : ''}"></div>`,
    iconSize: [26, 26], iconAnchor: [13, 13], popupAnchor: [0, -12],
  })
}

export function gpsIcon() {
  return L.divIcon({ className: '', html: '<div class="pin-me"></div>', iconSize: [28, 28], iconAnchor: [14, 14] })
}
