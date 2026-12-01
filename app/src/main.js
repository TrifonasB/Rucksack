// Rucksack observations app.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { createApp } from 'vue'
import { createRouter, createWebHashHistory } from 'vue-router'
import 'leaflet/dist/leaflet.css'
import './style.css'
import App from './App.vue'
import Home from './views/Home.vue'
import Capture from './views/Capture.vue'
import Draft from './views/Draft.vue'
import Account from './views/Account.vue'
import Review from './views/Review.vue'
import PublicMap from './views/PublicMap.vue'

const router = createRouter({
  history: createWebHashHistory(), // GitHub Pages has no server-side routing
  routes: [
    { path: '/', component: Home },
    { path: '/capture/:id', component: Capture, props: true },
    { path: '/draft/:id', component: Draft, props: true },
    { path: '/account', component: Account },
    { path: '/review', component: Review },
    { path: '/map', component: PublicMap },
    // Unknown address (e.g. an older cached app opening a newer link): go home instead of a blank page.
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

createApp(App).use(router).mount('#app')
