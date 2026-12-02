<!-- A published observation in full ("more" from a map pin, O-20).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, onMounted, ref } from 'vue'
import LocationMap from '../components/LocationMap.vue'
import MediaGallery from '../components/MediaGallery.vue'
import { supabase } from '../lib/supabase.js'
import { aspectName } from '../lib/terrain.js'
import { lang, t } from '../lib/i18n.js'

const props = defineProps({ id: String })
const o = ref(null)
const error = ref(null)

onMounted(async () => {
  const { data, error: e } = await supabase.from('published_observations').select('*').eq('id', props.id).maybeSingle()
  if (e) error.value = e.message
  else o.value = data
})

const mapDraft = computed(() => o.value && ({
  location: { lat: Number(o.value.lat), lon: Number(o.value.lon), source: 'map', accuracy: null },
  auto: { elevation_m: o.value.elevation_m }, override: {},
}))
const layers = computed(() => o.value?.pit?.snowProfileResults?.stratProfile?.layers || [])
const tests = computed(() => o.value?.pit?.snowProfileResults?.stbTests || [])
const temps = computed(() => o.value?.pit?.snowProfileResults?.tempProfile?.obs || [])

function when(iso) {
  return new Date(iso).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
    { day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}
</script>

<template>
  <div v-if="error" class="status err">{{ error }}</div>
  <template v-if="o">
    <h1>{{ o.kind === 'pit' ? t('pitTests') : t('conditions') }}</h1>
    <p class="meta">
      <strong>{{ o.nickname || t('noNickname') }}</strong>
      <span v-if="o.verified_observer" class="badge sent"> ✓ {{ t('verifiedObserver') }}</span><br>
      {{ when(o.observed_at) }} · {{ o.elevation_m ?? '–' }} m · {{ o.slope_deg ?? '–' }}° · {{ aspectName(o.aspect_deg) }}
    </p>
    <LocationMap :draft="mapDraft" readonly />

    <ul>
      <li v-if="o.signs?.length">{{ t('signs') }}: {{ o.signs.map(t).join(', ') }}</li>
      <li v-if="o.new_snow_cm != null">{{ t('newSnow') }}: {{ o.new_snow_cm }}</li>
      <li v-if="o.surface?.length">{{ t('surface') }}: {{ o.surface.map(t).join(', ') }}</li>
      <li v-if="o.wind_transport != null">{{ t('windTransport') }}: {{ o.wind_transport ? t('yes') : t('no') }}</li>
      <li v-if="o.weather">{{ t('weather') }}:
        {{ [o.weather.sky, o.weather.precip, o.weather.precipIntensity, o.weather.wind].filter(Boolean).map(t).join(', ') }}
        <template v-if="o.weather.windDir"> · {{ o.weather.windDir }}</template>
        <template v-if="o.weather.airTemp != null"> · {{ o.weather.airTemp }} °C</template>
      </li>
      <li v-if="o.penetration">{{ t('penetration') }}:
        <template v-if="o.penetration.foot_cm != null">{{ t('foot') }} {{ o.penetration.foot_cm }}</template>
        <template v-if="o.penetration.ski_cm != null"> · {{ t('ski') }} {{ o.penetration.ski_cm }}</template>
      </li>
    </ul>

    <template v-if="o.avalanches?.length">
      <h2>{{ t('avalanchesSeen') }}</h2>
      <ul>
        <li v-for="(a, i) in o.avalanches" :key="i">
          {{ a.count ?? 1 }}× · {{ t('size') }} {{ a.size ?? '?' }} · {{ a.type ? t(a.type) : '' }}
          · {{ a.trigger ? t(a.trigger) : '' }} · {{ a.aspect ?? '' }} · {{ a.elevation ? a.elevation + ' m' : '' }}
        </li>
      </ul>
    </template>

    <template v-if="o.pit">
      <h2>{{ t('layers') }}</h2>
      <p v-if="o.total_depth_cm" class="hint">{{ t('hs') }}: {{ o.total_depth_cm }}</p>
      <table class="pit-table">
        <tbody>
          <tr v-for="(l, i) in layers" :key="i">
            <td>{{ l.depthTop }}–{{ l.depthTop + l.thickness }} cm</td>
            <td><strong>{{ l.hardness ?? '' }}</strong></td>
            <td>{{ l.grainFormPrimary ?? '' }}{{ l.grainSize ? ` ${l.grainSize.avg} mm` : '' }}</td>
            <td>{{ (l.rucksackMarks || []).map((m) => t(`m_${m}`)).join(', ') }}</td>
          </tr>
        </tbody>
      </table>
      <h2 v-if="tests.length">{{ t('tests') }}</h2>
      <p v-for="(x, i) in tests" :key="i" class="test-label">{{ x.notation }}</p>
      <template v-if="temps.length">
        <h2>{{ t('temps') }}</h2>
        <p class="hint">{{ temps.map((x) => `${x.depth} cm: ${x.snowTemp} °C`).join(' · ') }}</p>
      </template>
    </template>

    <MediaGallery v-if="o.media_count" :observation-id="o.id" :expected="o.media_count" />
    <p v-if="o.notes" style="white-space:pre-wrap">{{ o.notes }}</p>
    <p class="hint">{{ t('unverified') }}</p>
  </template>
</template>
