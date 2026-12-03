<!-- A published observation on its own page, for direct links (#/obs/:id). In the app it opens as a
     sheet over the map or the review list instead (ObservationDetail).
     Copyright (C) 2026 the Rucksack contributors. AGPL-3.0-or-later, see LICENSE. -->
<script setup>
import ObservationDetail from '../components/ObservationDetail.vue'

defineProps({ id: String })
</script>

<template>
  <div class="acct">
    <ObservationDetail :id="id" show-map />
  </div>
</template>
