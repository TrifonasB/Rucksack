<!-- Minimal line icons (24×24 grid, stroke = currentColor), drawn for Rucksack.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
defineProps({ name: { type: String, required: true }, size: { type: [Number, String], default: 20 } })

const PATHS = {
  menu: ['M4 7h16', 'M4 12h16', 'M4 17h16'],
  user: ['M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z', 'M4 20c1.5-3.5 4.5-5 8-5s6.5 1.5 8 5'],
  drafts: ['M7 3h7l5 5v13H7z', 'M14 3v5h5', 'M10 13h6', 'M10 17h6'],
  review: ['M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z', 'M9 12l2 2 4-4'],
  globe: ['M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z', 'M3 12h18', 'M12 3c2.5 2.7 3.8 5.7 3.8 9s-1.3 6.3-3.8 9c-2.5-2.7-3.8-5.7-3.8-9S9.5 5.7 12 3z'],
  info: ['M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z', 'M12 11v6', 'M12 7.5v.01'],
  chevron: ['M9 6l6 6-6 6'],
  chevronUp: ['M6 15l6-6 6 6'],
  mountain: ['M3 20l6.5-11 4 6.5 2.5-3.5L21 20z', 'M9.5 9l1.8 3'],
  close: ['M6 6l12 12', 'M18 6L6 18'],
  layers: ['M12 3l9 5-9 5-9-5z', 'M3 13l9 5 9-5'],
  back: ['M15 6l-6 6 6 6'],
  logout: ['M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3', 'M10 8l-4 4 4 4', 'M6 12h10'],
  shield: ['M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z'],
  trash: ['M4 7h16', 'M9 7V4h6v3', 'M6 7l1 13h10l1-13', 'M10 11v6', 'M14 11v6'],
  check: ['M5 12l5 5 9-10'],
  award: ['M12 15a5.5 5.5 0 1 0 0-11 5.5 5.5 0 0 0 0 11z', 'M8.5 14l-1.5 7 5-2.5 5 2.5-1.5-7'],
  download: ['M12 4v11', 'M7 10l5 5 5-5', 'M5 20h14'],
  snow: ['M12 3v18', 'M4.2 7.5l15.6 9', 'M4.2 16.5l15.6-9', 'M9.5 4.5L12 7l2.5-2.5', 'M9.5 19.5L12 17l2.5 2.5'],
  pit: ['M4 6h16', 'M4 10h16', 'M4 14h16', 'M4 18h16'],
  pin: ['M12 21s-6-5.5-6-11a6 6 0 0 1 12 0c0 5.5-6 11-6 11z', 'M12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z'],
  image: ['M4 5h16v14H4z', 'M4 16l5-5 4 4 3-3 4 4', 'M15.5 9.5v.01'],
  tag: ['M3 12V4h8l10 10-8 8z', 'M7.5 8.5v.01'],
  area: ['M4 18l5-11 4 7 3-4 4 8z'],
  filter: ['M4 5h16l-6 8v6l-4-2v-4z'],
  compass: ['M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z', 'M15.5 8.5l-2 5-5 2 2-5z'],
  slope: ['M3 19h18', 'M3 19L19 7'],
  elevation: ['M3 19l6-10 4 6 3-4 5 8z', 'M3 19h18'],
  camera: ['M4 8h3l2-3h6l2 3h3v11H4z', 'M12 16.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z'],
  video: ['M3 7h12v10H3z', 'M15 10l6-3v10l-6-3'],
  mic: ['M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z', 'M5 11a7 7 0 0 0 14 0', 'M12 18v3'],
  stop: ['M7 7h10v10H7z'],
  alert: ['M12 4l9 16H3z', 'M12 10v4', 'M12 17v.01'],
  wind: ['M3 9h11a3 3 0 1 0-3-3', 'M3 15h15a3 3 0 1 1-3 3', 'M3 12h8'],
  cloud: ['M7 18h10a4 4 0 0 0 .5-8A6 6 0 0 0 6 11a3.5 3.5 0 0 0 1 7z'],
  boot: ['M12 4v12', 'M7 11l5 5 5-5', 'M5 20h14'],
  avalanche: ['M3 20h18', 'M3 20L12 6l9 14', 'M9 15l2-2 2 2 2-2'],
  test: ['M5 19h14', 'M7 19V9h10v10', 'M10 6l2-3 2 3'],
  thermo: ['M12 3a2 2 0 0 0-2 2v9.5a4 4 0 1 0 4 0V5a2 2 0 0 0-2-2z', 'M12 14v4'],
  note: ['M5 4h14v16H5z', 'M8 9h8', 'M8 13h8', 'M8 17h5'],
  clock: ['M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z', 'M12 7v5l3 2'],
  send: ['M4 12l16-8-6 16-2-7z', 'M12 13l8-9'],
  plus: ['M12 5v14', 'M5 12h14'],
  ruler: ['M4 18L18 4l2 2L6 20z', 'M8 14l2 2', 'M11 11l2 2', 'M14 8l2 2'],
  more: ['M6 9l6 6 6-6'],
  expand: ['M14 4h6v6', 'M20 4l-7 7', 'M10 20H4v-6', 'M4 20l7-7'],
  target: ['M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16z', 'M12 12v.01', 'M12 2v3', 'M12 19v3', 'M2 12h3', 'M19 12h3'],
  grip: ['M6 9h12', 'M6 15h12'],
  share: ['M18 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6z', 'M6 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z', 'M18 22a3 3 0 1 0 0-6 3 3 0 0 0 0 6z', 'M8.6 10.5l6.8-4', 'M8.6 13.5l6.8 4'],
  print: ['M7 9V4h10v5', 'M5 17H3v-8h18v8h-2', 'M7 14h10v6H7z'],
  inbox: ['M4 13l2.5-7h11L20 13', 'M4 13v6h16v-6', 'M4 13h5l1 2h4l1-2h5'],
  edit: ['M4 20h4L19 9l-4-4L4 16z', 'M13.5 6.5l4 4'],
}
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
    stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="icon">
    <path v-for="(d, i) in PATHS[name]" :key="i" :d="d" />
  </svg>
</template>
