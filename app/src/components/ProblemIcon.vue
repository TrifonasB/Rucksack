<!-- An avalanche problem as a small line icon (range sheet, 2026-12-30). Our own drawings: the EAWS icons
     are reserved to the province of Tyrol (avalanches.org imprint), so they are not used.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { t } from '../lib/i18n.js'

defineProps({ type: { type: String, required: true }, size: { type: [Number, String], default: 26 } })
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
    stroke-linecap="round" stroke-linejoin="round" role="img" :aria-label="t(`prob_${type}`)" class="prob-icon">
    <title>{{ t(`prob_${type}`) }}</title>
    <!-- new snow: a flake over the slope -->
    <g v-if="type === 'new_snow'"><path d="M12 3v9M8.1 5.2l7.8 4.6M15.9 5.2l-7.8 4.6" /><path d="M2 21l9-5 11 5" /></g>
    <!-- wind slab: wind lines over a lee pillow -->
    <g v-else-if="type === 'wind_slab'"><path d="M3 6h10a2.5 2.5 0 1 0-2.5-2.5M3 10h14a2.5 2.5 0 1 1-2.5 2.5" /><path d="M2 21c6-1 9-5 13-5 3 0 5 2 7 5" /></g>
    <!-- persistent weak layer: firm layers with a broken one between -->
    <g v-else-if="type === 'persistent_weak_layers'"><path d="M3 6h18M3 18h18" /><path d="M3 12h3M9 12h3M15 12h3" stroke-dasharray="0" class="weak" /></g>
    <!-- wet snow: a drop -->
    <g v-else-if="type === 'wet_snow'"><path d="M12 3c3.2 4.8 6 8 6 11.5a6 6 0 0 1-12 0C6 11 8.8 7.8 12 3z" /></g>
    <!-- gliding snow: a crack opening at the ground -->
    <g v-else-if="type === 'gliding_snow'"><path d="M2 20l20-8" /><path d="M4 15l7-3 2 4 7-3" /></g>
    <!-- cornice: an overhang -->
    <g v-else-if="type === 'cornices'"><path d="M2 9h12c4 0 6 2 6 4-3 0-5-1-6-2v10" /></g>
    <!-- any other: a circle -->
    <circle v-else cx="12" cy="12" r="7" />
  </svg>
</template>

<style scoped>
.prob-icon { flex-shrink: 0; display: block; }
.prob-icon .weak { stroke: var(--accent); stroke-width: 2.4; }
</style>
