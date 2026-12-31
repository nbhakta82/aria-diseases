<script setup>
/*
 * Find Treatment -> decision tree -> Treatment Summary -> Treatment Order, in ARIA's order.
 * Everything chosen stands in the address, so a plan or a course can be sent as a link.
 */
import { computed, inject, nextTick, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { PAGES } from '../index.js'
import AlgorithmTree from '../components/AlgorithmTree.vue'
import CourseOrder from '../components/CourseOrder.vue'
import DocBlocks from '../components/DocBlocks.vue'
import PlanSummary from '../components/PlanSummary.vue'
import WindowBox from '../components/WindowBox.vue'
import { survivalCutoffs, tableOf } from '../engine/blocks.js'
import { labelOf, rowsOf, treeFor, treeParts } from '../engine/tree.js'

const data = inject('disease-data')
const { options } = inject(PAGES)
const route = useRoute()
const router = useRouter()
const disease = computed(() => data.value.disease)

const plan = computed(() => (route.params.id ? data.value.findPlan(route.params.id) : null))
const position = computed(() => (plan.value && /^\d+$/.test(route.params.course || '') ? Number(route.params.course) : null))
const course = computed(() => (position.value ? data.value.courses.get(plan.value.courses[position.value - 1]) : null))
// Back from an alternative regimen to the summary of that regimen, not to the principal one
const chosen = computed(() => { const r = course.value ? plan.value.regimens[position.value - 1] : route.query.regimen; return plan.value?.alternatives.includes(r) ? { regimen: r } : {} })
// "View details" of a card opens on its own, with its own step, as in ARIA
const detail = computed(() => (plan.value && !route.params.course ? plan.value.cards.find((c) => c.viewDetails === 'Y' && c.code === route.query.details) : null))

// The choices on the left: from the address, else from the plan on screen, else ARIA's defaults
const stratum = computed(() => {
  const asked = String(route.query.stratum || plan.value?.stratum || options.stratum(disease.value.code) || 'A').toUpperCase()
  const found = data.value.strata.includes(asked) ? asked : data.value.strata[0]
  // From the risk page with a backbone that this stratum does not have: the first stratum that has it
  const wanted = !route.query.stratum && !plan.value && disease.value.subtypes.find((s) => s.code === route.query.backbone)
  return wanted && !wanted.strata.includes(found) ? wanted.strata[0] : found
})
const backbones = computed(() => disease.value.subtypes.filter((s) => s.strata.includes(stratum.value)))
const backbone = computed(() => backbones.value.find((s) => s.code === (route.query.backbone || plan.value?.backbones[0]))?.code || backbones.value[0].code)
const filterValue = (f) => { const asked = route.query[f.field] || plan.value?.branches[0]?.[f.field]; return f.options.some((o) => o.value === asked) ? asked : f.options[0].value }
const rows = computed(() => rowsOf(data.value, stratum.value, backbone.value, Object.fromEntries(disease.value.filters.map((f) => [f.field, filterValue(f)]))))
const table = ref(false)
const explain = ref(false)
// ARIA explains the survival groups in a window that opens from the legend of the tree
const survival = computed(() => data.value.popups.find((p) => p.hyperLinkCategory === 'TCS'))
// The cut-offs of the survival groups stand with the tree, not only in that window
const cutoffs = computed(() => survivalCutoffs(survival.value))
const definition = ref(false)
// From the risk page with a backbone that the hospital's own stratum does not have
const higher = computed(() => { const own = options.stratum(disease.value.code) || 'A'; const wanted = disease.value.subtypes.find((s) => s.code === route.query.backbone); return !route.query.stratum && !plan.value && wanted && !wanted.strata.includes(own) ? `${wanted.name} is offered from stratum ${wanted.strata[0]} on. Use these plans only if your hospital has the resources of stratum ${stratum.value}.` : '' })

function choose(change) {
  const query = { stratum: stratum.value, backbone: backbone.value, ...Object.fromEntries(disease.value.filters.map((f) => [f.field, filterValue(f)])), ...change }
  router.push({ name: 'disease-treatment', params: { cancer: route.params.cancer }, query })
}
const typed = ref('')
const notFound = ref('')
function find() {
  const hit = data.value.findPlan(typed.value)
  notFound.value = hit ? '' : typed.value.trim() ? `There is no plan ${typed.value.trim().toUpperCase()}. Example: ${rows.value[0]?.plan}.` : 'Type a plan ID.'
  if (hit) router.push({ name: 'disease-treatment', params: { cancer: route.params.cancer, id: hit.id } })
}
watch(() => route.params.id, () => { typed.value = ''; notFound.value = ''; table.value = explain.value = definition.value = false })
// After opening a plan or a course, the reader starts at its heading
const content = ref(null)
watch(() => [route.params.id, route.params.course, route.query.details], async () => { await nextTick(); const h = content.value?.querySelector('h2'); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }) } if (content.value && content.value.getBoundingClientRect().top < 0) content.value.scrollIntoView() })
const step = (params) => ({ name: 'disease-treatment', params: { cancer: route.params.cancer, ...params }, query: params.id ? {} : { stratum: stratum.value, backbone: backbone.value, ...Object.fromEntries(disease.value.filters.map((f) => [f.field, filterValue(f)])) } })
const TCS = { G: 'Good', F: 'Favorable', M: 'Moderate', P: 'Poor' }
const treeNotes = computed(() => (disease.value.tree.notes || []).filter((n) => rows.value.some((r) => r[n.field] === n.value)).map((n) => n.text))
// ARIA's Table View names the risk group right after the survival group, wherever the tree has it (tableFirst)
const shown = computed(() => disease.value.tree.columns.filter((c) => rows.value.some((r) => r[c.field])).sort((a, b) => Boolean(b.tableFirst) - Boolean(a.tableFirst)))
</script>
<template>
  <div class="s-side treatment" :class="{ opened: plan }">
    <aside class="s-dark d-print-none" aria-label="Find treatment">
      <h2 class="s-dark-head">Find treatment</h2>
      <div class="stratum-label"><label for="t-stratum">Stratum</label><button v-if="disease.strataDefinition" type="button" class="btn btn-link" aria-haspopup="dialog" @click="definition = true"><i class="fas fa-info-circle" aria-hidden="true"></i><span class="visually-hidden">{{ disease.strataDefinition.title }}</span></button></div><select id="t-stratum" class="form-select mb-3" :value="stratum" @change="choose({ stratum: $event.target.value })"><option v-for="s in data.strata" :key="s" :value="s">Stratum {{ s }}</option></select>
      <template v-if="disease.subtypes.length > 1"><label for="t-backbone">Disease Subtype</label><select id="t-backbone" class="form-select" :value="backbone" :disabled="backbones.length < 2" :aria-describedby="backbones.length < 2 ? 't-only' : undefined" @change="choose({ backbone: $event.target.value })"><option v-for="s in backbones" :key="s.code" :value="s.code">{{ s.name }}</option></select>
      <p v-if="backbones.length < 2" id="t-only" class="s-small mt-1 mb-0">Only {{ backbones[0].code }} is offered in Stratum {{ stratum }}.</p></template>
      <template v-for="f in disease.filters" :key="f.field"><label class="mt-3" :for="`t-${f.field}`">{{ f.label }}</label><select :id="`t-${f.field}`" class="form-select" :value="filterValue(f)" @change="choose({ [f.field]: $event.target.value })"><option v-for="o in f.options" :key="o.value" :value="o.value">{{ o.label }}</option></select></template>
      <div class="s-or" aria-hidden="true"><span>OR</span></div>
      <form @submit.prevent="find"><label for="t-id">View Treatment Plan</label><div class="find"><input id="t-id" v-model="typed" class="form-control" placeholder="Enter Plan ID" autocomplete="off" :aria-describedby="notFound ? 't-none' : undefined"><button type="submit" class="btn btn-primary" aria-label="Search"><i class="fas fa-search" aria-hidden="true"></i></button></div><p v-if="notFound" id="t-none" class="s-small mt-2 mb-0" role="alert">{{ notFound }}</p></form>
    </aside>

    <div ref="content">
      <WindowBox v-if="definition" :title="disease.strataDefinition.title" @close="definition = false"><p v-if="disease.strataDefinition.head.length > 5" class="s-small mb-1 d-lg-none d-print-none">Scroll sideways to see all {{ disease.strataDefinition.head.length }} columns.</p><div class="table-scroll" tabindex="0" role="region" :aria-label="disease.strataDefinition.title"><table class="s-table"><thead><tr><th v-for="h in disease.strataDefinition.head" :key="h" scope="col">{{ h }}</th></tr></thead>
        <tbody><tr v-for="cells in disease.strataDefinition.rows" :key="cells[0]"><th scope="row">{{ cells[0] }}</th><td v-for="(c, k) in cells.slice(1)" :key="k"><template v-if="c === 'Yes'"><i class="fas fa-check yes" aria-hidden="true"></i><span class="visually-hidden">Yes</span></template><template v-else>{{ c }}</template></td></tr></tbody></table></div>
        <p v-for="n in disease.strataDefinition.notes" :key="n" class="s-small s-muted mb-1">{{ n }}</p><p class="s-small s-muted mb-0">Guideline page {{ disease.strataDefinition.guidelinePage }}</p></WindowBox>
      <nav v-if="route.params.id" class="chips d-print-none" aria-label="Treatment steps"><RouterLink :to="step({})" class="chip">Treatment Plan</RouterLink><RouterLink v-if="plan" :to="{ ...step({ id: plan.id }), query: chosen }" class="chip" :class="{ on: !course && !detail }" :aria-current="course || detail ? undefined : 'page'">Treatment Summary: {{ plan.id }}</RouterLink><span v-if="course" class="chip on" aria-current="page">Treatment Order: {{ plan.courseFacts[position - 1].label || course.name }}</span><span v-else-if="detail" class="chip on" aria-current="page">{{ detail.title }}</span></nav>

      <p v-if="route.params.id && !plan" class="s-note warn" role="alert">There is no plan {{ route.params.id }}. <RouterLink :to="step({})">Choose from the decision tree</RouterLink>.</p>
      <p v-if="plan && route.params.course && !course" class="s-note warn" role="alert">{{ plan.id }} has {{ plan.courses.length }} courses. There is no course {{ route.params.course }}.</p>
      <CourseOrder v-if="course" :key="plan.id + position" :plan="plan" :course="course" :position="position" />
      <PlanSummary v-else-if="plan" :key="plan.id" :plan="plan" :details="detail?.code" />
      <template v-else-if="!route.params.id">
        <div class="s-section-head"><h2>Resource-Defined Stratum {{ stratum }}<template v-if="backbones.length > 1">, {{ backbone }} backbone</template></h2><button type="button" class="btn btn-link d-print-none" aria-haspopup="dialog" @click="table = true"><i class="fas fa-table" aria-hidden="true"></i> Table View</button></div>
        <p class="s-disclaimer"><em>Treatment plans that ARIA Guide offers for this level of hospital resources. Choose another stratum if the necessary supportive care is not possible.</em></p>
        <p v-if="higher" class="s-note warn">{{ higher }}</p>
        <p class="s-small mb-1 d-xl-none d-print-none">Scroll sideways to see all of it, or open the Table View.</p>
        <WindowBox v-if="table" title="Table View" @close="table = false"><p class="s-small s-muted">Stratum {{ stratum }}<template v-if="disease.subtypes.length > 1">, {{ backbone }} backbone</template></p><p class="s-small mb-1 d-md-none d-print-none">Scroll sideways to see all columns.</p><div class="table-scroll" tabindex="0" role="region" aria-label="Treatment plans as a table"><table class="s-table"><thead><tr><th scope="col"><button v-if="survival" type="button" class="btn btn-link" aria-haspopup="dialog" @click="explain = true">TCS</button><template v-else>TCS</template></th><th v-for="c in shown" :key="c.field" scope="col">{{ c.label }}</th><th scope="col">Treatment Plan</th></tr></thead>
          <tbody><tr v-for="r in rows" :key="r.sNo"><td><template v-if="TCS[r.TCS]">{{ r.TCS }}<span class="visually-hidden"> ({{ TCS[r.TCS] }})</span></template><template v-else>Not assigned</template></td><td v-for="c in shown" :key="c.field" :class="{ 'text-nowrap': labelOf({ field: c.field }, r).length < 12 }">{{ labelOf({ field: c.field }, r) || '-' }}</td><td><RouterLink class="text-nowrap" :to="step({ id: r.plan })">{{ r.plan }}</RouterLink><span v-if="r.pointer" class="d-block s-small">without blinatumomab</span></td></tr></tbody></table></div><p v-for="n in treeNotes" :key="n" class="s-small mb-1">{{ n }}</p><p v-if="cutoffs" class="s-small mb-1 cutoffs"><strong>{{ cutoffs.title }}:</strong> {{ cutoffs.text }}</p></WindowBox>
        <template v-for="(part, i) in treeParts(rows, disease.tree)" :key="i"><h3 v-if="treeParts(rows, disease.tree).length > 1 && disease.tree.scopeByTable?.[part[0].table]" class="h5 mt-4 mb-2">{{ disease.tree.scopeByTable[part[0].table] }} <span class="s-small s-muted">(guideline table {{ part[0].table }})</span></h3><AlgorithmTree :rows="part" :tree="treeFor(part, disease.tree)" :label="`Decision tree, Stratum ${stratum}${disease.subtypes.length > 1 ? `, ${backbone} backbone` : ''}${treeParts(rows, disease.tree).length > 1 ? `, guideline table ${part[0].table}` : ''}`" :explains="Boolean(survival)" @explain="explain = true" /></template>
        <p v-if="cutoffs" class="s-small mt-2 mb-0 cutoffs"><strong>{{ cutoffs.title }}:</strong> {{ cutoffs.text }}</p>
        <WindowBox v-if="explain" :title="survival.tableTitle" size="lg" @close="explain = false"><DocBlocks :blocks="[{ ...tableOf(survival.RenderDetails), title: '' }]" /></WindowBox>
        <p v-if="rows.some((r) => r.pointer)" class="s-small mt-2 mb-0">Dashed border: favorable risk. These patients get the plan without blinatumomab.</p>
        <p v-for="n in treeNotes" :key="n" class="s-small mt-2 mb-0">{{ n }}</p>
        <p class="s-small s-muted mt-3 mb-0">Source: {{ disease.guideline.name }}, version {{ disease.guideline.version }}, {{ disease.guideline.plansIn || 'section 12 and Appendix X' }}. {{ data.reviewLine }}</p>
      </template>
    </div>
  </div>
