<!-- The report check (O-39): level, completeness, consistency warnings and what would add value.
     Shown above Send in the form and on each card in the review queue.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { computed } from 'vue'
import { t } from '../lib/i18n.js'
import Icon from './Icon.vue'

const props = defineProps({ check: Object, compact: Boolean })
const missing = computed(() => props.check.parts.filter((p) => !p.ok).sort((a, b) => b.pts - a.pts))
</script>

<template>
  <section :class="['rc', `rc-${check.level}`, { 'rc-compact': compact }]">
    <div class="rc-head">
      <strong v-if="!compact">{{ t('checkTitle') }}</strong>
      <span :class="['rc-level', check.level]">{{ t(`lvl_${check.level}`) }}</span>
      <span class="rc-score">{{ t('checkComplete') }} {{ check.score }}%</span>
    </div>
    <div class="rc-bar" role="meter" :aria-valuenow="check.score" aria-valuemin="0" aria-valuemax="100" :aria-label="t('checkComplete')">
      <div :style="{ width: `${check.score}%` }"></div>
    </div>
    <ul v-if="check.issues.length" class="rc-issues">
      <li v-for="(x, i) in check.issues" :key="i" :class="x.level">
        <Icon :name="x.level === 'warn' ? 'alert' : 'note'" size="14" />
        <span>{{ t(x.key) }}<small v-if="x.detail"> · {{ x.detail }}</small></span>
      </li>
    </ul>
    <p v-else class="fine rc-ok"><Icon name="check" size="14" />{{ t('checkOk') }}</p>
    <p v-if="missing.length && !compact" class="fine">{{ t('checkMissing') }} {{ missing.slice(0, 5).map((p) => t(p.key)).join(', ') }}</p>
    <p v-if="check.warnings && !compact" class="fine">{{ t('checkHint') }}</p>
  </section>
</template>

<style scoped>
.rc { border: 1px solid var(--line); border-radius: 10px; padding: 10px 12px; margin: 12px 0; font-size: var(--fs-sm); }
.rc-compact { margin: 8px 0; padding: 8px 10px; }
.rc-head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.rc-score { margin-left: auto; color: var(--muted); }
.rc-level { padding: 1px 8px; border-radius: 10px; font-size: var(--fs-xs); font-weight: 700; background: var(--panel); }
.rc-level.pro { background: var(--accent); color: var(--accent-text); }
.rc-level.good { border: 1px solid var(--accent); }
.rc-bar { height: 6px; border-radius: 3px; background: var(--panel); margin: 8px 0 6px; overflow: hidden; }
.rc-bar div { height: 100%; background: var(--accent); }
.rc-issues { list-style: none; padding: 0; margin: 6px 0; display: flex; flex-direction: column; gap: 4px; }
.rc-issues li { display: flex; gap: 6px; align-items: flex-start; }
.rc-issues li.warn { color: var(--danger); }
.rc-issues small { color: var(--muted); }
.rc-ok { display: flex; gap: 6px; align-items: center; }
</style>
