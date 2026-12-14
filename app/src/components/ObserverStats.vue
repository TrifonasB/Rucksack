<!-- An observer's points and badges (O-40): on the public profile and on the account page.
     Earned badges in colour; the others faded, with what earns them.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { BADGES } from '../lib/badges.js'
import { t } from '../lib/i18n.js'
import Icon from './Icon.vue'

const props = defineProps({ stats: Object, showLocked: { type: Boolean, default: true } })
const earned = computed(() => new Set(props.stats?.badges || []))
const shown = computed(() => BADGES.filter((b) => props.showLocked || earned.value.has(b.key)))
</script>

<template>
  <div class="os">
    <div class="os-nums">
      <div><b>{{ stats.points }}</b><span>{{ t('points') }}</span></div>
      <div><b>{{ stats.reports }}</b><span>{{ t('reportsCount') }}</span></div>
      <div><b>{{ stats.pits }}</b><span>{{ t('pitsCount') }}</span></div>
      <div><b>{{ stats.full_reports }}</b><span>{{ t('fullCount') }}</span></div>
    </div>
    <ul class="os-badges">
      <li v-for="b in shown" :key="b.key" :class="{ on: earned.has(b.key) }" :title="t(`bd_${b.key}_how`)">
        <span class="os-icon"><Icon :name="b.icon" size="20" /></span>
        <span class="os-text"><strong>{{ t(`bd_${b.key}`) }}</strong><small>{{ t(`bd_${b.key}_how`) }}</small></span>
      </li>
    </ul>
    <p v-if="!showLocked && !shown.length" class="fine">{{ t('noBadgesYet') }}</p>
    <p class="fine">{{ t('pointsRule') }}</p>
  </div>
</template>

<style scoped>
.os-nums { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; text-align: center; margin-bottom: 12px; }
.os-nums div { display: flex; flex-direction: column; background: var(--panel); border-radius: 10px; padding: 8px 4px; }
.os-nums b { font-size: var(--fs-lg); }
.os-nums span { font-size: var(--fs-xs); color: var(--muted); }
.os-badges { list-style: none; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 8px; }
.os-badges li { display: flex; gap: 10px; align-items: center; padding: 8px; border: 1px solid var(--line); border-radius: 10px; opacity: .45; }
.os-badges li.on { opacity: 1; border-color: var(--accent); }
.os-icon { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 50%; background: var(--panel); flex: none; }
.os-badges li.on .os-icon { background: var(--accent); color: var(--accent-text); }
.os-text { display: flex; flex-direction: column; min-width: 0; }
.os-text small { color: var(--muted); font-size: var(--fs-xs); }
</style>
