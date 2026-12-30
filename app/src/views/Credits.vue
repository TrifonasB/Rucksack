<!-- Map credits in full (the map itself shows short credits that fold into an ⓘ button).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { t } from '../lib/i18n.js'
</script>

<template>
  <h1>{{ t('credits') }}</h1>
  <p class="hint">{{ t('creditsIntro') }}</p>

  <h2>{{ t('creditsMapData') }}</h2>
  <p>© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors (ODbL), as vector tiles in the
    <a href="https://openmaptiles.org/">OpenMapTiles</a> schema, served by <a href="https://openfreemap.org/">OpenFreeMap</a>.</p>

  <h2>{{ t('creditsTerrain') }}</h2>
  <p>Elevation tiles by <a href="https://mapterhorn.com/attribution">Mapterhorn</a>, built from the Copernicus GLO-30
    digital elevation model:</p>
  <p class="credit-full">© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by
    the European Union and ESA; all rights reserved.</p>
  <p>Relief, contours, 3D and slopes: produced using Copernicus WorldDEM-30.</p>
  <p class="hint">{{ t('creditsTerrainUse') }}</p>

  <h2>{{ t('creditsBackgrounds') }}</h2>
  <p><a href="https://www.cyclosm.org">CyclOSM</a> (topographic background), © OpenStreetMap contributors.</p>
  <p>Satellite (Sentinel-2): imagery tiles by <a href="https://mapterhorn.com/attribution">Mapterhorn</a>. Contains
    modified Copernicus Sentinel data.</p>
  <p>Satellite, high resolution: Source: Esri, Vantor, GeoEye, Earthstar Geographics, CNES/Airbus DS, USDA, USGS, AeroGRID, IGN, and the
    GIS User Community. Powered by <a href="https://www.esri.com">Esri</a>.</p>

  <h2>{{ t('creditsSoftware') }}</h2>
  <p><a href="https://maplibre.org">MapLibre GL JS</a> and
    <a href="https://github.com/onthegomap/maplibre-contour">maplibre-contour</a> (BSD-3-Clause).
    Rucksack is open source (AGPL-3.0): <a href="https://github.com/TrifonasB/Rucksack">github.com/TrifonasB/Rucksack</a>.</p>
</template>
