<!-- The caution mark on layers with a sign of instability (lib/signs.js): a filled triangle with
     "!", red for a sign, yellow for a weaker one. Filled, so it reads apart from the red of crust
     layers and from the red fracture lines, with no outline around the layer.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
defineProps({ level: { type: Number, default: 2 }, size: { type: [Number, String], default: 16 } })
</script>

<template>
  <svg :class="['warn-mark', `sign${level}`]" :width="size" :height="size" viewBox="0 0 24 24" aria-hidden="true">
    <path d="M12 2.5 22.5 21h-21z" stroke-linejoin="round" />
    <path d="M12 9v6M12 18.2v.01" class="warn-bang" />
  </svg>
</template>

<style scoped>
.warn-mark { display: inline-block; flex-shrink: 0; vertical-align: -3px; }
.warn-mark path:first-child { fill: var(--danger); stroke: var(--danger); stroke-width: 1.5; }
.warn-mark.sign1 path:first-child { fill: var(--accent); stroke: var(--accent); }
.warn-bang { fill: none; stroke: #15202b; stroke-width: 2.6; stroke-linecap: round; }
</style>
