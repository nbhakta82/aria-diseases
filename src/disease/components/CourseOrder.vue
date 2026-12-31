<script setup>
/* One course: when to start, doses for the patient, days, conditions and the guideline's own notes. */
import { computed, inject, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { PAGES } from '../index.js'
import { calendarOf, statedDoses, timesADay } from '../engine/days.js'
import { ageGate, statesAge } from '../engine/ages.js'
import { dependsOnAge, doseFor, readPatient } from '../engine/dose.js'
import { relatedTo } from '../engine/related.js'
import PlanNotes from './PlanNotes.vue'
import RelatedLinks from './RelatedLinks.vue'
import RetiredPlan from './RetiredPlan.vue'
import RichText from './RichText.vue'
const props = defineProps({ plan: { type: Object, required: true }, course: { type: Object, required: true }, position: { type: Number, required: true } })
const data = inject('disease-data')
const { options } = inject(PAGES)
const route = useRoute()
const input = inject('disease-patient')
const facts = computed(() => props.plan.courseFacts[props.position - 1])
const read = computed(() => readPatient(input))
// A rule of the disease for severe acute malnutrition (disease.json, malnutrition) that holds for this plan's stratum and approach
const rule = computed(() => (data.value.disease.malnutrition || []).find((m) => m.strata.includes(props.plan.stratum) && (!m.approaches || m.approaches.includes(props.plan.branches[0]?.backbone))) || null)
const NEEDS = { height: 'height', weight: 'weight', age: 'age', days: 'the age in days' }
// Doses only for a child who fits the plan. After the first birthday the next course follows the plan for older children (guideline page 127)
const began = ref(false)
const diagnosed = computed(() => (props.position === 1 ? props.plan.branches[0]?.ageAtDiagnosis : ''))
// Every age limit the plan states is asked about when the age typed in does not meet it (engine/ages.js)
const gate = computed(() => ageGate({ plan: props.plan, course: props.course, n: props.position - 1, ageMonths: read.value.patient.ageMonths, disease: data.value.disease, courses: data.value.courses, branches: data.value.branches }))
// The Age box is asked for only where something on this course depends on the age: a dose, or an age limit of the plan
const usesAge = computed(() => gate.value.needsAge || statesAge({ plan: props.plan, course: props.course, n: props.position - 1 }) || Boolean(props.course.infant) || props.course.rows.some((r) => dependsOnAge(r, { disease: data.value.disease, infant: Boolean(props.course.infant) })))
const confirmed = ref([])
const open = computed(() => gate.value.questions.filter((q) => !confirmed.value.includes(q.key)))
const who = computed(() => (props.plan.ageLimits || gate.value.questions.length ? (props.plan.cards.find((c) => c.code === 'E1' || c.title === 'Evaluation')?.cardDescription || '').split('Eligibility: ')[1] : ''))
const misfit = computed(() => {
  const age = read.value.patient.ageMonths
  if (age === null) return ''
  if (gate.value.young) return 'Not for this age: see above'
  if (props.course.infant && age >= 12 && !began.value) return 'Not for a course that starts after the first birthday'
  if (/^</.test(diagnosed.value) && age >= 120 || /^≥/.test(diagnosed.value) && age < 120) return `This plan is for age ${diagnosed.value} at diagnosis`
  return open.value.length ? 'Confirm the age above' : ''
})
const words = (r) => (r.when || []).map((w) => w.replace(/(,? administer)?:$/, ''))
const rows = computed(() => props.course.rows.map((r) => {
  const dose = misfit.value && !r.omit && r.drug !== 'crt' ? { none: misfit.value } : doseFor(r, { infant: Boolean(props.course.infant), patient: read.value.patient, disease: data.value.disease, malnutrition: rule.value })
  // A plan with an age limit gives nothing before the age is known
  if (gate.value.needsAge && read.value.patient.ageMonths === null && (!dose.none || dose.none === 'See the dosage')) return { ...r, result: { needs: [...new Set([...(dose.needs || []), 'age'])] }, when: words(r) }
  return { ...r, result: dose, when: words(r) }
}))
const reviews = computed(() => [...facts.value.reviewNotes, ...props.plan.reviewNotes.filter((r) => r.onOrders && !(r.principalOnly && props.plan.alternatives.includes(props.plan.regimens[props.position - 1])))])
const underReview = computed(() => Boolean(gate.value.review) || reviews.value.some((r) => !r.heading))
const notes = computed(() => (props.course.notes || []).filter((n, k, all) => all.findIndex((x) => x.text === n.text && x.when.join() === n.when.join()) === k))
const whole = computed(() => !/Part|III|Cycles/.test(props.course.name))
const lasts = computed(() => parseInt(props.course.length, 10) || (whole.value && facts.value.phaseDays) || 0)
const calendar = computed(() => calendarOf(props.course, lasts.value))
const showCalendar = ref(false)
const weeks = computed(() => { const out = []; for (let i = 0; i < calendar.value.days.length; i += 7) out.push(calendar.value.days.slice(i, i + 7)); return out })
const lines = (days) => calendar.value.lines.filter((l) => days.some((d) => l.on.has(d)))
const starred = computed(() => weeks.value.some((days) => lines(days).some((l) => l.row.when || l.row.limit || l.row.omitIf)))
const unnumbered = computed(() => calendar.value.lines.filter((l) => l.words))
// A day has one mark: how often in the day stands beside the drug
const times = computed(() => new Map(calendar.value.lines.map((l) => [l.row.sNo, timesADay(l.row, rows.value.find((r) => r.sNo === l.row.sNo)?.result.perDay)])))
const rounded = computed(() => props.course.rows.some((r) => r.round))
const related = computed(() => relatedTo(data.value.disease, [props.course]))
// "Next" never leads from one regimen into another: they are choices
const regimen = computed(() => props.plan.regimens[props.position - 1])
const own = computed(() => props.plan.regimens.map((r, i) => (r === regimen.value ? i : -1)).filter((i) => i >= 0))
// Where the drug table points to an appendix: the cards of this regimen that hold those appendices
const guides = computed(() => (regimen.value ? props.plan.cards.filter((c) => (c.regimen === regimen.value || c.forRegimens?.includes(regimen.value)) && !c.courses.length && c.viewDetails === 'Y').map((c) => ({ code: c.code, title: c.title, to: { name: 'disease-treatment', params: { cancer: route.params.cancer, id: props.plan.id, course: '' }, query: { details: c.code, ...(props.plan.alternatives.includes(regimen.value) ? { regimen: regimen.value } : {}) } } })) : []))
const called = (at) => props.plan.courseFacts[at]?.label || data.value.courses.get(props.plan.courses[at])?.name
const title = computed(() => called(props.position - 1))
const near = (n) => { const at = props.position - 1 + n; const id = own.value.includes(at) ? props.plan.courses[at] : null; return id ? { name: called(at), to: { name: 'disease-treatment', params: { cancer: route.params.cancer, id: props.plan.id, course: props.position + n } } } : null }
const startWords = (r) => (props.course.infant && r.start.infant ? `${[r.start.infant].flat().join('-')} mg/kg` : `${[r.start.amount].flat().join('-')} mg/m²`)
const fields = [['height', 'Height (cm)'], ['weight', 'Weight (kg)']]
const young = computed(() => Number(input.years || 0) === 0 && Number(input.months || 0) === 0 && (input.years !== '' || input.months !== ''))
watch(young, (now) => { if (!now) input.days = '' }) // what is no longer on the screen must not come back
// What was confirmed was about this child: another age, height or weight can be another child
watch(() => [input.years, input.months, input.height, input.weight], () => { confirmed.value = []; began.value = false })
const tooOld = computed(() => props.course.infant && read.value.patient.ageMonths >= 12)
// On paper the fields are gone: say for which child these doses are
const measured = computed(() => { const p = read.value.patient; const age = ['years', 'months', 'days'].filter((k) => p[k] !== null).map((k) => `${p[k]} ${k}`).join(' '); return [p.height && `Height ${p.height} cm`, p.weight && `weight ${p.weight} kg`, age && `age ${age}`, p.bsa && `BSA ${p.bsa} m²`, p.sam && rule.value && `${rule.value.short || 'severe acute malnutrition'}: doses reduced by ${rule.value.factor[1] - rule.value.factor[0]}/${rule.value.factor[1]}`].filter(Boolean).join(', ').replace(/(.)$/, '$1.') || 'No measurements entered: no doses calculated.' })
// Sheets of paper get separated: each one says what it belongs to
const sheet = computed(() => `${props.plan.id}, ${regimen.value ? `${regimen.value}, ` : ''}${title.value}. ${measured.value} ${data.value.reviewLine}${underReview.value ? ' Part of this course is under review: see the first sheet.' : ''}`)
function clear() { for (const k of Object.keys(input)) input[k] = '' } // the tick for severe acute malnutrition too
</script>
<template>
  <div class="s-section-head"><h2>Treatment Order: {{ title }} <span class="s-small s-muted">(<template v-if="facts.open">block {{ own.indexOf(position - 1) + 1 }} of a sequence that may be repeated</template><template v-else>{{ own.indexOf(position - 1) + 1 }} of {{ own.length }}</template><template v-if="regimen"> of {{ regimen }}</template>, {{ plan.id }})</span></h2></div>
  <RetiredPlan :plan="plan" />
  <!-- A plan that is not to be used gives nothing to prescribe from: no doses, days, calendar or comments -->
  <template v-if="!plan.retired">
  <dl v-if="facts.criteria || course.length || facts.phaseDays" class="facts"><div v-if="facts.criteria"><dt>Criteria to start:</dt> <dd><RichText :text="facts.criteria" /></dd></div><div v-if="course.length"><dt>Cycle length:</dt> <dd>{{ course.length }}</dd></div><div v-else-if="facts.phaseDays"><dt>{{ course.phase }}{{ course.phase === course.name ? '' : ' in all' }}:</dt> <dd>{{ facts.phaseDays }} days</dd></div></dl>
  <p v-if="who" class="s-small"><strong>{{ plan.id }} is for:</strong> <RichText :text="who" /></p>
  <PlanNotes :notes="reviews" />
  <div v-if="tooOld" class="s-note warn"><p><strong>12 months or older.</strong> The guideline changes to doses by body surface area with the start of the next course: use the plan for 12 months or older from then on. Within a course nothing changes (page 127), also not pegaspargase.</p><label class="form-check"><input v-model="began" type="checkbox" class="form-check-input"> <span class="form-check-label">This course began before the first birthday</span></label></div>

  <p v-if="gate.young" class="s-note error" role="alert"><strong>Not for this patient.</strong> {{ gate.young }}. No doses are calculated.</p>
  <p v-if="gate.review" class="s-note warn"><strong>Under review.</strong> {{ gate.review }}</p>
  <div v-for="q in gate.questions" :key="q.key" class="s-note error age-question"><p><strong>{{ q.title }}</strong> {{ q.text }}</p><label class="form-check"><input v-model="confirmed" type="checkbox" class="form-check-input" :value="q.key"> <span class="form-check-label">{{ q.confirm }}</span></label></div>

  <p class="d-none d-print-block">{{ measured }}</p>
  <p v-if="!data.reviewLine" class="d-none d-print-block sign">Prescribed by <span></span> Signature <span></span> Date <span></span></p>
  <section aria-labelledby="calc" class="d-print-none"><h3 id="calc" class="caps">Dosage calculations</h3>
    <div class="fields"><div v-for="[k, label] in fields" :key="k"><label class="needed" :for="`p-${k}`">{{ label }}</label><input :id="`p-${k}`" v-model="input[k]" class="form-control" type="text" inputmode="decimal" autocomplete="off"></div>
      <fieldset v-if="usesAge"><legend>Age</legend><div><label for="p-years">Years</label><input id="p-years" v-model="input.years" class="form-control" type="text" inputmode="numeric" autocomplete="off"></div><div><label for="p-months">Months</label><input id="p-months" v-model="input.months" class="form-control" type="text" inputmode="numeric" autocomplete="off"></div><div v-if="young"><label for="p-days">Days</label><input id="p-days" v-model="input.days" class="form-control" type="text" inputmode="numeric" autocomplete="off"></div></fieldset></div>
    <p v-for="p in read.problems" :key="p" class="s-note warn" role="alert">{{ p }}</p>
    <div v-if="rule" class="sam"><label class="form-check"><input id="p-sam" v-model="input.sam" class="form-check-input" type="checkbox"> <strong>{{ rule.label }}</strong></label>
      <p class="s-small s-muted">{{ rule.define }} (Guideline page {{ rule.guidelinePage }})</p>
      <template v-if="input.sam"><p class="s-small"><strong>{{ rule.text }}</strong> {{ rule.resume }}</p><p class="s-small">{{ rule.recheck }}</p><ul class="s-small"><li v-for="x in rule.recovery" :key="x">{{ x }}</li></ul></template></div>
    <div class="result" role="status"><p><span>BMI:</span> <strong>{{ read.patient.bmi ? `${read.patient.bmi.toFixed(1)} kg/m²` : 'enter height and weight' }}</strong></p><p><span>Mosteller BSA:</span> <strong>{{ read.patient.bsa ? `${read.patient.bsa.toFixed(2)} m²` : 'enter height and weight' }}</strong></p></div>
    <p v-if="input.height || input.weight || input.years || input.months" class="clear"><button type="button" class="btn btn-sm btn-outline-primary" @click="clear">Clear</button></p>
    <p v-if="course.infant" class="s-small">{{ data.disease.infantRule.text }} (Guideline page {{ data.disease.infantRule.guidelinePage }})</p>
  </section>

  <section v-if="course.evaluations.length" aria-labelledby="evals"><h3 id="evals" class="caps">Recommended evaluations</h3><p v-for="e in course.evaluations" :key="e"><RichText :text="e" /></p></section>

  <section aria-labelledby="doses"><h3 id="doses" class="caps">Dosage recommendations</h3>
    <div class="table-scroll" tabindex="0" role="region" aria-label="Drugs, doses and days"><table class="s-table doses" role="table"><thead role="rowgroup"><tr class="d-none d-print-table-row"><th colspan="5">{{ sheet }}</th></tr><tr role="row"><th scope="col" role="columnheader">Drug</th><th scope="col" role="columnheader">Calculated Dose</th><th scope="col" role="columnheader">Dosage</th><th scope="col" role="columnheader">Route</th><th scope="col" role="columnheader">Days</th></tr></thead>
      <tbody role="rowgroup"><tr v-for="r in rows" role="row" :key="r.sNo" :class="{ omit: r.omit }"><th scope="row" role="rowheader">{{ r.drugName }}<span v-if="r.when.length" class="only"><strong>Only if:</strong> <RichText :text="r.when.join('; ')" /></span><span v-if="r.omitIf" class="only"><strong>Omit if:</strong> <RichText :text="r.omitIf" /></span><span v-if="r.limit && r.limit !== 'only'" class="only"><strong>Only:</strong> <RichText :text="r.limit" /></span></th>
        <td role="cell" data-label="Calculated Dose"><template v-if="r.result.text"><template v-if="r.result.start && !r.result.start.if"><strong class="d-block">Start: {{ r.result.start.text }}</strong><span class="d-block s-small s-muted mb-1">{{ r.result.start.how }}</span><span class="d-block">Goal, only if tolerated:</span></template><strong :class="{ dose: r.result.text.length < 24 }">{{ r.result.text }}</strong><span class="d-block s-small s-muted">{{ r.result.how }}</span><span v-if="r.result.start?.if" class="d-block s-small mt-1">This is the goal. {{ r.result.start.if }}, consider starting at <strong>{{ r.result.start.text }}</strong></span></template><span v-else-if="r.result.needs" class="s-small s-muted">Enter {{ r.result.needs.map((n) => NEEDS[n]).join(' and ') }}</span><span v-else class="s-small">{{ r.result.none }}</span></td>
        <td role="cell" data-label="Dosage"><span :class="{ dose: r.drugdose.length < 24 }"><RichText :text="r.drugdose" /></span><span v-if="r.frequency && r.frequency !== 'once a week' && !(r.divideAbove && r.result.perDay === 2)" class="d-block s-small">{{ r.frequency }}</span><span v-if="r.start" class="d-block s-small">Goal. {{ r.start.if ? `${r.start.if}, consider starting` : 'Start' }} at {{ startWords(r) }}, then escalate only if tolerated, by blood counts</span><span v-for="i in r.instructions || []" :key="i" class="d-block s-small"><RichText :text="i.replace(/FATAL[^.]*\.?/, '**$&**')" /></span><span v-if="r.max" class="d-block s-small">maximum {{ r.max.amount }} {{ r.max.unit }}{{ r.max.perDay ? ' a day' : '' }}</span></td>
        <td role="cell" data-label="Route">{{ r.route }}</td><td role="cell" data-label="Days"><RichText :text="r.days" /><span v-if="r.total" class="d-block s-small">{{ r.total }}</span></td></tr></tbody></table></div>
    <p class="s-small s-muted">Calculated doses are not rounded to tablets or vials<template v-if="rounded">, except where the guideline states a rounding rule, as shown</template>, and not adjusted for kidney or liver function. Check every dose yourself.</p>
    <p v-if="guides.length" class="d-print-none"><strong>{{ regimen }}:</strong> <template v-for="(g, k) in guides" :key="g.code">{{ k ? ' | ' : '' }}<RouterLink :to="g.to">{{ g.title }}</RouterLink></template></p>
  </section>

  <section v-if="notes.length || course.comments.length" aria-labelledby="notes"><h3 id="notes" class="caps">Additional comments</h3><ul class="s-list"><li v-for="(n, k) in notes" :key="k"><template v-if="n.when.length"><strong><RichText :text="n.when.join(' ')" /></strong>{{ ' ' }}</template><RichText :text="n.text" /></li><li v-for="c in course.comments" :key="c"><RichText :text="c" /></li></ul></section>

  <section v-if="weeks.length" class="s-fold mt-4"><h3><button id="cal" type="button" :aria-expanded="showCalendar" aria-controls="cal-body" @click="showCalendar = !showCalendar">Calendar<i class="fas" :class="showCalendar ? 'fa-minus' : 'fa-plus'" aria-hidden="true"></i></button></h3>
    <div v-show="showCalendar" id="cal-body" class="s-fold-body"><p class="s-small mb-1">Planned days of this course{{ lasts ? '' : ', to its last drug' }}.<template v-if="underReview">{{ ' ' }}<strong>Something about this course is under review: see the top of the page.</strong></template></p>
    <div class="table-scroll" tabindex="0" role="region" aria-label="Calendar"><table class="s-table calendar"><thead class="sheet"><tr><th colspan="8">{{ sheet }}</th></tr></thead><template v-for="(days, w) in weeks" :key="w"><tbody><tr class="week"><th scope="col">Day</th><th v-for="d in days" :key="d" scope="col">{{ d }}</th><td v-for="x in 7 - days.length" :key="`x${x}`"></td></tr><tr v-if="!lines(days).length"><td :colspan="8" class="rest">No drugs with a fixed day</td></tr><tr v-for="l in lines(days)" :key="l.row.sNo"><th scope="row">{{ l.row.drugName }}<span v-if="l.row.when || l.row.limit || l.row.omitIf" title="Only under a condition: see the table above">*</span><template v-if="times.get(l.row.sNo)">{{ ' ' }}<span class="d-block s-small fw-normal">{{ times.get(l.row.sNo) }}</span></template></th><td v-for="d in days" :key="d"><template v-if="l.on.has(d)"><span class="dot" aria-hidden="true">●</span><span class="visually-hidden">planned</span></template><template v-else-if="l.row.goesOn && l.on.size && d === Math.max(...l.on) + 1"><span aria-hidden="true">→</span><span class="visually-hidden">goes on</span></template></td><td v-for="x in 7 - days.length" :key="`x${x}`"></td></tr></tbody></template></table></div>
    <p v-for="l in calendar.lines.filter((x) => x.row.goesOn)" :key="`on${l.row.sNo}`" class="s-small mb-1 goes-on"><strong>→ {{ l.row.drugName }} goes on.</strong> <template v-if="statedDoses(l.row)">The order states {{ statedDoses(l.row) }}: see the dosage in the table above.</template><template v-else>The guideline gives no last day: see the dosage in the table above.</template></p>
    <p v-if="starred" class="s-small mb-1">* Only under a condition, or only in some cycles: see the table above.</p>
    <p v-for="l in unnumbered" :key="l.row.sNo" class="s-small mb-1"><strong>{{ l.row.drugName }}<template v-if="times.get(l.row.sNo)">, {{ times.get(l.row.sNo) }}</template>:</strong> <RichText :text="l.words" /><template v-for="i in (l.row.instructions || []).filter((i) => /only when/.test(i)).slice(-1)" :key="i">. <RichText :text="i" /></template></p></div>
  </section>

  <div class="s-grid mt-3"><section v-if="facts.footnoteTexts.length" class="s-card notes"><p class="d-none d-print-block s-small">{{ sheet }}</p><details open><summary>Notes of the guideline ({{ facts.footnoteTexts.length }})</summary><ul class="s-list mt-2"><li v-for="f in facts.footnoteTexts" :key="f"><RichText :text="f" /></li></ul></details></section><RelatedLinks :links="related" /></div>
  <nav class="next d-print-none" aria-label="Courses"><RouterLink v-if="near(-1)" :to="near(-1).to">Previous: {{ near(-1).name }}</RouterLink><RouterLink v-if="near(1)" class="ms-auto" :to="near(1).to">Next: {{ near(1).name }}</RouterLink></nav>
  <p class="s-small s-muted">{{ plan.id }}, course {{ course.id }}. Source: {{ data.disease.guideline.name }}, version {{ data.disease.guideline.version }}, page{{ (course.guidelinePages || []).length > 1 ? 's' : '' }} {{ (course.guidelinePages || []).join(', ') }}. {{ data.reviewLine }}</p>
  </template>
</template>
<style scoped>
.facts { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .25rem 2rem; padding: .6rem .75rem; margin-bottom: 2rem; background: #93959833; } .facts dt, .facts dd { display: inline; margin: 0; } .facts dt { font-weight: 600; }
.caps { color: #712d91; text-transform: uppercase; } .ag-dis h3.caps { margin: 3rem 0 1.5rem; } .ag-dis h3#calc { margin-top: 0; } .needed::after { content: ' *'; content: ' *' / ''; color: #c12026; }
.fields { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem 1.5rem; } .ag-dis .fields fieldset { margin: 0; } .fields label { font-weight: 400; margin: 0; } .fields input { width: 6.25rem; } .fields fieldset { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem .75rem; } .fields legend { float: left; width: auto; margin: 0; font-size: 1rem; font-weight: 600; } .fields fieldset label { font-weight: 400; } .fields fieldset input { width: 5rem; }
.fields > div, .fields fieldset > div { display: flex; align-items: center; gap: .5rem; }
.result { display: grid; gap: .25rem; margin: 1.5rem 0 1rem; padding: .5rem; border: 2px solid #fac013; background: #fff; } .result p { display: flex; justify-content: space-between; gap: 1rem; margin: 0; line-height: 1.5; } .result strong { font-weight: 800; text-align: right; } .clear { text-align: right; }
.dose { white-space: nowrap; }
.only { display: block; margin-top: .2rem; padding: .15rem .45rem; border-left: 3px solid #ec7c35; background: #fef2cf; font-size: .9rem; font-weight: 400; } .omit { opacity: .75; } .omit th { text-decoration: line-through; }
.doses th[scope='row'] { min-width: 12rem; } .doses td { min-width: 5rem; } .calendar td, .calendar .week th { width: 2.75rem; text-align: center; } .calendar th:first-child { min-width: 11rem; text-align: left; } .s-table.calendar .week { break-after: avoid; } .calendar .week > * { background: #e3eed9; } .calendar td.rest { width: auto; color: #495057; text-align: left; } .dot { color: #712d91; font-size: 1rem; line-height: 1; }
.next { display: flex; flex-wrap: wrap; gap: .5rem 1rem; margin: 1.5rem 0; }
@media (max-width: 991.98px) { .doses th[scope='row'], .doses thead th:first-child, .calendar th:first-child { position: sticky; left: 0; z-index: 1; border-right: 1px solid #ced4da; } .doses tbody th[scope='row'], .calendar tbody th[scope='row'] { background: #fff; } .doses thead th:first-child { background: #e2eedb; } }
@media (max-width: 575.98px) { .calendar th:first-child { min-width: 8.5rem; } }
/* On a phone and beside the dark panel of a tablet each drug is a block: its dose, route and days are read together, without scrolling */
@media screen and (max-width: 991.98px) { .doses, .doses tbody, .doses tr { display: block; } .doses thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); } .doses tbody tr { border-bottom: 2px solid #71ab45; padding-bottom: .5rem; margin-bottom: .75rem; } .doses tbody th[scope='row'] { display: block; position: static; border: 0; background: #e2eedb; font-size: 1rem; } .doses tbody td { display: grid; grid-template-columns: 6.5rem minmax(0, 1fr); border-bottom: 1px solid #e9ecef; } .doses tbody td::before { content: attr(data-label); grid-row: 1 / span 20; color: #495057; font-weight: 600; } .doses tbody td > * { grid-column: 2; } }
@media (min-width: 992px) { .result, .clear { width: 57%; } .doses thead th:nth-child(2) { width: 24%; } }
.notes summary { font-size: 1.2rem; font-weight: 600; }
.sign span { display: inline-block; width: 9rem; margin-right: 1rem; border-bottom: 1px solid #000; }
.sheet { display: none; }
@media print { .sheet { display: table-header-group; } .dot { color: #000; } .doses th[scope='row'], .calendar th:first-child { position: static; min-width: 0; } .doses td, .calendar td, .calendar .week th { width: auto; min-width: 0; } .dose { white-space: normal; } .only { border: 1px solid #000; } }
</style>
