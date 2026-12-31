<!-- The map's legend (author, 2026-12-31: "add a dynamic legend on the map to describe the active colors /
     filters"): one section per thing drawn now (the snow, the danger, avalanche terrain, slope classes,
     the terrain filter, reports, the points of interest in view), so it changes with the switches and
     the view. Folds to a small button; the choice is remembered on this phone.
     sections: [{ key, title, items: [{ color, shape: 'box' | 'dot' | 'square' | 'ring' | 'line' | 'dash' | 'lift' | 'img', src, label }], note }]
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { ref, watch } from 'vue'
import { t } from '../lib/i18n.js'
import Icon from './Icon.vue'

defineProps({ sections: Array })
const stored = (() => { try { return localStorage.getItem('legendOpen') } catch { return null } })()
const open = ref(stored !== '0')
watch(open, (v) => { try { localStorage.setItem('legendOpen', v ? '1' : '0') } catch { /* private mode */ } })
</script>

<template>
  <div v-if="sections.length" :class="['map-legend', { open }]">
    <button type="button" class="ml-head" :aria-expanded="open" @click="open = !open">
      <Icon name="info" size="15" /><span>{{ t('legend') }}</span><Icon :name="open ? 'more' : 'chevronUp'" size="14" />
    </button>
    <div v-if="open" class="ml-body">
      <section v-for="s in sections" :key="s.key">
        <h3>{{ s.title }}</h3>
        <ul>
          <li v-for="(it, i) in s.items" :key="i">
            <img v-if="it.shape === 'img'" :src="it.src" alt="" class="ml-img">
            <i v-else :class="['ml-sw', it.shape || 'box']" :style="{ background: it.color, color: it.color }"></i>
            <span>{{ it.label }}</span>
          </li>
        </ul>
        <p v-if="s.note" class="ml-note">{{ s.note }}</p>
      </section>
    </div>
  </div>
</template>

<style>
.map-legend { position: absolute; z-index: 1000; left: 10px; bottom: calc(max(18px, env(safe-area-inset-bottom)) + 112px);
  max-width: min(210px, calc(50vw - 20px)); background: rgba(11, 29, 46, .9); border: 1px solid var(--line); border-radius: 10px;
  color: var(--text); font-size: var(--fs-xs); box-shadow: 0 2px 10px rgba(0, 0, 0, .35); }
.ml-head { display: flex; align-items: center; gap: 6px; width: 100%; padding: 6px 9px; background: none; border: 0; color: inherit;
  font: inherit; font-weight: 600; cursor: pointer; }
.ml-head span { flex: 1; text-align: left; }
.ml-body { max-height: 42vh; max-height: 42dvh; overflow: auto; padding: 0 9px 8px; }
.ml-body section + section { margin-top: 8px; padding-top: 6px; border-top: 1px solid var(--line); }
.ml-body h3 { margin: 0 0 4px; font-size: var(--fs-xs); font-weight: 600; color: var(--muted, #9fadb8); }
.ml-body ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 3px; }
.ml-body li { display: flex; align-items: center; gap: 6px; line-height: 1.25; }
.ml-sw { flex: none; width: 14px; height: 10px; border-radius: 2px; box-shadow: inset 0 0 0 1px rgba(255,255,255,.25); }
.ml-sw.dot { width: 11px; height: 11px; border-radius: 50%; border: 2px solid #0b1d2e; box-shadow: 0 0 0 1px rgba(255,255,255,.8); }
.ml-sw.square { width: 11px; height: 11px; border-radius: 2px; border: 2px solid #0b1d2e; box-shadow: 0 0 0 1px rgba(255,255,255,.8); }
.ml-sw.ring { width: 12px; height: 12px; border-radius: 50%; background: rgba(255, 204, 51, .1) !important; border: 1px solid #ffcc33; box-shadow: none; }
.ml-sw.line, .ml-sw.lift { height: 4px; border-radius: 2px; box-shadow: 0 0 0 1.5px rgba(255,255,255,.8); }
.ml-sw.dash { height: 0; border-radius: 0; background: rgba(255,255,255,.8) !important; border-top: 4px dashed currentColor;
  box-shadow: 0 0 0 1.5px rgba(255,255,255,.8); }
.ml-sw.lift { height: 2px; box-shadow: 0 0 0 2px #f2f5f7; }
.ml-img { flex: none; width: 16px; height: 16px; }
.ml-note { margin: 4px 0 0; color: var(--muted, #9fadb8); font-size: var(--fs-2xs, 11px); line-height: 1.3; }
</style>
