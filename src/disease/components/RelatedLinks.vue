<script setup>
import { computed, inject } from 'vue'
import { PAGES } from '../index.js'
const props = defineProps({ links: { type: Array, required: true }, survivorship: { type: String, default: null } })
const { options } = inject(PAGES)
const shown = computed(() => props.links.map((l) => ({ ...l, href: options.links[l.kind]?.(l.item) })).filter((l) => l.href))
</script>
<template>
  <section v-if="shown.length || survivorship" class="s-card"><h3>Related in the ARIA Guide</h3><ul class="s-list"><li v-for="l in shown" :key="l.item"><a :href="l.href" target="_blank" rel="noopener">{{ l.label }}<span class="visually-hidden"> (new tab)</span></a> <span class="s-small s-muted">{{ l.kind === 'care' ? 'Supportive Care' : 'Library' }}</span></li><li v-if="survivorship"><a :href="survivorship" target="_blank" rel="noopener">Prepare for survivorship care<span class="visually-hidden"> (new tab)</span></a> <span class="s-small s-muted">Survivorship</span></li></ul></section>
</template>
