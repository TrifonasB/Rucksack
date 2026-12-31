// Rucksack observations app.
// Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE.
import { createApp } from 'vue'
import { createRouter, createWebHashHistory } from 'vue-router'
import 'maplibre-gl/dist/maplibre-gl.css'
import './style.css'
import App from './App.vue'
import MainMap from './views/MainMap.vue'
import Report from './views/Report.vue'
import Drafts from './views/Drafts.vue'
import ObservationView from './views/ObservationView.vue'
import ReportPrint from './views/ReportPrint.vue'
import ObserverView from './views/ObserverView.vue'
import Account from './views/Account.vue'
import Review from './views/Review.vue'
import Consent from './views/Consent.vue'
import Credits from './views/Credits.vue'
import Rules from './views/Rules.vue'
import ModelSnowpack from './views/ModelSnowpack.vue'
import MountainWeather from './views/MountainWeather.vue'
import WhyLevel from './views/WhyLevel.vue'
import Guide from './views/Guide.vue'
import Scorecard from './views/Scorecard.vue'

const router = createRouter({
  history: createWebHashHistory(), // GitHub Pages has no server-side routing
  routes: [
    { path: '/', component: MainMap, meta: { fullscreen: true } },
    { path: '/report/:id', component: Report, props: true, meta: { bare: true } },
    { path: '/drafts', component: Drafts },
    { path: '/obs/:id', component: ObservationView, props: true },
    { path: '/obs/:id/print', component: ReportPrint, props: true, meta: { fullscreen: true } },
    { path: '/account', component: Account },
    { path: '/observer/:nickname', component: ObserverView, props: true },
    { path: '/review', component: Review },
    { path: '/scorecard', component: Scorecard }, // model vs field (reviewers' menu)
    { path: '/consent', component: Consent },
    { path: '/credits', component: Credits },
    { path: '/rules', component: Rules },
    { path: '/snowpack/:id', component: ModelSnowpack, props: true, meta: { bare: true } }, // the floating back button
    { path: '/weather/:id', component: MountainWeather, props: true, meta: { bare: true } },
    { path: '/guide', component: Guide, meta: { bare: true } },
    { path: '/why/:id', component: WhyLevel, props: true, meta: { bare: true } }, // ?day=valid_from&band=high
    // Addresses from earlier versions
    { path: '/draft/:id', redirect: (to) => `/report/${to.params.id}` },
    { path: '/capture/:id', redirect: (to) => `/report/${to.params.id}` },
    { path: '/map', redirect: '/' },
    // Unknown address (e.g. an older cached app opening a newer link): go home instead of a blank page.
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

createApp(App).use(router).mount('#app')
