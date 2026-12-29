<!-- Time and place of a report (O-43): one box above both reports, the same in Simple and Expert
     mode. Closed it is one line (when · place · elevation · slope · aspect); open, the map and the
     details. Everything is filled in automatically (time = now, position = GPS, region from the range
     outlines, elevation / slope / aspect from the elevation model) and can be corrected: the
     position on the map, the rest under "Edit". The region follows the position. The place name
     is the report's, whichever tab is open (draft.siteName).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import LocationMap from './LocationMap.vue'
import { gpsTracker, onLocationAllowed, phoneKind } from '../lib/gps.js'
import Icon from './Icon.vue'
import { inRange, loadRanges, rangeName } from '../lib/ranges.js'
import { aspectName } from '../lib/terrain.js'
import { lang, t } from '../lib/i18n.js'

const props = defineProps({ draft: Object, readonly: Boolean, autoState: String })
const emit = defineEmits(['moved'])
const d = props.draft
const editing = ref(false)
const open = ref(false) // closed by default: the report's own fields start right below

// GPS runs here, not in the map, so it works while the box is closed; its state shows on the line
const gps = gpsTracker(d, () => emit('moved'))
const wantsGps = () => !props.readonly && (!d.location || d.location.source === 'gps')
onMounted(() => { if (wantsGps()) gps.start() })
// Allowed in the settings while the report is open: start again by itself
onLocationAllowed(() => { if (wantsGps()) gps.start() })
onBeforeUnmount(() => gps.stop())
watch(() => props.readonly, (r) => { if (r) gps.stop() })

const value = (k) => d.override[k] ?? d.auto[k] ?? null
const isOverride = (k) => d.override[k] != null

