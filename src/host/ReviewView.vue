<script setup>
/*
 * Questions for clinical experts, as a form. Follows the rules for forms of the SHEENA kit: each question in three plain
 * parts, options with what each changes, a labelled suggestion with its source, a required note where an answer needs one,
 * "Explain this one to me first", points for information apart from the questions.
 * Answers stay in the reader's own browser until they send or download them.
 */
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { answered, asksFirst, blank, report, stamp, waiting } from './review.js'

const REPO = 'https://github.com/nbhakta82/aria-diseases'
const props = defineProps({ form: { type: Object, required: true } }) // one form for each disease: ReviewPage.vue
const form = props.form
const code = form.code || 'ALL', name = form.disease || 'leukemia'
const KEY = `aria-diseases-review-${code.toLowerCase()}-1`
const ROLES = ['Oncologist', 'Radiation oncologist', 'Surgeon', 'Pathologist', 'Nurse', 'Pharmacist', 'ARIA portal team', 'Other']

const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {} } catch { return {} } }
const saved = load()
const person = reactive({ name: '', role: '', ...saved.person })
const open = form.items.filter((i) => !i.settled)
const settled = form.items.filter((i) => i.settled) // a first answer was clear; they keep their numbers
const followups = open.filter((i) => i.followup)
const old = (i) => { const a = saved.answers?.[i.id]; return a && a.stamp !== stamp(i) && Boolean((a.pick ?? null) !== null || a.picks?.length || a.text) }
const changed = open.filter(old).map((i) => i.number) // asked in other words since: must be answered again
const answers = reactive(Object.fromEntries(form.items.map((i) => [i.id, { ...blank(i), ...(old(i) ? { comment: saved.answers[i.id].comment || '' } : saved.answers?.[i.id] || {}), stamp: stamp(i) }])))
const kept = ref(true)
watch([person, answers], () => { try { localStorage.setItem(KEY, JSON.stringify({ person, answers })); kept.value = true } catch { kept.value = false } }, { deep: true })

const route = useRoute()
const asked = Number(route.query.q)
const show = ref(asked ? 'all' : 'first')
const area = ref('')
const areas = [...new Set(open.map((i) => i.area))]
// What to look at first: the questions asked again, else those that matter most
const first = followups.length ? followups : open.filter((i) => i.matters)
const firstName = followups.length ? 'follow-up questions' : 'questions that matter most'
if (!first.length) show.value = 'all'
// Under "Not answered yet" a question stays in view while it is being answered; the list is made anew when the choice changes
const openAtChoice = ref(new Set())
watch(show, () => { openAtChoice.value = new Set(open.filter((i) => !answered(i, answers[i.id])).map((i) => i.id)) }, { immediate: true })
const visible = computed(() => open.filter((i) => (!area.value || i.area === area.value) && (show.value === 'all' || (show.value === 'first' ? first.includes(i) : openAtChoice.value.has(i.id)))))
const groups = computed(() => areas.map((a) => ({ a, items: visible.value.filter((i) => i.area === a) })).filter((g) => g.items.length))
const done = computed(() => open.filter((i) => answered(i, answers[i.id])).length)
const doneFirst = computed(() => first.filter((i) => answered(i, answers[i.id])).length)
const wishes = computed(() => open.filter((i) => asksFirst(i, answers[i.id])).length)
const remarks = computed(() => open.filter((i) => (answers[i.id].comment || '').trim()).length)
const ready = computed(() => done.value + wishes.value + remarks.value > 0 && person.name.trim() && person.role && !incomplete.value.length)
const incomplete = computed(() => open.filter((i) => waiting(i, answers[i.id])))
const byId = Object.fromEntries(form.items.map((i) => [i.id, i]))
const showSettled = ref(false)

