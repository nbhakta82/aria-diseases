<script setup>
import { computed, inject, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { PAGES } from '../index.js'
import { detailBlocks } from '../engine/blocks.js'
import { otherBackbone } from '../engine/documents.js'
import { relatedTo } from '../engine/related.js'
import { radiotherapyShown } from '../engine/radiotherapy.js'
import DocBlocks from './DocBlocks.vue'
import PlanNotes from './PlanNotes.vue'
import RelatedLinks from './RelatedLinks.vue'
import RetiredPlan from './RetiredPlan.vue'
import RichText from './RichText.vue'
import WindowBox from './WindowBox.vue'
const props = defineProps({ plan: { type: Object, required: true }, details: { type: String, default: null } })
const data = inject('disease-data')
const { options } = inject(PAGES)
const route = useRoute()
const router = useRouter()
// ARIA shows one regimen at a time: the principal one, or the alternative chosen in a window. The choice stands in the address
const alternative = computed(() => props.plan.alternatives.find((r) => r === route.query.regimen) || null)
const visible = (c) => (!c.regimen || (alternative.value ? c.regimen === alternative.value : !props.plan.alternatives.includes(c.regimen))) && radiotherapyShown(props.plan, c, alternative.value)
// A point about the principal regimen only does not stand beside the alternative one
const reviewNotes = computed(() => props.plan.reviewNotes.filter((r) => !(r.principalOnly && alternative.value)))
const choosing = ref(false)
const picked = ref('')
const about = (r) => (props.plan.cards.find((c) => c.regimen === r && c.courses.length)?.cardDescription || '').replace(/^\*\*[^*]*\*\*\s*/, '')
function useAlternative(close) { const regimen = picked.value; close(); router.push({ query: { regimen } }) }
const usePrincipal = () => router.push({ query: {} })
const LOOK = [[/^E/, 'fa-stethoscope', '#fac01366'], [/^C/, 'fa-syringe', '#4871b766'], [/^S/, 'fa-procedures', '#c120264d'], [/^[RT]/, 'fa-procedures', '#712d9166'], [/^[DGM]/, 'fa-prescription-bottle-alt', '#4871b766']]
// Read beside the treatment, not a step after it: no arrow leads there
const reference = (card) => Boolean(card.regimen && !card.courses.length && /^[DGM]/.test(card.code))
const round = (b) => b.name.match(/\((round \d+)\)/)?.[1]
const look = (card) => (card.transferTo ? [null, 'fa-exchange-alt', '#712d9166'] : LOOK.find(([test]) => test.test(card.code)) || LOOK[0])
const cards = computed(() => {
  let n = 0
  // A name with its own cycle number ("Cycle 3 (B)") gets no second number above it
  return props.plan.cards.map((c) => ({ ...c, buttons: c.courses.map((id) => ({ id, number: ++n, named: Boolean(props.plan.courseFacts[n - 1].label), name: props.plan.courseFacts[n - 1].label || data.value.courses.get(id)?.name || id })), detail: c.viewDetails === 'Y' ? detailBlocks(data.value.detail(props.plan, c)) : null })).filter(visible)
})
const shown = computed(() => cards.value.find((c) => c.code === props.details))
// Two cards can be called "Evaluation": the page then says which one it is
const twin = computed(() => cards.value.filter((c) => c.title === shown.value?.title).length > 1)
const at = (id) => (data.value.findPlan(id)?.courses.length > 1 ? 2 : 1) // after induction a transfer goes on with consolidation
const to = (id, course) => ({ name: 'disease-treatment', params: { cancer: route.params.cancer, id, course } })
const others = computed(() => otherBackbone(data.value, props.plan))
const related = computed(() => relatedTo(data.value.disease, cards.value.flatMap((c) => c.buttons.map((b) => data.value.courses.get(b.id)))))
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
    <PlanNotes :notes="reviewNotes" />
    <p v-if="(twin || shown.regimen) && shown.cardDescription"><RichText :text="shown.cardDescription" /></p>
    <div class="s-card"><DocBlocks :blocks="shown.detail" :level="3" /></div>
    <p class="s-small s-muted">{{ plan.id }}. Source: {{ data.disease.guideline.name }}, version {{ data.disease.guideline.version }}. {{ data.reviewLine }}</p>
  </template>
  <template v-else>
  <div class="s-section-head"><h2>Treatment Summary: {{ plan.id }}</h2><button v-if="alternative" type="button" class="btn btn-link d-print-none" @click="usePrincipal"><i class="fas fa-clipboard-list" aria-hidden="true"></i> View principal chemotherapy</button><button v-else-if="plan.alternatives.length" type="button" class="btn btn-link d-print-none" aria-haspopup="dialog" @click="picked = ''; choosing = true"><i class="fas fa-clipboard-list" aria-hidden="true"></i> View alternative regimen</button></div>
  <WindowBox v-if="choosing" title="Alternative Regimen" size="sm" @close="choosing = false">
    <fieldset class="choice"><legend>Alternative Regimen</legend><div v-for="r in plan.alternatives" :key="r" class="form-check"><input :id="`alt-${r}`" v-model="picked" type="radio" class="form-check-input" name="alternative" :value="r"><label class="form-check-label" :for="`alt-${r}`">{{ r }}<span v-if="about(r)" class="d-block s-small s-muted"><RichText :text="about(r)" /></span></label></div></fieldset>
    <p class="s-small mb-0">The guideline offers these instead of the principal chemotherapy. Each has its own cycles: do not combine cycles of different regimens.</p>
    <template #foot="{ close }"><button type="button" class="btn btn-sm btn-secondary me-2" @click="close">Cancel</button><button type="button" class="btn btn-sm btn-primary" :disabled="!picked" @click="useAlternative(close)">OK</button></template>
  </WindowBox>
  <PlanNotes :notes="reviewNotes" />
  <ol class="cards">
    <li v-for="(c, n) in cards" :key="c.code" class="s-card card-row" :data-sheet="`${plan.id}. ${data.reviewLine}`">
      <span class="tile" :style="{ background: look(c)[2] }"><i class="fas" :class="look(c)[1]" aria-hidden="true"></i></span>
      <div><h3>{{ c.title }}</h3>
        <p v-if="c.transferTo"><strong>Transfer.</strong> <RichText :text="c.cardDescription" /></p><template v-else-if="c.cardDescription"><p v-for="part in c.cardDescription.split(/ (?=Eligibility: )/)" :key="part"><RichText :text="part" /></p></template>
        <p v-if="c.transferTo" class="mb-0"><template v-for="(t, n) in c.transferTo" :key="t">{{ n ? ' | ' : '' }}<RouterLink :to="to(t)">{{ t }}</RouterLink>, <RouterLink :to="to(t, at(t))">its consolidation</RouterLink></template></p>
        <ol v-if="c.buttons.length" class="courses"><li v-for="(b, k) in c.buttons" :key="b.number" :class="{ round: k && round(b) !== round(c.buttons[k - 1]) }"><span v-if="!b.named" class="number" aria-hidden="true">{{ b.number }}</span><RouterLink class="btn btn-sm btn-info course" :to="to(plan.id, b.number)">{{ b.name }}</RouterLink></li></ol>
        <RouterLink v-if="c.detail?.length" class="btn btn-link small" :to="{ query: { ...route.query, details: c.code } }" active-class="" exact-active-class="" :aria-current="undefined">View details<span class="visually-hidden">: {{ c.title }}, step {{ n + 1 }}</span></RouterLink>
      </div>
      <strong v-if="cards[n + 1]?.instead" class="arrow or">OR</strong>
      <i v-else-if="n < cards.length - 1 && !reference(cards[n + 1]) && !reference(c)" class="fas fa-chevron-down arrow" aria-hidden="true"></i>
    </li>
  </ol>
  <div class="s-grid">
    <section v-if="others.length" class="s-card"><h3>Same patient, other backbone</h3><ul class="s-list"><li v-for="o in others" :key="o.plan"><RouterLink :to="to(o.plan)">{{ o.plan }}</RouterLink>: {{ o.backbone }}, {{ (o.riskGroup || 'one risk group').toLowerCase() }}{{ o.riskGroup ? ' risk' : '' }}{{ o.ageAtDiagnosis ? `, ${o.ageAtDiagnosis}` : '' }}{{ o.nelarabine ? `, nelarabine ${o.nelarabine.toLowerCase()}` : '' }}</li></ul><p class="s-small s-muted mt-2 mb-0">{{ data.disease.backboneNote }}</p></section>
    <RelatedLinks :links="related" :survivorship="survivorship" />
  </div>
  <p class="s-small s-muted">{{ plan.id }}. Source: {{ data.disease.guideline.name }}, version {{ data.disease.guideline.version }}, page {{ plan.guidelinePage }}<template v-if="!data.disease.guideline.survivalIn">, and Appendix X for the survival group</template>. {{ data.reviewLine }}</p>
  </template>
</template>
<style scoped>
.choice legend { color: #712d91; font-size: 1rem; font-weight: 600; } .choice .form-check { margin-bottom: .75rem; }
.cards { padding: 0; list-style: none; }
@media print { .cards > li::before { content: attr(data-sheet); grid-column: 1 / -1; font-size: .8rem; } } .cards > li { position: relative; margin-bottom: 2.25rem; } .arrow { position: absolute; bottom: -2.1rem; left: 50%; font-size: 2rem; color: #ced4da; line-height: 1; } .arrow.or { bottom: -1.75rem; color: #712d91; font-size: 1.2rem; }
.card-row { display: grid; grid-template-columns: 6.25rem minmax(0, 1fr); gap: 1.5rem; padding: 1rem; } .tile { display: grid; place-items: center; height: 6.25rem; border-radius: .25rem; color: #495057; font-size: 2.5rem; }
.courses { display: flex; flex-wrap: wrap; gap: .25rem .3rem; margin: 0 0 .5rem; padding: 0; list-style: none; } .courses li { display: flex; flex-direction: column; padding: 0; text-align: center; } .courses:has(.round) { display: grid; grid-template-columns: repeat(4, minmax(0, max-content)); } .courses:has(.round) .course { white-space: normal; } .number { color: #000; font-weight: 800; line-height: 1.5; }
.ag-dis .course { border: 1px solid transparent; border-radius: 15px; background: #4871b7; color: #fff; font-size: .9rem; font-weight: 400; } .ag-dis .course:hover { background: #2f4e82; color: #fff; }
.ag-dis .card-row h3 { margin-bottom: 1rem; font-size: 1.2rem; }
@media (max-width: 1199.98px) { .courses:has(.round) { grid-template-columns: repeat(2, minmax(0, max-content)); } }
@media (max-width: 575.98px) { .card-row { grid-template-columns: 3rem minmax(0, 1fr); gap: .75rem; } .tile { height: 3rem; font-size: 1.2rem; } }
</style>
