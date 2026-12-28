<!-- A QR code for a text (here the report's link), drawn as one SVG path so it prints sharp.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import qrcode from 'qrcode-generator'

const props = defineProps({ text: String, size: { type: Number, default: 84 } })

const qr = computed(() => {
  const q = qrcode(0, 'M') // 0: the smallest version that fits; M: 15 % error correction
  q.addData(props.text)
  q.make()
  const n = q.getModuleCount()
  let d = ''
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (q.isDark(r, c)) d += `M${c + 4},${r + 4}h1v1h-1z`
  return { n: n + 8, d } // 4 modules of quiet zone on each side
})
</script>

<template>
  <svg :viewBox="`0 0 ${qr.n} ${qr.n}`" :width="size" :height="size" role="img" :aria-label="text" shape-rendering="crispEdges">
    <rect :width="qr.n" :height="qr.n" fill="#fff" />
    <path :d="qr.d" fill="#000" />
  </svg>
</template>