const isPicked = (item, n) => (item.type === 'multi' ? answers[item.id].picks.includes(n) : answers[item.id].pick === n)
function pick(item, n, on = true) {
  const a = answers[item.id]
  if (item.type !== 'multi') { a.pick = n; return }
  if (n === 'none' || n === 'explain') a.picks = on ? [n] : []
  else a.picks = on ? [...a.picks.filter((x) => x !== 'none' && x !== 'explain'), n] : a.picks.filter((x) => x !== n)
}
const suggested = (item, n) => [item.recommended].flat().includes(n)
const extra = (item) => [...(item.type === 'multi' ? [{ n: 'none', text: 'None of these' }] : []), { n: 'other', text: 'Something else', note: 'Say what' }, { n: 'explain', text: 'Explain this one to me first', changes: 'This is not an answer. Send the form with this choice, and the explanation comes back to you the same way.' }]
const choices = (item) => [...item.options.map((o, n) => ({ ...o, n })), ...extra(item)]
const state = (item) => (answered(item, answers[item.id]) ? ['Answered', 'text-bg-success'] : asksFirst(item, answers[item.id]) ? ['Explanation requested', 'text-bg-warning'] : waiting(item, answers[item.id]) ? ['A note is needed', 'text-bg-warning'] : ['Not answered', 'text-bg-light border'])
const link = (to) => (to ? { path: to } : null)

async function goTo(id) {
  if (byId[id].settled) showSettled.value = true
  else if (!visible.value.some((i) => i.id === id)) { show.value = 'all'; area.value = '' }
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))
  const e = document.getElementById(`q-${id}`); e?.scrollIntoView({ block: 'start', behavior: 'instant' }); e?.focus({ preventScroll: true })
}

const openAsked = (n) => { const hit = form.items.find((i) => i.number === Number(n)); if (hit) setTimeout(() => goTo(hit.id), 150) } // after the page has scrolled to its top
onMounted(() => openAsked(asked))
watch(() => route.query.q, openAsked)

const message = ref('')
const text = () => report(form, person, answers, new Date())
async function copy() { try { await navigator.clipboard.writeText(text()); return true } catch { return false } }
function download() {
  const url = URL.createObjectURL(new Blob([text()], { type: 'text/plain;charset=utf-8' }))
  Object.assign(document.createElement('a'), { href: url, download: `${name}-review-${(person.name || 'answers').toLowerCase().replace(/[^a-z0-9]+/g, '-')}.txt` }).click()
  setTimeout(() => URL.revokeObjectURL(url), 10000)
  message.value = 'The file is in your downloads. Attach it to an email to Nickhill Bhakta, or to the person who invited you.'
}
async function send() {
  const title = `[review${code === 'ALL' ? '' : ` ${code}`}] ${person.name || 'Answers'}: ${done.value} of ${open.length} open questions`
  const address = (body) => `${REPO}/issues/new?${new URLSearchParams({ title, labels: 'comment', body })}`
  const full = address(text())
  if (full.length < 7500) { window.open(full, '_blank', 'noopener'); message.value = 'GitHub has opened in a new tab. Press "Submit new issue" there, or nothing is sent.'; return }
  const ok = await copy()
  if (!ok) { message.value = 'Your answers are too long to pass on by themselves. Use "Download my answers" and attach the file on GitHub or to an email.'; return }
  window.open(address('Please click here, delete this line, and paste (Ctrl+V, or Command+V on a Mac). Your answers have been copied.'), '_blank', 'noopener')
  message.value = 'Your answers have been copied. Paste them into the box on GitHub, then press "Submit new issue".'
}
function startAgain() {
  if (!window.confirm('Delete all your answers on this computer?')) return
  Object.assign(person, { name: '', role: '' })
  for (const i of form.items) Object.assign(answers[i.id], blank(i))
}

const infoAreas = [...new Set(form.information.map((i) => i.area))]
</script>

