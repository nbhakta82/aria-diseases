<script setup>
// ARIA's text marks without v-html: nothing in a document can become markup
import { computed } from 'vue'
import { pieces, units } from '../engine/text.js'
const props = defineProps({ text: { type: String, default: '' } })
const lines = computed(() => units(props.text).split('\n').map(pieces))
</script>
<template><template v-for="(line, n) in lines" :key="n"><br v-if="n"><template v-for="(p, i) in line" :key="i"><component :is="p.outer" v-if="p.outer"><component :is="p.tag" v-if="p.tag">{{ p.text }}</component><template v-else>{{ p.text }}</template></component><component :is="p.tag" v-else-if="p.tag">{{ p.text }}</component><template v-else>{{ p.text }}</template></template></template></template>
