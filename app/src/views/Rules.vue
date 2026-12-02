<!-- Rules of thumb (D-40, O-32): practitioners' field rules in plain words, with their basis and source.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { FIELD_RULES } from '../lib/fieldRules.js'
import { lang, t } from '../lib/i18n.js'
import Icon from '../components/Icon.vue'

const L = () => (lang.value === 'en' ? 1 : 0)
</script>

<template>
  <div class="acct">
    <h1 class="page-title">{{ t('rulesTitle') }}</h1>
    <p class="r-note"><Icon name="alert" size="16" />{{ t('rulesIntro') }}</p>

    <section v-for="r in FIELD_RULES" :key="r.id" class="acct-card rule">
      <div class="rule-head">
        <span class="kind kind-cond"><Icon :name="r.icon" size="18" /></span>
        <strong>{{ r.title[L()] }}</strong>
      </div>
      <p class="rule-text">{{ r.text[L()] }}</p>
      <p :class="['rule-basis', r.basis]">
        <Icon :name="r.basis === 'science' ? 'check' : 'clock'" size="14" />
        <span><b>{{ t(r.basis === 'science' ? 'basisScience' : 'basisField') }}.</b>&#32;<i class="rule-dev">{{ t('inModelDev') }}:</i> {{ r.model[L()] }}</span>
      </p>
      <p class="fine">{{ t('sourceLabel') }}: {{ r.source.replace('ASG', 'Avalanche Safety in Greece') }}<template v-if="r.refs"> · {{ r.refs }}</template></p>
    </section>

    <p class="fine acct-note">{{ t('rulesFoot') }}</p>
  </div>
</template>
