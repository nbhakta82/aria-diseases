<script setup>
// What a reader has to know about a plan or a course: open points ("Under review"), and notes that stay (a heading of their own)
import { computed, inject } from 'vue'
import { PAGES } from '../index.js'
import RichText from './RichText.vue'
const props = defineProps({ notes: { type: Array, required: true } })
const { options } = inject(PAGES)
const data = inject('disease-data')
const link = (number) => options.review(number, data.value.disease.code)
const open = computed(() => props.notes.filter((n) => !n.heading))
// Many points would push the treatment off the screen: each then shows its subject and opens on a click. On paper all are written out
const folded = computed(() => open.value.length > 2 && open.value.every((n) => n.title))
const stay = computed(() => props.notes.filter((n) => n.heading))
</script>
<template>
  <div v-if="open.length" class="s-note warn"><strong>Under review.</strong><template v-if="open.length === 1">{{ ' ' }}<RichText :text="open[0].note" /> <a v-if="options.review" :href="link(open[0].question)">Question {{ open[0].question }}</a></template><template v-else-if="folded"> The guideline contradicts itself or leaves something open here. Read each point before you use these pages:<div class="points d-print-none"><details v-for="n in open" :key="n.id"><summary>{{ n.title }}</summary><p class="mb-1"><RichText :text="n.note" /> <a v-if="options.review" :href="link(n.question)">Question {{ n.question }}</a></p></details></div><ul class="s-list mt-1 d-none d-print-block"><li v-for="n in open" :key="n.id"><RichText :text="n.note" /></li></ul></template><ul v-else class="s-list mt-1"><li v-for="n in open" :key="n.id"><RichText :text="n.note" /> <a v-if="options.review" :href="link(n.question)">Question {{ n.question }}</a></li></ul></div>
  <div v-for="n in stay" :key="n.id" class="s-note" :class="{ warn: n.kind === 'warning' }"><strong>{{ n.heading }}.</strong> <RichText :text="n.note" /> <a v-if="options.review && n.question" :href="link(n.question)">Question {{ n.question }}</a></div>
</template>
<style scoped>
.points { margin-top: .5rem; } .points summary { padding: .15rem 0; font-weight: 600; }
</style>
