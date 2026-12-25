<script setup>
/* One course: when to start, doses for the patient, days, conditions and the guideline's own notes. */
import { computed, inject, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { PAGES } from '../index.js'
import { calendarOf } from '../engine/days.js'
import { doseFor, readPatient } from '../engine/dose.js'
import { relatedTo } from '../engine/related.js'
import RelatedLinks from './RelatedLinks.vue'
import RichText from './RichText.vue'
const props = defineProps({ plan: { type: Object, required: true }, course: { type: Object, required: true }, position: { type: Number, required: true } })
const data = inject('disease-data')
const { options } = inject(PAGES)
const route = useRoute()
const input = inject('disease-patient')
const facts = computed(() => props.plan.courseFacts[props.position - 1])
const read = computed(() => readPatient(input))
const NEEDS = { height: 'height', weight: 'weight', age: 'age', days: 'the age in days' }
// Doses only for a child who fits the plan. After the first birthday the next course follows the plan for older children (guideline page 127)
const began = ref(false)
const diagnosed = computed(() => (props.position === 1 ? props.plan.branches[0]?.ageAtDiagnosis : ''))
const misfit = computed(() => {
  const age = read.value.patient.ageMonths
  if (age === null) return ''
  if (props.course.infant && age >= 12 && !began.value) return 'Not for a course that starts after the first birthday'
  if (/^</.test(diagnosed.value) && age >= 120 || /^≥/.test(diagnosed.value) && age < 120) return `This plan is for age ${diagnosed.value} at diagnosis`
  return ''
})
const rows = computed(() => props.course.rows.map((r) => {
  const dose = misfit.value && !r.omit && r.drug !== 'crt' ? { none: misfit.value } : doseFor(r, { infant: Boolean(props.course.infant), patient: read.value.patient, disease: data.value.disease })
  return { ...r, result: dose, when: (r.when || []).map((w) => w.replace(/(,? administer)?:$/, '')) }
}))
const reviews = computed(() => [...facts.value.reviewNotes, ...props.plan.reviewNotes.filter((r) => r.onOrders)])
const notes = computed(() => (props.course.notes || []).filter((n, k, all) => all.findIndex((x) => x.text === n.text && x.when.join() === n.when.join()) === k))
const whole = computed(() => !/Part|III|Cycles/.test(props.course.name))
const lasts = computed(() => parseInt(props.course.length, 10) || (whole.value && facts.value.phaseDays) || 0)
const calendar = computed(() => calendarOf(props.course, lasts.value))
const showCalendar = ref(false)
const weeks = computed(() => { const out = []; for (let i = 0; i < calendar.value.days.length; i += 7) out.push(calendar.value.days.slice(i, i + 7)); return out })
const lines = (days) => calendar.value.lines.filter((l) => days.some((d) => l.on.has(d)))
const starred = computed(() => weeks.value.some((days) => lines(days).some((l) => l.row.when || l.row.limit || l.row.omitIf)))
const unnumbered = computed(() => calendar.value.lines.filter((l) => l.words))
const related = computed(() => relatedTo(data.value.disease, [props.course]))
const near = (n) => { const id = props.plan.courses[props.position - 1 + n]; return id ? { name: data.value.courses.get(id)?.name, to: { name: 'disease-treatment', params: { cancer: route.params.cancer, id: props.plan.id, course: props.position + n } } } : null }
const startWords = (r) => (props.course.infant && r.start.infant ? `${[r.start.infant].flat().join('-')} mg/kg` : `${[r.start.amount].flat().join('-')} mg/m²`)
const fields = [['height', 'Height (cm)'], ['weight', 'Weight (kg)']]
const young = computed(() => Number(input.years || 0) === 0 && Number(input.months || 0) === 0 && (input.years !== '' || input.months !== ''))
watch(young, (now) => { if (!now) input.days = '' }) // what is no longer on the screen must not come back
const tooOld = computed(() => props.course.infant && read.value.patient.ageMonths >= 12)
// On paper the fields are gone: say for which child these doses are
const measured = computed(() => { const p = read.value.patient; const age = ['years', 'months', 'days'].filter((k) => p[k] !== null).map((k) => `${p[k]} ${k}`).join(' '); return [p.height && `Height ${p.height} cm`, p.weight && `weight ${p.weight} kg`, age && `age ${age}`, p.bsa && `BSA ${p.bsa} m²`].filter(Boolean).join(', ').replace(/(.)$/, '$1.') || 'No measurements entered: no doses calculated.' })
// Sheets of paper get separated: each one says what it belongs to
const sheet = computed(() => `${props.plan.id}, ${props.course.name}. ${measured.value} ${data.value.reviewLine}${reviews.value.length ? ' Part of this course is under review: see the first sheet.' : ''}`)
function clear() { for (const k of Object.keys(input)) input[k] = '' }
</script>
<template>
  <div class="s-section-head"><h2>Treatment Order: {{ course.name }} <span class="s-small s-muted">({{ position }} of {{ plan.courses.length }}, {{ plan.id }})</span></h2></div>
  <dl v-if="facts.criteria || course.length || facts.phaseDays" class="facts"><div v-if="facts.criteria"><dt>Criteria to start:</dt> <dd><RichText :text="facts.criteria" /></dd></div><div v-if="course.length"><dt>Cycle length:</dt> <dd>{{ course.length }}</dd></div><div v-else-if="facts.phaseDays"><dt>{{ course.phase }}{{ course.phase === course.name ? '' : ' in all' }}:</dt> <dd>{{ facts.phaseDays }} days</dd></div></dl>
  <div v-if="reviews.length" class="s-note warn"><strong>Under review.</strong><template v-if="reviews.length === 1">{{ ' ' + reviews[0].note }} <a v-if="options.review" :href="options.review(reviews[0].question)">Question {{ reviews[0].question }}</a></template><ul v-else class="s-list mt-1"><li v-for="r in reviews" :key="r.id">{{ r.note }} <a v-if="options.review" :href="options.review(r.question)">Question {{ r.question }}</a></li></ul></div>
  <div v-if="tooOld" class="s-note warn"><p><strong>12 months or older.</strong> The guideline changes to doses by body surface area with the start of the next course: use the plan for 12 months or older from then on. Within a course nothing changes (page 127), also not pegaspargase.</p><label class="form-check"><input v-model="began" type="checkbox" class="form-check-input"> <span class="form-check-label">This course began before the first birthday</span></label></div>

  <p class="d-none d-print-block">{{ measured }}</p>
  <p v-if="!data.reviewLine" class="d-none d-print-block sign">Prescribed by <span></span> Signature <span></span> Date <span></span></p>
  <section aria-labelledby="calc" class="d-print-none"><h3 id="calc" class="caps">Dosage calculations</h3>
    <div class="fields"><div v-for="[k, label] in fields" :key="k"><label class="needed" :for="`p-${k}`">{{ label }}</label><input :id="`p-${k}`" v-model="input[k]" class="form-control" type="text" inputmode="decimal" autocomplete="off"></div>
      <fieldset><legend>Age</legend><div><label for="p-years">Years</label><input id="p-years" v-model="input.years" class="form-control" type="text" inputmode="numeric" autocomplete="off"></div><div><label for="p-months">Months</label><input id="p-months" v-model="input.months" class="form-control" type="text" inputmode="numeric" autocomplete="off"></div><div v-if="young"><label for="p-days">Days</label><input id="p-days" v-model="input.days" class="form-control" type="text" inputmode="numeric" autocomplete="off"></div></fieldset></div>
    <p v-for="p in read.problems" :key="p" class="s-note warn" role="alert">{{ p }}</p>
    <div class="result" role="status"><p><span>BMI:</span> <strong>{{ read.patient.bmi ? `${read.patient.bmi.toFixed(1)} kg/m²` : 'enter height and weight' }}</strong></p><p><span>Mosteller BSA:</span> <strong>{{ read.patient.bsa ? `${read.patient.bsa.toFixed(2)} m²` : 'enter height and weight' }}</strong></p></div>
    <p v-if="input.height || input.weight || input.years || input.months" class="clear"><button type="button" class="btn btn-sm btn-outline-primary" @click="clear">Clear</button></p>
    <p v-if="course.infant" class="s-small">{{ data.disease.infantRule.text }} (Guideline page {{ data.disease.infantRule.guidelinePage }})</p>
  </section>

  <section v-if="course.evaluations.length" aria-labelledby="evals"><h3 id="evals" class="caps">Recommended evaluations</h3><p v-for="e in course.evaluations" :key="e"><RichText :text="e" /></p></section>

  <section aria-labelledby="doses"><h3 id="doses" class="caps">Dosage recommendations</h3>
    <p class="s-small mb-1 d-lg-none d-print-none">Scroll sideways for route and days.</p><div class="table-scroll" tabindex="0" role="region" aria-label="Drugs, doses and days"><table class="s-table doses"><thead><tr class="d-none d-print-table-row"><th colspan="5">{{ sheet }}</th></tr><tr><th scope="col">Drug</th><th scope="col">Calculated Dose</th><th scope="col">Dosage</th><th scope="col">Route</th><th scope="col">Days</th></tr></thead>
      <tbody><tr v-for="r in rows" :key="r.sNo" :class="{ omit: r.omit }"><th scope="row">{{ r.drugName }}<span v-if="r.when.length" class="only"><strong>Only if:</strong> {{ r.when.join('; ') }}</span><span v-if="r.omitIf" class="only"><strong>Omit if:</strong> {{ r.omitIf }}</span><span v-if="r.limit && r.limit !== 'only'" class="only"><strong>Only:</strong> {{ r.limit }}</span></th>
        <td><template v-if="r.result.text"><template v-if="r.result.start && !r.result.start.if"><strong class="d-block">Start: {{ r.result.start.text }}</strong><span class="d-block s-small s-muted mb-1">{{ r.result.start.how }}</span><span class="d-block">Goal, only if tolerated:</span></template><strong :class="{ dose: r.result.text.length < 24 }">{{ r.result.text }}</strong><span class="d-block s-small s-muted">{{ r.result.how }}</span><span v-if="r.result.start?.if" class="d-block s-small mt-1">This is the goal. {{ r.result.start.if }}, consider starting at <strong>{{ r.result.start.text }}</strong></span></template><span v-else-if="r.result.needs" class="s-small s-muted">Enter {{ r.result.needs.map((n) => NEEDS[n]).join(' and ') }}</span><span v-else class="s-small">{{ r.result.none }}</span></td>
        <td><span :class="{ dose: r.drugdose.length < 24 }"><RichText :text="r.drugdose" /></span><span v-if="r.frequency && r.frequency !== 'once a week' && !(r.divideAbove && r.result.perDay === 2)" class="d-block s-small">{{ r.frequency }}</span><span v-if="r.start" class="d-block s-small">Goal. {{ r.start.if ? `${r.start.if}, consider starting` : 'Start' }} at {{ startWords(r) }}, then escalate only if tolerated, by blood counts</span><span v-for="i in r.instructions || []" :key="i" class="d-block s-small"><RichText :text="i" /></span><span v-if="r.max" class="d-block s-small">maximum {{ r.max.amount }} {{ r.max.unit }}{{ r.max.perDay ? ' a day' : '' }}</span></td>
        <td>{{ r.route }}</td><td><RichText :text="r.days" /><span v-if="r.total" class="d-block s-small">{{ r.total }}</span></td></tr></tbody></table></div>
    <p class="s-small s-muted">Calculated doses are not rounded to tablets or vials, and not adjusted for kidney or liver function. Check every dose yourself.</p>
  </section>

  <section v-if="notes.length || course.comments.length" aria-labelledby="notes"><h3 id="notes" class="caps">Additional comments</h3><ul class="s-list"><li v-for="(n, k) in notes" :key="k"><template v-if="n.when.length"><strong>{{ n.when.join(' ') }}</strong>{{ ' ' }}</template><RichText :text="n.text" /></li><li v-for="c in course.comments" :key="c"><RichText :text="c" /></li></ul></section>

  <section v-if="weeks.length" class="s-fold mt-4"><h3><button id="cal" type="button" :aria-expanded="showCalendar" aria-controls="cal-body" @click="showCalendar = !showCalendar">Calendar<i class="fas" :class="showCalendar ? 'fa-minus' : 'fa-plus'" aria-hidden="true"></i></button></h3>
    <div v-show="showCalendar" id="cal-body" class="s-fold-body"><p class="s-small mb-1">Planned days of this course{{ lasts ? '' : ', to its last drug' }}.<template v-if="reviews.length"> <strong>Something about this course is under review: see the top of the page.</strong></template></p>
    <div class="table-scroll" tabindex="0" role="region" aria-label="Calendar"><table class="s-table calendar"><thead class="sheet"><tr><th colspan="8">{{ sheet }}</th></tr></thead><template v-for="(days, w) in weeks" :key="w"><tbody><tr class="week"><th scope="col">Day</th><th v-for="d in days" :key="d" scope="col">{{ d }}</th><td v-for="x in 7 - days.length" :key="`x${x}`"></td></tr><tr v-if="!lines(days).length"><td :colspan="8" class="rest">No drugs with a fixed day</td></tr><tr v-for="l in lines(days)" :key="l.row.sNo"><th scope="row">{{ l.row.drugName }}<span v-if="l.row.when || l.row.limit || l.row.omitIf" title="Only under a condition: see the table above">*</span></th><td v-for="d in days" :key="d"><template v-if="l.on.has(d)"><span class="dot" aria-hidden="true">●</span><span class="visually-hidden">planned</span></template></td><td v-for="x in 7 - days.length" :key="`x${x}`"></td></tr></tbody></template></table></div>
    <p v-if="starred" class="s-small mb-1">* Only under a condition, or only in some cycles: see the table above.</p>
    <p v-for="l in unnumbered" :key="l.row.sNo" class="s-small mb-1"><strong>{{ l.row.drugName }}:</strong> {{ l.words }}</p></div>
  </section>

  <div class="s-grid mt-3"><section v-if="facts.footnoteTexts.length" class="s-card notes"><p class="d-none d-print-block s-small">{{ sheet }}</p><details open><summary>Notes of the guideline ({{ facts.footnoteTexts.length }})</summary><ul class="s-list mt-2"><li v-for="f in facts.footnoteTexts" :key="f">{{ f }}</li></ul></details></section><RelatedLinks :links="related" /></div>
  <nav class="next d-print-none" aria-label="Courses"><RouterLink v-if="near(-1)" :to="near(-1).to">Previous: {{ near(-1).name }}</RouterLink><RouterLink v-if="near(1)" class="ms-auto" :to="near(1).to">Next: {{ near(1).name }}</RouterLink></nav>
  <p class="s-small s-muted">{{ plan.id }}, course {{ course.id }}. Source: {{ data.disease.guideline.name }}, version {{ data.disease.guideline.version }}, page{{ (course.guidelinePages || []).length > 1 ? 's' : '' }} {{ (course.guidelinePages || []).join(', ') }}. {{ data.reviewLine }}</p>
</template>
<style scoped>
.facts { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .25rem 2rem; padding: .6rem .75rem; margin-bottom: 2rem; background: #93959833; } .facts dt, .facts dd { display: inline; margin: 0; } .facts dt { font-weight: 600; }
.caps { color: #712d91; text-transform: uppercase; } .ag-dis h3.caps { margin: 3rem 0 1.5rem; } .ag-dis h3#calc { margin-top: 0; } .needed::after { content: ' *'; content: ' *' / ''; color: #c12026; }
.fields { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem 1.5rem; } .ag-dis .fields fieldset { margin: 0; } .fields label { font-weight: 600; margin: 0; } .fields input { width: 6.25rem; } .fields fieldset { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem .75rem; } .fields legend { float: left; width: auto; margin: 0; font-size: 1rem; font-weight: 600; } .fields fieldset label { font-weight: 400; } .fields fieldset input { width: 5rem; }
.fields > div, .fields fieldset > div { display: flex; align-items: center; gap: .5rem; }
.result { display: grid; gap: .25rem; margin: 1.5rem 0 1rem; padding: .5rem; border: 2px solid #fac013; background: #fff; } .result p { display: flex; justify-content: space-between; gap: 1rem; margin: 0; line-height: 1.5; } .result strong { font-weight: 800; text-align: right; } .clear { text-align: right; }
.dose { white-space: nowrap; }
.only { display: block; margin-top: .2rem; padding: .15rem .45rem; border-left: 3px solid #ec7c35; background: #fef2cf; font-size: .9rem; font-weight: 400; } .omit { opacity: .75; } .omit th { text-decoration: line-through; }
.doses th[scope='row'] { min-width: 12rem; } .doses td { min-width: 5rem; } .calendar td, .calendar .week th { width: 2.75rem; text-align: center; } .calendar th:first-child { min-width: 11rem; text-align: left; } .s-table.calendar .week { break-after: avoid; } .calendar .week > * { background: #e3eed9; } .calendar td.rest { width: auto; color: #495057; text-align: left; } .dot { color: #712d91; font-size: 1rem; line-height: 1; }
.next { display: flex; flex-wrap: wrap; gap: .5rem 1rem; margin: 1.5rem 0; }
@media (max-width: 991.98px) { .doses th[scope='row'], .doses thead th:first-child, .calendar th:first-child { position: sticky; left: 0; z-index: 1; border-right: 1px solid #ced4da; } .doses tbody th[scope='row'], .calendar tbody th[scope='row'] { background: #fff; } .doses thead th:first-child { background: #e2eedb; } }
@media (max-width: 575.98px) { .doses th[scope='row'] { min-width: 12rem; } .calendar th:first-child { min-width: 8.5rem; } }
@media (min-width: 992px) { .result, .clear { width: 57%; } .doses thead th:nth-child(2) { width: 24%; } }
.notes summary { font-size: 1.2rem; font-weight: 600; }
.sign span { display: inline-block; width: 9rem; margin-right: 1rem; border-bottom: 1px solid #000; }
.sheet { display: none; }
@media print { .sheet { display: table-header-group; } .dot { color: #000; } .doses th[scope='row'], .calendar th:first-child { position: static; min-width: 0; } .doses td, .calendar td, .calendar .week th { width: auto; min-width: 0; } .dose { white-space: normal; } .only { border: 1px solid #000; } }
</style>
