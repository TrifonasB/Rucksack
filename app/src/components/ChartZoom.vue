<!-- Tap a chart to see it full screen (author, 2026-12-31). The slot is drawn again in an overlay, as wide
     as the screen allows; on a phone held upright it is turned sideways, so the chart gets the long side.
     The slot gets { full }: a chart can draw a wider version or extra labels when full screen.
     Closes with the button, a tap outside or Escape.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { lang } from '../lib/i18n.js'
import Icon from './Icon.vue'

defineProps({ title: String, off: Boolean }) // off: just the slot (a chart already full screen)
const open = ref(false)
const upright = ref(false)
const fit = () => { upright.value = window.innerHeight > window.innerWidth }
const key = (e) => { if (e.key === 'Escape') open.value = false }
watch(open, (on) => {
  if (on) { fit(); window.addEventListener('resize', fit); window.addEventListener('keydown', key) }
  else { window.removeEventListener('resize', fit); window.removeEventListener('keydown', key) }
  document.documentElement.style.overflow = on ? 'hidden' : ''
})
onBeforeUnmount(() => { if (open.value) open.value = false })
const label = () => (lang.value === 'en' ? 'Full screen' : 'Πλήρης οθόνη')
</script>

<template>
  <slot v-if="off" :full="false" />
  <div v-else class="cz" role="button" tabindex="0" :aria-label="label()" @click="open = true" @keydown.enter="open = true">
    <slot :full="false" />
    <span class="cz-hint" aria-hidden="true"><Icon name="expand" size="14" /></span>
  </div>
  <Teleport v-if="!off" to="body">
    <div v-if="open" class="cz-back" @click.self="open = false">
      <div :class="['cz-full', { upright }]">
        <div class="cz-bar">
          <b>{{ title }}</b>
          <button type="button" class="icon-btn" :aria-label="lang === 'en' ? 'Close' : 'Κλείσιμο'" @click="open = false"><Icon name="close" /></button>
        </div>
        <div class="cz-body"><slot :full="true" /></div>
      </div>
    </div>
  </Teleport>
</template>

<style>
.cz { position: relative; cursor: zoom-in; }
.cz > svg { display: block; width: 100%; height: auto; }
.cz-hint { position: absolute; top: 2px; right: 2px; display: flex; padding: 4px; border-radius: 6px; background: rgba(15, 40, 64, .7); color: var(--text); pointer-events: none; }
.cz-back { position: fixed; inset: 0; z-index: 3000; background: rgba(5, 15, 25, .92); }
.cz-full { position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); width: calc(100vw - 16px); max-width: 1200px;
  max-height: calc(100vh - 16px); overflow: auto; background: var(--bg); border-radius: 12px; padding: 8px 12px 12px; }
/* A phone held upright: the chart turned a quarter, to use the long side */
.cz-full.upright { width: calc(100vh - 16px); max-width: none; max-height: calc(100vw - 16px); transform: translate(-50%, -50%) rotate(90deg); }
.cz-bar { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.cz-body svg { display: block; width: 100%; height: auto; max-height: calc(100vh - 90px); }
.cz-full.upright .cz-body svg { max-height: calc(100vw - 90px); }
</style>