<template>
  <div class="ag-dis container review">
    <h1>Questions for clinical experts</h1>
    <p v-if="changed.length" class="alert alert-warning">The words of question {{ changed.join(', ') }} have changed since you answered. Please answer again.</p>
    <p class="s-lead"><template v-if="form.lead">{{ form.lead }} There are {{ form.items.length }} questions.</template><template v-else>The leukemia pages are a draft. In {{ form.items.length }} places the guideline and the team's course list differ, or the guideline leaves a point open.</template>{{ ' ' }}<template v-if="settled.length">{{ settled.length }} have an answer; <strong>{{ open.length }} {{ open.length === 1 ? 'is' : 'are' }} still open</strong>. </template>Please tell us what is right. You can answer as many or as few as you like.</p>

    <section class="s-card" aria-labelledby="how">
      <h2 id="how">How to answer</h2>
      <ol class="how">
        <li v-if="followups.length">Start with the <strong>{{ first.length }} follow-up questions</strong>. A first answer could be read in more than one way, so they are asked again more narrowly.</li>
        <li v-else-if="first.length">Start with the <strong>{{ first.length }} questions that matter most</strong>. They change what the most children would receive.</li>
        <li>Choose one answer, or several where the question says so. Where a source supports one, it is marked <span class="s-tag aria-amg">Suggested</span>. Nothing is chosen for you: please decide yourself.</li>
        <li>Not sure what is meant? Open "More information and an example", or choose "Explain this one to me first".</li>
        <li>At the end, send or download your answers. They are saved on this computer until then, so you can stop and come back.</li>
      </ol>
      <p class="s-note mb-3">Do not write anything about a real patient. Answers sent through GitHub are public, with your name. To answer in private, download them and send them by email.</p>
      <div class="who no-print"><div><label class="form-label" for="r-name">Your name</label><input id="r-name" v-model="person.name" class="form-control" autocomplete="name"></div>
        <div><label class="form-label" for="r-role">Your role</label><select id="r-role" v-model="person.role" class="form-select"><option value="">Select</option><option v-for="r in ROLES" :key="r">{{ r }}</option></select></div></div>
      <details class="mt-3"><summary>Words used in the questions</summary><dl class="words"><template v-for="w in form.words" :key="w.term"><dt>{{ w.term }}</dt><dd>{{ w.meaning }}</dd></template></dl></details>
    </section>

    <div class="bar no-print" role="group" aria-label="Which questions to show">
      <div><label class="form-label" for="r-show">Show</label><select id="r-show" v-model="show" class="form-select"><option v-if="first.length" value="first">The {{ first.length }} {{ followups.length ? 'follow-ups' : 'that matter most' }}</option><option value="all">All open questions ({{ open.length }})</option><option value="open">Not answered yet</option></select></div>
      <div><label class="form-label" for="r-area">Subject</label><select id="r-area" v-model="area" class="form-select"><option value="">All subjects</option><option v-for="a in areas" :key="a">{{ a }}</option></select></div>
      <p class="mb-0" role="status"><template v-if="first.length"><strong>{{ doneFirst }} of {{ first.length }}</strong> {{ followups.length ? 'follow-ups' : 'most important' }} answered, </template><strong>{{ done }} of {{ open.length }}</strong> {{ first.length ? 'in all' : 'answered' }}<template v-if="incomplete.length">; {{ incomplete.length }} need{{ incomplete.length === 1 ? 's' : '' }} a note</template><span v-if="!kept" class="d-block">This browser does not save. Download your answers before you leave.</span></p>
    </div>

    <p v-if="!visible.length" class="s-note">No question matches. <button type="button" class="btn btn-link" @click="show = 'all'; area = ''">Show all questions</button></p>

    <section v-for="{ a, items } in groups" :key="a" :aria-label="a">
      <h2 class="s-band">{{ a }}</h2>
      <article v-for="i in items" :id="`q-${i.id}`" :key="i.id" class="s-card question" tabindex="-1" :aria-labelledby="`t-${i.id}`">
        <div class="head"><h3 :id="`t-${i.id}`">{{ i.number }}. {{ i.title }} <span v-if="i.followup" class="s-tag cog">Follow-up</span></h3><span class="badge" :class="state(i)[1]">{{ state(i)[0] }}</span></div>
        <dl class="parts"><dt>What the tool does now</dt><dd>{{ i.now }}</dd><dt class="ask">What we ask you</dt><dd class="ask">{{ i.ask }}</dd><dt>What does not change</dt><dd>{{ i.same }}</dd></dl>

        <fieldset v-if="i.type !== 'longtext'"><legend class="visually-hidden">Your answer: {{ i.ask }}</legend>
          <div v-for="o in choices(i)" :key="o.n" class="choice" :class="{ on: isPicked(i, o.n), apart: o.n === 'explain' }">
            <input :id="`${i.id}-${o.n}`" class="form-check-input" :type="i.type === 'multi' ? 'checkbox' : 'radio'" :name="i.id" :checked="isPicked(i, o.n)" @change="pick(i, o.n, $event.target.checked)">
            <div><label :for="`${i.id}-${o.n}`"><strong>{{ o.text }}</strong> <span v-if="suggested(i, o.n)" class="s-tag aria-amg">Suggested</span></label>
              <span v-if="o.changes" class="d-block s-small s-muted">{{ o.changes }}</span>
              <div v-if="o.note && isPicked(i, o.n)" class="mt-2"><label class="form-label" :for="`${i.id}-${o.n}-note`">{{ o.note }} (required)</label><textarea :id="`${i.id}-${o.n}-note`" v-model="answers[i.id].notes[o.n]" class="form-control" rows="2" maxlength="1500"></textarea></div></div>
          </div>
        </fieldset>
        <div v-else class="mb-3"><label class="form-label" :for="`${i.id}-text`">Your answer</label><textarea :id="`${i.id}-text`" v-model="answers[i.id].text" class="form-control" rows="4" maxlength="3000"></textarea></div>

        <p class="s-small mb-2"><strong>{{ i.recommended === null ? 'Why we suggest nothing:' : i.sure ? 'Why we suggest this:' : 'Why we suggest this (the sources do not settle it):' }}</strong> {{ i.why }}</p>
        <details v-if="i.more || i.example"><summary>{{ [i.more && 'More information', i.example && 'an example'].filter(Boolean).join(' and ').replace(/^a/, 'A') }}</summary><p v-if="i.more" class="mt-2">{{ i.more }}</p><p v-if="i.example" class="s-note" :class="{ 'mt-2': !i.more }"><strong>Example.</strong> {{ i.example }}</p></details>
        <details><summary>Technical detail</summary><p class="mt-2 s-small s-muted">{{ i.detail }}</p></details>
        <details :open="Boolean(answers[i.id].comment)"><summary>Add a comment or a source</summary><label class="visually-hidden" :for="`${i.id}-comment`">Comment on question {{ i.number }}</label><textarea :id="`${i.id}-comment`" v-model="answers[i.id].comment" class="form-control mt-2" rows="2" maxlength="1500"></textarea></details>
        <p class="s-small mt-2 mb-0 no-print"><RouterLink v-if="link(i.to)" :to="link(i.to)" target="_blank">See it in the tool<span class="visually-hidden"> (new tab)</span></RouterLink><template v-if="i.linked.length"><span v-if="link(i.to)"> | </span>Goes together with <template v-for="(l, n) in i.linked" :key="l">{{ n ? ', ' : '' }}<button type="button" class="btn btn-link s-small" @click="goTo(l)">question {{ byId[l].number }}</button></template></template></p>
      </article>
    </section>
    <p v-if="show === 'first'" class="no-print"><button type="button" class="btn btn-outline-primary" @click="show = 'all'">Go on with the other {{ open.length - first.length }} open questions</button></p>

    <details v-if="settled.length" class="s-card" :open="showSettled" @toggle="showSettled = $event.target.open"><summary>Answered ({{ settled.length }})</summary>
      <ul class="s-list mt-2"><li v-for="i in settled" :id="`q-${i.id}`" :key="i.id" tabindex="-1"><strong>{{ i.number }}. {{ i.title }}.</strong> Answered {{ i.settled }}. <RouterLink v-if="link(i.to)" :to="link(i.to)" target="_blank">See it in the tool<span class="visually-hidden">, question {{ i.number }} (new tab)</span></RouterLink></li></ul>
      <p class="s-small mt-2 mb-0">If one of these needs to be looked at again, tell Nickhill Bhakta.</p>
    </details>

    <section class="s-card no-print" aria-labelledby="send">
      <h2 id="send">Send your answers</h2>
      <p>You have answered {{ done }} of {{ open.length }} open questions<template v-if="wishes">, and asked for an explanation of {{ wishes }}</template>. Unanswered questions are sent as "not answered"; that is fine.</p>
      <p v-if="incomplete.length" class="s-note warn">A note is still needed for <template v-for="(i, n) in incomplete" :key="i.id">{{ n ? ', ' : '' }}<button type="button" class="btn btn-link" @click="goTo(i.id)">question {{ i.number }}</button></template>.</p>
      <p v-if="!person.name || !person.role" class="s-note">Please fill in your name and role at the top of the page, so that we know whose answers these are.</p>
      <div class="d-flex flex-wrap gap-2"><button type="button" class="btn btn-primary" :disabled="!ready" @click="download">Download my answers, to send by email</button><button type="button" class="btn btn-outline-primary" :disabled="!ready" @click="send">Send through GitHub (public)</button><button type="button" class="btn btn-link ms-auto" @click="startAgain">Delete my answers</button></div>
      <p role="status" class="mt-2 mb-0">{{ message }}</p>
      <p class="s-small s-muted mt-2 mb-0">Your answers do not change the tool by themselves. The director of ARIA reads all of them and decides, and each change says where it comes from.</p>
    </section>

    <section class="s-card" aria-label="Background"><h2>For information: nothing to answer here</h2>
      <details><summary>Already decided ({{ form.decided.length }})</summary><ul class="s-list mt-2"><li v-for="d in form.decided" :key="d.what"><strong>{{ d.what }}</strong> {{ d.why }}</li></ul></details>
      <details><summary>Points to know about the guidelines ({{ form.information.length }})</summary><template v-for="a in infoAreas" :key="a"><h3 class="mt-3">{{ a }}</h3><ul class="s-list"><li v-for="p in form.information.filter((x) => x.area === a)" :key="p.text">{{ p.text }}</li></ul></template></details>
    </section>
  </div>
