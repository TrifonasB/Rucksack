<!-- One Export button for a report's downloads (O-38): the user picks the format from a short menu.
     `png` is a function that saves the profile image, given where a profile is on screen.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import Icon from './Icon.vue'
import { t } from '../lib/i18n.js'
import { downloadFile, exportObservation } from '../lib/report.js'
import { toCaamlXml } from '../lib/caaml.js'

// up: open above the button, left-aligned (for a button at the bottom of a sheet)
// iconOnly: the download icon alone, as the report page's main button
const props = defineProps({ o: Object, png: Function, pdf: Function, up: Boolean, iconOnly: Boolean })
const open = ref(false)
const box = ref(null)

const base = () => `rucksack-${props.o.observed_at.slice(0, 10)}-${props.o.id.slice(0, 8)}`
const formats = () => [
  props.pdf && { key: 'pdf', run: props.pdf },
  { key: 'json', run: () => downloadFile(`${base()}.json`, JSON.stringify(exportObservation(props.o), null, 2), 'application/json') },
  props.o.pit && { key: 'caaml', run: () => downloadFile(`${base()}.caaml`, toCaamlXml(props.o), 'application/xml') },
  props.png && { key: 'png', run: props.png },
].filter(Boolean)

function pick(f) { open.value = false; f.run() }
function outside(e) { if (box.value && !box.value.contains(e.target)) open.value = false }
watch(open, (v) => (v ? document.addEventListener('pointerdown', outside) : document.removeEventListener('pointerdown', outside)))
onBeforeUnmount(() => document.removeEventListener('pointerdown', outside))
</script>

<template>
  <div ref="box" class="exp">
    <button type="button" :class="['btn-sm', { primary: iconOnly }]" :aria-expanded="open" :title="t('exportBtn')" :aria-label="t('exportBtn')"
      @click="open = !open"><Icon name="download" size="16" /><template v-if="!iconOnly">{{ t('exportBtn') }}</template></button>
    <ul v-if="open" :class="['exp-menu', { up }]" role="menu">
      <li v-for="f in formats()" :key="f.key"><button type="button" role="menuitem" @click="pick(f)">{{ t(`exp_${f.key}`) }}</button></li>
    </ul>
  </div>
</template>

<style scoped>
.exp { position: relative; display: inline-block; }
.exp-menu { position: absolute; z-index: 20; right: 0; top: calc(100% + 4px); margin: 0; padding: 4px; list-style: none; min-width: 200px;
  background: var(--bg); border: 1px solid var(--line); border-radius: 10px; box-shadow: 0 4px 14px rgba(0, 0, 0, .25); }
.exp-menu.up { top: auto; bottom: calc(100% + 4px); right: auto; left: 0; }
.exp-menu button { width: 100%; text-align: left; border: 0; background: transparent; color: var(--text); padding: 9px 10px;
  border-radius: 7px; font: inherit; font-size: var(--fs-sm); cursor: pointer; }
.exp-menu button:hover { background: var(--panel); }
</style>
