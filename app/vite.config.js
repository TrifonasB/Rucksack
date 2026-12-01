// Rucksack observations app — build configuration.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  // Served from https://trifonasb.github.io/Rucksack/ (O-10)
  base: '/Rucksack/',
  // MapLibre's worker is an ES module (imported with ?worker&url in src/lib/mapbase.js)
  worker: { format: 'es' },
  plugins: [
    vue(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['icon.svg'],
      manifest: {
        name: 'Rucksack — Παρατηρήσεις χιονιού',
        short_name: 'Rucksack',
        description: 'Field observations of snow and avalanches in the Greek mountains',
        lang: 'el',
        theme_color: '#0b1d2e',
        background_color: '#0b1d2e',
        display: 'standalone',
        orientation: 'portrait',
        start_url: '/Rucksack/',
        scope: '/Rucksack/',
        icons: [
          { src: 'icon.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'any maskable' },
        ],
      },
      workbox: {
        // The app shell works offline; drafts live in IndexedDB on the phone (O-03)
        navigateFallback: '/Rucksack/index.html',
        globPatterns: ['**/*.{js,css,html,svg,png,woff2}'],
        // Map tiles already viewed stay available offline (no bulk download: tile policies, O-20)
        runtimeCaching: [{
          // OpenFreeMap (vector tiles, fonts): viewed tiles only, kept a week and refreshed in the
          // background; its terms say nothing on browser caching, so we stay modest
          urlPattern: /^https:\/\/tiles\.openfreemap\.org\//,
          handler: 'StaleWhileRevalidate',
          options: {
            cacheName: 'openfreemap',
            expiration: { maxEntries: 2000, maxAgeSeconds: 7 * 86400 },
            cacheableResponse: { statuses: [0, 200] },
          },
        }, {
          urlPattern: /^https:\/\/([a-c]\.tile-cyclosm\.openstreetmap\.fr|[a-c]\.tile\.opentopomap\.org|tiles\.maps\.eox\.at|tiles\.mapterhorn\.com)\//,
          handler: 'CacheFirst',
          options: {
            cacheName: 'map-tiles',
            expiration: { maxEntries: 3000, maxAgeSeconds: 30 * 86400 },
            cacheableResponse: { statuses: [0, 200] },
          },
        }],
      },
    }),
  ],
})
