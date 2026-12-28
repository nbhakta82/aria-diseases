<script setup>
// Pre-evaluations: ARIA's dark menu with tabs. Surgery and radiotherapy: ARIA's accordion. The open part stands in the address.
import { computed, inject } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import DocBlocks from '../components/DocBlocks.vue'
import { preEvaluationPages, radiotherapyPages, surgeryPages } from '../engine/blocks.js'
const props = defineProps({ view: { type: String, required: true } })
const data = inject('disease-data')
const route = useRoute()
const router = useRouter()
const titles = { 'pre-evaluations': 'Pre-evaluations', surgery: 'Surgery', radiotherapy: 'Radiotherapy' }
const pages = computed(() => {
  if (props.view === 'pre-evaluations') return preEvaluationPages(data.value.preEvaluations)
  return (props.view === 'surgery' ? surgeryPages(data.value.surgery) : radiotherapyPages(data.value.radiotherapy)).map((p) => ({ title: p.title, parts: [{ title: '', blocks: p.blocks }] }))
})
// The address can be typed or cut off: only whole numbers that exist count
const number = (value, count) => Math.min(Math.max(Math.trunc(Number(value)) || 0, 0), count)
const open = computed(() => number(route.query.section, pages.value.length)) // 0: every part of the accordion is closed, as in ARIA
const page = computed(() => pages.value[Math.max(open.value, 1) - 1])
const tab = computed(() => Math.max(number(route.query.tab, page.value?.parts.length || 1), 1) - 1)
const toggle = (n) => router.replace({ query: { ...route.query, section: open.value === n ? undefined : n } })
</script>
<template>
  <p v-if="!pages.length" class="s-note">No content yet.</p>
  <div v-else-if="view === 'pre-evaluations'" class="s-side">
    <nav class="s-dark s-nav" :aria-label="titles[view]"><ul><li v-for="(p, n) in pages" :key="p.title"><RouterLink :to="{ query: { section: n + 1 } }" active-class="" exact-active-class="" :aria-current="p === page ? 'page' : undefined">{{ p.title }}</RouterLink></li></ul></nav>
    <div><h2>{{ page.title }}</h2>
      <nav v-if="page.parts.length > 1" class="s-tabs" :aria-label="page.title"><RouterLink v-for="(part, n) in page.parts" :key="n" :to="{ query: { ...route.query, tab: n + 1 } }" class="s-tab" active-class="" exact-active-class="" :aria-current="n === tab ? 'true' : undefined">{{ part.title }}</RouterLink></nav>
      <section class="s-card"><DocBlocks :blocks="page.parts[tab].blocks" :level="3" /></section>
      <p class="s-small s-muted mt-3">Source: {{ data.disease.guideline.name }}, version {{ data.disease.guideline.version }} ({{ data.disease.guideline.date }}). {{ data.reviewLine }}</p>
    </div>
  </div>
  <div v-else class="accordion-page"><h2>{{ titles[view] }}</h2>
    <section v-for="(p, n) in pages" :key="p.title" class="s-fold"><h3><button type="button" :id="`fold-${n}`" :aria-expanded="open === n + 1" :aria-controls="`part-${n}`" @click="toggle(n + 1)">{{ p.title }}<i class="fas" :class="open === n + 1 ? 'fa-minus' : 'fa-plus'" aria-hidden="true"></i></button></h3>
      <div v-show="open === n + 1" :id="`part-${n}`" class="s-fold-body" role="region" :aria-labelledby="`fold-${n}`"><DocBlocks :blocks="p.parts[0].blocks" :level="4" /></div></section>
    <p class="s-small s-muted mt-3">Source: {{ data.disease.guideline.name }}, version {{ data.disease.guideline.version }} ({{ data.disease.guideline.date }}). {{ data.reviewLine }}</p>
  </div>
</template>
<style scoped>
/* The tabs of one topic stay in one line; where they do not fit, the line scrolls */
@media (max-width: 991.98px) { .s-tabs { flex-wrap: nowrap; overflow-x: auto; } .s-tabs .s-tab { flex: none; } }
</style>
