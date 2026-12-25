<script setup>
import { computed, inject } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import DocBlocks from '../components/DocBlocks.vue'
import { PAGES } from '../index.js'
const data = inject('disease-data')
const { options } = inject(PAGES)
const route = useRoute()
const sections = computed(() => data.value.risk?.sections || [])
const current = computed(() => sections.value.find((s) => s.id === route.query.section) || sections.value[0])
const tool = computed(() => options.links.tool?.(data.value.disease.related?.tool?.code))
const blocks = (t) => [{ type: 'table', title: `Table ${t.number}. ${t.title}${t.condition ? ` [${t.condition}]` : ''} (guideline page ${t.page})`, head: t.columns, rows: t.rows.map((cells) => (t.bands && new Set(cells).size === 1 ? { band: cells[0] } : { cells })), notes: t.notes }]
</script>
<template>
  <div class="s-side">
    <nav class="s-dark s-nav" aria-label="Staging and risk"><ul><li v-for="s in sections" :key="s.id"><RouterLink :to="{ query: { ...route.query, section: s.id } }" active-class="" exact-active-class="" :aria-current="s === current ? 'page' : undefined">{{ s.title }}</RouterLink></li></ul>
      <template v-if="tool"><h3>Care tools</h3><ul><li><a :href="tool" target="_blank" rel="noopener">{{ data.disease.related.tool.label }}<span class="visually-hidden"> (ARIA Guide, new tab)</span></a></li></ul></template>
    </nav>
    <div v-if="current">
      <h2>{{ current.title }}</h2><p v-if="current.intro">{{ current.intro }}</p>
      <div v-if="current.important" class="s-note warn"><p v-for="(t, n) in current.important" :key="t" :class="{ 'mb-0': n === current.important.length - 1 }"><strong>{{ t }}</strong></p><p v-for="t in current.ours || []" :key="t" class="mt-2">{{ t }}</p><RouterLink v-if="sections.some((s) => s.id === 'steroids')" :to="{ query: { ...route.query, section: 'steroids' } }">What counts as steroid pre-treatment</RouterLink></div>
      <section v-if="current.lists" class="s-card"><template v-for="l in current.lists" :key="l.title"><h3>{{ l.title }}</h3><ul class="s-list mb-3"><li v-for="i in l.items" :key="i">{{ i }}</li></ul></template><p v-if="!current.text" class="s-small s-muted mb-0">Guideline page {{ current.page }}</p></section>
      <section v-if="current.text" class="s-card"><p v-for="t in current.text" :key="t">{{ t }}</p><p class="s-small s-muted mb-0">Guideline page {{ current.page }}</p></section>
      <section v-for="t in current.tables" :key="t.number" class="s-card"><DocBlocks :blocks="blocks(t)" /></section>
      <p><RouterLink :to="{ name: 'disease-treatment', params: { cancer: route.params.cancer }, query: current.backbone ? { backbone: current.backbone } : {} }">Go to treatment</RouterLink></p>
    </div>
    <p v-else class="s-note">No content yet.</p>
  </div>
  <p v-if="current" class="s-small s-muted mt-3">Source: {{ data.disease.guideline.name }}, version {{ data.disease.guideline.version }} ({{ data.disease.guideline.date }}). {{ data.reviewLine }}</p>
</template>
