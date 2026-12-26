<script setup>
// A plan that is no longer to be used still opens by its ID, and says so before anything else
import { RouterLink, useRoute } from 'vue-router'
defineProps({ plan: { type: Object, required: true } })
const route = useRoute()
</script>
<template>
  <div v-if="plan.retired" class="s-note warn"><strong>Not to be used.</strong> {{ plan.retired.note }} See <RouterLink :to="{ name: 'disease-treatment', params: { cancer: route.params.cancer, id: plan.retired.instead } }">{{ plan.retired.instead }}</RouterLink>.</div>
</template>