</template>

<style scoped>
.how { padding-left: 1.25rem; } .how li { margin-bottom: .4rem; }
.who { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr)); max-width: 46rem; }
.words { margin: .75rem 0 0; } .words dt { font-weight: 600; } .words dd { margin: 0 0 .5rem; }
.bar { display: flex; flex-wrap: wrap; gap: 1rem; align-items: end; background: #fff; border-top: 4px solid var(--s-primary); border-radius: .25rem; box-shadow: 0 .2rem .4rem #00000026; padding: 1rem 1.25rem; margin-bottom: 1.5rem; } .bar > div { flex: 1 1 14rem; max-width: 22rem; } .bar p { padding-bottom: .4rem; }
.question { padding: 1.5rem; scroll-margin-top: 1rem; } .question:focus { outline: none; }
.head { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; } .head .badge { flex: none; }
.parts { display: grid; grid-template-columns: 12rem minmax(0, 1fr); gap: .5rem 1rem; margin: .5rem 0 1rem; } .parts dt { font-weight: 600; color: var(--s-muted); } .parts dd { margin: 0; max-width: 46rem; } .parts .ask { font-weight: 600; color: var(--s-dark); padding-block: .35rem; } .parts dd.ask { font-size: 1.2rem; line-height: 1.35; }
.choice { display: flex; gap: .75rem; border: 1px solid var(--s-line); border-radius: .35rem; padding: .65rem .9rem; margin-bottom: .5rem; } .choice.on { border-color: var(--s-primary); background: var(--s-lilac-soft); box-shadow: inset 0 0 0 1px var(--s-primary); } .choice > div { flex: 1; min-width: 0; } .choice.apart { margin-top: 1rem; border-style: dashed; } .choice input { flex: none; margin-top: .2rem; } .choice label { cursor: pointer; }
details { margin-bottom: .5rem; } summary { font-weight: 600; color: var(--s-link); min-height: 44px; display: flex; align-items: center; cursor: pointer; } summary::before { content: '+'; width: 1.25rem; font-weight: 800; } details[open] > summary::before { content: '\2212'; }
@media (max-width: 767.98px) { .parts { grid-template-columns: minmax(0, 1fr); gap: .15rem; } .parts dd { margin-bottom: .6rem; } .question { padding: 1rem; } }
</style>
