<script setup>
// One question form for each disease: #/review is the first disease's, as in links that were sent before there was a second one
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { DISEASES } from '../disease/index.js'
import { FORMS } from './forms.js'
import ReviewView from './ReviewView.vue'
const names = Object.fromEntries(DISEASES.map((d) => [d.code, d.code === 'ALL' ? 'Leukemia' : d.name]))
const route = useRoute()
const code = computed(() => (Object.hasOwn(FORMS, route.params.code) ? route.params.code : 'ALL'))
// The form of another disease says which one it is, also when its file does not
const form = computed(() => (code.value === 'ALL' ? FORMS.ALL : { code: code.value, disease: String(names[code.value] || code.value).toLowerCase(), lead: `The ${String(names[code.value] || code.value).toLowerCase()} pages are a draft.`, ...FORMS[code.value] }))
</script>
<template>
  <nav v-if="Object.keys(FORMS).length > 1" class="container pt-4 d-print-none" aria-label="Questions for each disease"><RouterLink v-for="(f, c) in FORMS" :key="c" class="btn btn-sm me-2" :class="c === code ? 'btn-primary' : 'btn-outline-primary'" :to="c === 'ALL' ? '/review' : `/review/${c}`" active-class="" exact-active-class="" :aria-current="c === code ? 'page' : undefined">{{ names[c] || c }}</RouterLink></nav>
  <ReviewView :key="code" :form="form" />
</template>
