<script setup>
// Loads the disease of the address, then shows the page. A disease that cannot be loaded says so and offers to try again.
import { defineAsyncComponent, inject, provide, reactive, ref, shallowRef, watch } from 'vue'
import { useRoute } from 'vue-router'
import { PAGES } from '../index.js'
const props = defineProps({ view: { type: String, required: true } })
const views = { treatment: defineAsyncComponent(() => import('./TreatmentView.vue')), risk: defineAsyncComponent(() => import('./RiskView.vue')), other: defineAsyncComponent(() => import('./GuideView.vue')) }
const pages = inject(PAGES)
const route = useRoute()
const data = shallowRef(null)
const failed = ref(false)
provide('disease-data', data)
// One patient's measurements: kept between the courses of a plan, cleared with another plan (perhaps another patient). Never stored
const patient = reactive({ height: '', weight: '', years: '', months: '', days: '', sam: '' })
provide('disease-patient', patient)
watch(() => route.params.id, () => { for (const k of Object.keys(patient)) patient[k] = '' })
async function open(slug) {
  failed.value = false
  const wanted = pages.bySlug[slug]
  try {
    const found = await pages.read(slug)
    if (route.params.cancer !== slug) return // the reader has gone on to another disease meanwhile
    data.value = found
    pages.options.onDisease({ code: wanted.code, name: wanted.name, slug })
  } catch { failed.value = true }
}
watch(() => route.params.cancer, (slug) => { data.value = null; if (slug) open(slug) }, { immediate: true })
</script>
<template>
  <div class="ag-dis">
    <p v-if="failed" class="s-note warn" role="alert">This page could not be loaded. Check your connection. <button type="button" class="btn btn-link" @click="open(route.params.cancer)">Try again</button></p>
    <p v-else-if="!data" role="status">Loading...</p>
    <component :is="views[props.view] || views.other" v-else :key="data.disease.code + props.view" :view="props.view" />
  </div>
</template>
