// The files show what is stored; only the page shows what the clinician sees. Opens every plan and every course in a browser.
// npm run build && npm run e2e:plans
import { readdirSync, readFileSync } from 'node:fs'
import { chromium } from 'playwright'
import { earliestDays } from '../src/disease/engine/ages.js'
import { readDisease } from '../src/disease/engine/documents.js'
import { dependsOnAge, doseFor, readPatient } from '../src/disease/engine/dose.js'
import { units } from '../src/disease/engine/text.js'
import { reporter, serve } from './server.mjs'

const read = (f) => JSON.parse(readFileSync(f, 'utf8'))
const { ok, end } = reporter()
const site = await serve()
const browser = await chromium.launch()
const page = await (await browser.newContext()).newPage()
const errors = []
page.on('pageerror', (e) => errors.push(e.message))
const flat = (t) => units(t).replace(/[\^*~\s²]/g, '').replace(/m2/g, 'm')
for (const code of readdirSync('content')) {
  const disease = read(`content/${code}/disease.json`)
  const data = readDisease(disease, Object.fromEntries(readdirSync(`content/${code}`).filter((f) => f.startsWith(`${code}_`)).map((f) => [f.replace('.json', ''), read(`content/${code}/${f}`)])))
  const wrong = []
  let courses = 0, rows = 0
  const visit = async (path, heading) => {
    await page.goto(`${site.url}#/${disease.slug}/treatment-plan/${path}`)
    await page.locator('h2', { hasText: heading }).first().waitFor({ timeout: 10000 }).catch(() => wrong.push(`${path}: does not open`))
    const text = await page.locator('.ag-dis').innerText()
    if (/undefined|NaN|\[object|null/.test(text)) wrong.push(`${path}: ${text.match(/.{0,30}(undefined|NaN|\[object|null).{0,30}/)[0]}`)
    return text
  }
  for (const plan of data.plans.values()) {
    const text = await visit(plan.id, 'Treatment Summary')
    if (!text.includes(`Treatment Summary: ${plan.id}`)) wrong.push(`${plan.id}: another plan is shown`)
    if (text.includes('Not to be used.') !== Boolean(plan.retired)) wrong.push(`${plan.id}: the warning "Not to be used" is ${plan.retired ? 'missing' : 'there by mistake'}`)
    if (plan.retired) {
      // Nothing to prescribe from: no course buttons on the summary, no doses on any course
      if (await page.locator('a.course').count()) wrong.push(`${plan.id}: course buttons on a plan that is not to be used`)
      for (const [n, id] of plan.courses.entries()) {
        const order = await visit(`${plan.id}/${n + 1}`, `Treatment Order: ${data.courses.get(id).name}`)
        if (!order.includes('Not to be used.') || await page.locator('table.doses, table.calendar').count()) wrong.push(`${plan.id}/${n + 1}: doses on a plan that is not to be used`)
      }
      continue
    }
    // One regimen is shown at a time: the principal one, then each alternative by its own address
    let buttons = await page.locator('a.course').count()
    for (const r of plan.alternatives) {
      await page.goto(`${site.url}#/${disease.slug}/treatment-plan/${plan.id}?regimen=${encodeURIComponent(r)}`)
      await page.getByRole('button', { name: 'View principal chemotherapy' }).waitFor()
      const own = await page.locator('a.course').count()
      if (own !== plan.regimens.filter((x) => x === r).length) wrong.push(`${plan.id}, ${r}: ${own} buttons`)
      buttons += own
    }
    if (buttons !== plan.courses.length) wrong.push(`${plan.id}: ${plan.courses.length} courses, but ${buttons} buttons`)
    for (const [n, id] of plan.courses.entries()) {
      const course = data.courses.get(id)
      await visit(`${plan.id}/${n + 1}`, `Treatment Order: ${plan.courseFacts[n].label || course.name}`)
      const limits = plan.ageLimits
      // A later course needs a child old enough to have had the courses before it (engine/ages.js)
      const need = code === 'ALL' ? 0 : Math.ceil(earliestDays(plan, data.courses, n) / 30.4375)
      const months = limits && Math.max(limits.below ? Math.min(limits.below - 6, (limits.from || 0) + 60) : limits.from + 60, limits.from || 0, need)
      const child = course.infant ? { height: 66, weight: 7.5, years: 0, months: 7 } : plan.courseFacts[n].ageCap ? { height: 57, weight: 5, years: 0, months: Math.max(2, need) } : limits ? { ...(months < 24 ? { height: 80, weight: 10 } : months < 60 ? { height: 100, weight: 15 } : months < 120 ? { height: 128, weight: 26 } : { height: 160, weight: 50 }), years: Math.floor(months / 12), months: months % 12 } : /^≥10/.test(plan.branches[0].ageAtDiagnosis || '') ? { height: 150, weight: 42, years: 12, months: '' } : { height: 128, weight: 26, years: 8, months: '' }
      // The Age box is on the page only where a dose depends on the age or the plan states an age limit (CourseOrder.vue, usesAge)
      const hasAge = (await page.getByLabel('Years', { exact: true }).count()) > 0
      if (!hasAge && course.rows.some((r) => dependsOnAge(r, { disease, infant: Boolean(course.infant) }))) wrong.push(`${plan.id}/${n + 1}: a dose depends on the age, but there is no Age box`)
      for (const [label, value] of [['Height (cm)', child.height], ['Weight (kg)', child.weight], ...(hasAge ? [['Years', child.years], ['Months', child.months]] : [])]) await page.getByLabel(label, { exact: true }).fill(String(value))
      const typed = hasAge ? child : { height: child.height, weight: child.weight }  // what the reader could type
      // An age limit that this child does not meet is asked about: confirm it, to compare the doses
      for (const box of await page.locator('.age-question input').all()) await box.check()
      const seen = await page.locator('table.doses tbody tr').evaluateAll((list) => list.map((tr) => [...tr.children].map((c) => c.innerText)))
      courses++; rows += seen.length
      if (seen.length !== course.rows.length) { wrong.push(`${plan.id}/${n + 1}: ${course.rows.length} drugs, ${seen.length} on the page`); continue }
      course.rows.forEach((r, i) => {
        const dose = doseFor(r, { infant: Boolean(course.infant), patient: readPatient(typed).patient, disease })
        const conditions = [...(r.when || []), r.omitIf, r.limit !== 'only' && r.limit].filter(Boolean).map((w) => w.replace(/(,? administer)?:$/, ''))
        for (const [part, where] of [[r.drugName, 0], [dose.text || dose.none, 1], [r.drugdose, 2], [r.route, 3], [r.days, 4], [r.total, 4], [dose.start?.text, 1], ...(r.instructions || []).map((w) => [w, 2]), ...conditions.map((w) => [w, 0])]) {
          if (part && !flat(seen[i][where]).includes(flat(part))) wrong.push(`${plan.id}/${n + 1} ${r.drugName}: "${part}" is not on the page, but "${seen[i][where]}"`)
        }
      })
      if (plan.courseFacts[n].criteria && !flat(await page.locator('dl.facts').innerText()).includes(flat(plan.courseFacts[n].criteria))) wrong.push(`${plan.id}/${n + 1}: start criteria are not on the page`)
    }
  }
  ok(`${code}: ${data.plans.size} plans, ${courses} courses and ${rows} drug rows are on the pages as in the documents, with their doses`, !wrong.length, `${wrong.length} faults\n${wrong.slice(0, 25).join('\n')}`)
}
ok('no page errors', !errors.length, [...new Set(errors)].join('\n'))
await browser.close(); site.close(); end()