const observedLocal = computed({
  get: () => {
    const x = new Date(d.observedAt)
    return new Date(x.getTime() - x.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
  },
  set: (v) => { if (v) d.observedAt = new Date(v).toISOString() },
})
const whenText = computed(() => new Date(d.observedAt).toLocaleString(lang.value === 'en' ? 'en-GB' : 'el-GR',
  { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }))
// The closed line's date: dd/mm/yy HH:mm, 24 hours, the same in both languages
const shortWhen = computed(() => {
  const x = new Date(d.observedAt), p = (n) => String(n).padStart(2, '0')
  return `${p(x.getDate())}/${p(x.getMonth() + 1)}/${p(x.getFullYear() % 100)} ${p(x.getHours())}:${p(x.getMinutes())}`
})

// The region is never stored: it is read from the position, as the map and the reports do (O-27)
const ranges = ref(null)
loadRanges().then((fc) => { ranges.value = fc.features }).catch(() => { ranges.value = [] })
const region = computed(() => {
  if (!d.location || !ranges.value) return null
  const f = ranges.value.find((r) => inRange(r, d.location.lat, d.location.lon))
  return f ? rangeName(f, lang.value) : t('outsideRanges')
})

function setOverride(k, ev) {
  const v = ev.target.value
  d.override[k] = v === '' ? null : Number(v)
}
function resetAuto() { for (const k of ['elevation_m', 'slope_deg', 'aspect_deg']) d.override[k] = null }

const anyOverride = computed(() => ['elevation_m', 'slope_deg', 'aspect_deg'].some(isOverride))
watch(() => props.readonly, (r) => { if (r) editing.value = false })
</script>

<template>
  <section :class="['meta-box', { open }]" :aria-label="t('timePlace')">
    <!-- Closed: one short line with everything; tap to open the map, the details and Edit -->
    <button type="button" class="meta-head" :aria-expanded="open" @click="open = !open">
      <!-- Range · elevation · slope · aspect · dd/mm/yy HH:mm (24 h) -->
      <span class="meta-line">
        <span v-if="!draft.location" :class="{ 'meta-warn': gps.state.value === 'denied' || gps.state.value === 'error' }">{{
          gps.state.value === 'denied' ? t('gpsDenied') : gps.state.value === 'error' ? t('gpsError') : t('locating') }}</span>
        <template v-else>
          <b>{{ region ?? '…' }}</b>
          <span :class="{ edited: isOverride('elevation_m') }">{{ value('elevation_m') != null ? `${value('elevation_m')} m` : '…' }}</span>
          <span :class="{ edited: isOverride('slope_deg') }">{{ value('slope_deg') != null ? `${value('slope_deg')}°` : '…' }}</span>
          <span :class="{ edited: isOverride('aspect_deg') }">{{ aspectName(value('aspect_deg')) }}</span>
        </template>
        <span>{{ shortWhen }}</span>
      </span>
      <Icon name="chevron" size="18" class="meta-chev" />
    </button>

    <!-- The map stays mounted while closed, only hidden -->
    <div v-show="open" class="meta-body">
    <!-- Location blocked: the browser cannot ask again, so say where to allow it, then try again -->
    <div v-if="!readonly && !draft.location && gps.state.value === 'denied'" class="gps-help">
      <p><b>{{ t('gpsHelpTitle') }}</b></p>
      <ol><li v-for="(s, k) in t(`gpsHelp_${phoneKind()}`)" :key="k">{{ s }}</li></ol>
      <p v-if="gps.why.value" class="gps-why">{{ gps.why.value }}</p>
      <button type="button" class="btn-sm primary" @click="gps.start()"><Icon name="target" size="16" />{{ t('gpsRetry') }}</button>
    </div>
    <!-- No GPS for another reason (no signal, timed out): what the phone said, and try again -->
    <div v-else-if="!readonly && !draft.location && gps.state.value === 'error'" class="gps-help">
      <p v-if="gps.why.value" class="gps-why">{{ gps.why.value }}</p>
      <button type="button" class="btn-sm primary" @click="gps.start()"><Icon name="target" size="16" />{{ t('gpsRetry') }}</button>
    </div>
    <LocationMap :draft="draft" :readonly="readonly" :gps="gps" @moved="emit('moved')" />

    <dl class="meta-grid">
      <div class="meta-wide"><dt><Icon name="clock" size="14" />{{ t('when') }}</dt><dd>{{ whenText }}</dd></div>
      <div class="meta-wide"><dt><Icon name="pin" size="14" />{{ t('region') }}</dt><dd>{{ region ?? '…' }}</dd></div>
      <div><dt>{{ t('elevShort') }}</dt>
        <dd :class="{ edited: isOverride('elevation_m') }">{{ value('elevation_m') != null ? `${value('elevation_m')} m` : '…' }}</dd></div>
      <div><dt>{{ t('slopeShort') }}</dt>
        <dd :class="{ edited: isOverride('slope_deg') }">{{ value('slope_deg') != null ? `${value('slope_deg')}°` : '…' }}</dd></div>
      <div><dt>{{ t('aspectShort') }}</dt>
        <dd :class="{ edited: isOverride('aspect_deg') }">{{ d.location ? aspectName(value('aspect_deg')) : '…' }}</dd></div>
      <div v-if="draft.siteName" class="meta-wide"><dt><Icon name="tag" size="14" />{{ t('placeLabel') }}</dt><dd>{{ draft.siteName }}</dd></div>
    </dl>
    <p v-if="autoState === 'failed'" class="fine">{{ t('autoFailed') }}</p>

    <button v-if="!readonly" type="button" class="btn-sm meta-edit" :aria-expanded="editing" @click="editing = !editing">
      <Icon :name="editing ? 'close' : 'edit'" size="16" />{{ editing ? t('metaDone') : t('metaEdit') }}</button>

    <div v-if="editing" class="meta-form">
      <label class="r-field"><span>{{ t('when') }}</span>
        <input class="r-input" type="datetime-local" v-model="observedLocal" /></label>
      <label class="r-field"><span>{{ t('siteName') }}</span>
        <input class="r-input" type="text" maxlength="80" :placeholder="t('siteNameHint')" :value="draft.siteName ?? ''"
          @change="draft.siteName = $event.target.value.trim() || null" /></label>
      <div class="r-row r-row-3">
        <label class="r-field"><span>{{ t('elevation') }}</span>
          <input class="r-input" type="number" inputmode="numeric" :placeholder="draft.auto.elevation_m ?? ''"
            :value="draft.override.elevation_m ?? ''" @change="setOverride('elevation_m', $event)" /></label>
        <label class="r-field"><span>{{ t('slope') }}</span>
          <input class="r-input" type="number" inputmode="numeric" min="0" max="90" :placeholder="draft.auto.slope_deg ?? ''"
            :value="draft.override.slope_deg ?? ''" @change="setOverride('slope_deg', $event)" /></label>
        <label class="r-field"><span>{{ t('aspectShort') }} (°)</span>
          <input class="r-input" type="number" inputmode="numeric" min="0" max="359" :placeholder="draft.auto.aspect_deg ?? ''"
            :value="draft.override.aspect_deg ?? ''" @change="setOverride('aspect_deg', $event)" /></label>
      </div>
      <p class="fine">{{ t('metaAutoNote') }}</p>
      <button v-if="anyOverride" type="button" class="btn-sm" @click="resetAuto"><Icon name="target" size="16" />{{ t('metaReset') }}</button>
      <label class="consent-row acct-row r-check"><input type="checkbox" class="tick" v-model="draft.blur" />
        <span class="acct-row-text">{{ t('blur') }}</span></label>
    </div>
    </div>
  </section>
</template>
