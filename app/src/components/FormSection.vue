<!-- A collapsible card for one part of a report: icon, title, a short summary of what's filled in, chevron.
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import { ref } from 'vue'
import Icon from './Icon.vue'

const props = defineProps({ title: String, icon: String, summary: String, open: { type: Boolean, default: true } })
const isOpen = ref(props.open)
</script>

<template>
  <section :class="['fsec', { open: isOpen }]">
    <button type="button" class="fsec-head" :aria-expanded="isOpen" @click="isOpen = !isOpen">
      <Icon v-if="icon" :name="icon" size="18" class="fsec-icon" />
      <span class="fsec-title">{{ title }}</span>
      <span v-if="summary" class="fsec-sum">{{ summary }}</span>
      <Icon name="chevron" size="16" class="fsec-chev" />
    </button>
    <div v-show="isOpen" class="fsec-body"><slot /></div>
  </section>
</template>