</template>
<style scoped>
.find { display: flex; align-items: center; gap: .35rem; padding-right: .35rem; border-radius: .25rem; background: #e9ecef; } .find .btn { flex: none; padding: .2rem .8rem; } .ag-dis .s-dark .find input.form-control { flex: 1; min-width: 0; border: 0; padding-block: .25rem; background-color: transparent !important; color: #212529; }
.stratum-label { display: flex; align-items: center; gap: .35rem; } .yes { color: #4b7a2b; }
.chips { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem 1rem; margin-bottom: 3.5rem; } .chip { position: relative; padding: .25rem .85rem; border: 2px solid #712d91; border-radius: .25rem; background: #fff; font-size: .9rem; font-weight: 600; } .chip:not(:last-child)::after { content: ''; position: absolute; top: 50%; right: -10px; margin-top: -6px; border-top: 6px solid transparent; border-bottom: 6px solid transparent; border-left: 7px solid #712d91; } .ag-dis a.chip:not(.btn):not(.s-tile):not(.s-tab) { color: #712d91; text-decoration: none; } .chip.on, .ag-dis a.chip:hover:not(.btn):not(.s-tile):not(.s-tab), .ag-dis a.chip.on:not(.btn):not(.s-tile):not(.s-tab) { background: #712d91; color: #fff; }
.treatment input::placeholder { color: #5c636a; opacity: 1; } @media (max-width: 575.98px) { .opened > .s-dark { display: none; } .chips { flex-direction: column; align-items: stretch; } .chip { text-align: center; } .chip::after { display: none; } }
/* ARIA draws one rule between the heading with its note and the tree */
.ag-dis .s-section-head:has(+ .s-disclaimer) { margin-bottom: 0; border-bottom: 0; } .s-disclaimer { margin-bottom: 2rem; padding-bottom: .75rem; border-bottom: 1px solid #ced4da; }
</style>
