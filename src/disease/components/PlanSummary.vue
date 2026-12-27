<script setup>
import { computed, inject } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { PAGES } from '../index.js'
import { detailBlocks } from '../engine/blocks.js'
import { otherBackbone } from '../engine/documents.js'
import { relatedTo } from '../engine/related.js'
import DocBlocks from './DocBlocks.vue'
import PlanNotes from './PlanNotes.vue'
import RelatedLinks from './RelatedLinks.vue'
import RetiredPlan from './RetiredPlan.vue'
import RichText from './RichText.vue'
const props = defineProps({ plan: { type: Object, required: true }, details: { type: String, default: null } })
const data = inject('disease-data')
const { options } = inject(PAGES)
const route = useRoute()
const LOOK = [[/^E/, 'fa-stethoscope', '#fac01366'], [/^C/, 'fa-syringe', '#4871b766'], [/^S/, 'fa-procedures', '#c120264d'], [/^R/, 'fa-procedures', '#712d9166']]
const look = (card) => (card.transferTo ? [null, 'fa-exchange-alt', '#712d9166'] : LOOK.find(([test]) => test.test(card.code)) || LOOK[0])
const cards = computed(() => {
  let n = 0
  return props.plan.cards.map((c) => ({ ...c, buttons: c.courses.map((id) => ({ id, number: ++n, name: data.value.courses.get(id)?.name || id })), detail: c.viewDetails === 'Y' ? detailBlocks(data.value.detail(props.plan, c)) : null }))
})
const shown = computed(() => cards.value.find((c) => c.code === props.details))
// Two cards can be called "Evaluation": the page then says which one it is
const twin = computed(() => cards.value.filter((c) => c.title === shown.value?.title).length > 1)
const at = (id) => (data.value.findPlan(id)?.courses.length > 1 ? 2 : 1) // after induction a transfer goes on with consolidation
const to = (id, course) => ({ name: 'disease-treatment', params: { cancer: route.params.cancer, id, course } })
const others = computed(() => otherBackbone(data.value, props.plan))
const related = computed(() => relatedTo(data.value.disease, props.plan.courses.map((id) => data.value.courses.get(id))))
const survivorship = computed(() => options.links.survivorship?.(route.params.cancer, props.plan))
</script>
<template>
  <!-- A plan that is not to be used: its ID and why, nothing to prescribe from -->
  <template v-if="plan.retired">
    <div class="s-section-head"><h2>Treatment Summary: {{ plan.id }}</h2></div>
    <RetiredPlan :plan="plan" />
  </template>
  <template v-else-if="shown">
    <div class="s-section-head"><h2>{{ shown.title }}</h2></div>
    <p class="d-none d-print-block s-small">{{ plan.id }}. {{ data.reviewLine }}</p>
    <PlanNotes :notes="plan.reviewNotes" />
    <p v-if="twin && shown.cardDescription"><RichText :text="shown.cardDescription" /></p>
    <div class="s-card"><DocBlocks :blocks="shown.detail" :level="3" /></div>
    <p class="s-small s-muted">{{ plan.id }}. Source: {{ data.disease.guideline.name }}, version {{ data.disease.guideline.version }}. {{ data.reviewLine }}</p>
  </template>
  <template v-else>
  <div class="s-section-head"><h2>Treatment Summary: {{ plan.id }}</h2></div>
  <PlanNotes :notes="plan.reviewNotes" />
  <ol class="cards">
    <li v-for="(c, n) in cards" :key="c.code" class="s-card card-row" :data-sheet="`${plan.id}. ${data.reviewLine}`">
      <span class="tile" :style="{ background: look(c)[2] }"><i class="fas" :class="look(c)[1]" aria-hidden="true"></i></span>
      <div><h3>{{ c.title }}</h3>
        <p v-if="c.transferTo"><strong>Transfer.</strong> <RichText :text="c.cardDescription" /></p><p v-else-if="c.cardDescription"><RichText :text="c.cardDescription" /></p>
        <p v-if="c.transferTo" class="mb-0"><template v-for="(t, n) in c.transferTo" :key="t">{{ n ? ' | ' : '' }}<RouterLink :to="to(t)">{{ t }}</RouterLink>, <RouterLink :to="to(t, at(t))">its consolidation</RouterLink></template></p>
        <ol v-if="c.buttons.length" class="courses"><li v-for="b in c.buttons" :key="b.number"><span class="number" aria-hidden="true">{{ b.number }}</span><RouterLink class="btn btn-sm btn-info course" :to="to(plan.id, b.number)">{{ b.name }}</RouterLink></li></ol>
        <RouterLink v-if="c.detail?.length" class="btn btn-link small" :to="{ query: { ...route.query, details: c.code } }" active-class="" exact-active-class="" :aria-current="undefined">View details<span class="visually-hidden">: {{ c.title }}, step {{ n + 1 }}</span></RouterLink>
      </div>
      <i v-if="n < cards.length - 1" class="fas fa-chevron-down arrow" aria-hidden="true"></i>
    </li>
  </ol>
  <div class="s-grid">
    <section v-if="others.length" class="s-card"><h3>Same patient, other backbone</h3><ul class="s-list"><li v-for="o in others" :key="o.plan"><RouterLink :to="to(o.plan)">{{ o.plan }}</RouterLink>: {{ o.backbone }}, {{ (o.riskGroup || 'one risk group').toLowerCase() }}{{ o.riskGroup ? ' risk' : '' }}{{ o.ageAtDiagnosis ? `, ${o.ageAtDiagnosis}` : '' }}{{ o.nelarabine ? `, nelarabine ${o.nelarabine.toLowerCase()}` : '' }}</li></ul><p class="s-small s-muted mt-2 mb-0">{{ data.disease.backboneNote }}</p></section>
    <RelatedLinks :links="related" :survivorship="survivorship" />
  </div>
  <p class="s-small s-muted">{{ plan.id }}. Source: {{ data.disease.guideline.name }}, version {{ data.disease.guideline.version }}, page {{ plan.guidelinePage }}, and Appendix X for the survival group. {{ data.reviewLine }}</p>
  </template>
</template>
<style scoped>
.cards { padding: 0; list-style: none; }
@media print { .cards > li::before { content: attr(data-sheet); grid-column: 1 / -1; font-size: .8rem; } } .cards > li { position: relative; margin-bottom: 2.25rem; } .arrow { position: absolute; bottom: -2.1rem; left: 50%; font-size: 2rem; color: #ced4da; line-height: 1; }
.card-row { display: grid; grid-template-columns: 6.25rem minmax(0, 1fr); gap: 1.5rem; padding: 1rem; } .tile { display: grid; place-items: center; height: 6.25rem; border-radius: .25rem; color: #495057; font-size: 2.5rem; }
.courses { display: flex; flex-wrap: wrap; gap: .25rem .3rem; margin: 0 0 .5rem; padding: 0; list-style: none; } .courses li { display: flex; flex-direction: column; padding: 0; text-align: center; } .number { color: #000; font-weight: 800; line-height: 1.5; }
.ag-dis .course { border: 1px solid transparent; border-radius: 15px; background: #4871b7; color: #fff; font-size: .9rem; font-weight: 400; } .ag-dis .course:hover { background: #2f4e82; color: #fff; }
.ag-dis .card-row h3 { margin-bottom: 1rem; font-size: 1.2rem; }
@media (max-width: 575.98px) { .card-row { grid-template-columns: 5rem minmax(0, 1fr); gap: .75rem; } .tile { height: 5rem; font-size: 2rem; } }
</style>
