<script setup>
// What a reader has to know about a plan or a course: open points ("Under review"), and notes that stay (a heading of their own)
import { computed, inject } from 'vue'
import { PAGES } from '../index.js'
const props = defineProps({ notes: { type: Array, required: true } })
const { options } = inject(PAGES)
const open = computed(() => props.notes.filter((n) => !n.heading))
const stay = computed(() => props.notes.filter((n) => n.heading))
</script>
<template>
  <div v-if="open.length" class="s-note warn"><strong>Under review.</strong><template v-if="open.length === 1">{{ ' ' + open[0].note }} <a v-if="options.review" :href="options.review(open[0].question)">Question {{ open[0].question }}</a></template><ul v-else class="s-list mt-1"><li v-for="n in open" :key="n.id">{{ n.note }} <a v-if="options.review" :href="options.review(n.question)">Question {{ n.question }}</a></li></ul></div>
  <div v-for="n in stay" :key="n.id" class="s-note" :class="{ warn: n.kind === 'warning' }"><strong>{{ n.heading }}.</strong> {{ n.note }} <a v-if="options.review && n.question" :href="options.review(n.question)">Question {{ n.question }}</a></div>
</template>
