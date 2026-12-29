import { readdirSync, readFileSync } from 'node:fs'
import { describe, expect, test, vi } from 'vitest'
import { ageGate, earliestDays } from '../src/disease/engine/ages.js'
import { timesADay } from '../src/disease/engine/days.js'
import { readDisease } from '../src/disease/engine/documents.js'
import { doseFor, readPatient } from '../src/disease/engine/dose.js'
import { drawTree, labelOf, layoutTree } from '../src/disease/engine/tree.js'
import { ABSENCE, absenceFaults, ageRowFaults, bandFaults, courseFaults, LEUKEMIA_OWED, lengthFaults, roundingFaults, statementsOf, topicsOf, wordFaults } from '../scripts/guards.mjs'
import { ageFaults, reader, timesFaults, treeFaults } from './walk.js'

/* The checks against mistakes seen on websites of guidelines (scripts/guards.mjs, tests/walk.js): each one finds a fault planted
 * in the made-up disease (tests/made-up), and passes without it. */
vi.mock('../src/disease/content.js', async () => {
  const { readdirSync, readFileSync } = await import('node:fs')
  const read = (f) => JSON.parse(readFileSync(`tests/made-up/content/ZZ/${f}`, 'utf8'))
  return {
    DISEASES: [read('disease.json')],
    loadDocuments: async () => Object.fromEntries(readdirSync('tests/made-up/content/ZZ').filter((f) => f.startsWith('ZZ_')).map((f) => [f.replace('.json', ''), read(f)]))
  }
})
vi.setConfig({ testTimeout: 120000 })

const read = (f) => JSON.parse(readFileSync(f, 'utf8'))
const regimens = read('tests/made-up/sources/ZZ/regimens.json')
const body = (doc) => Object.values(doc).find(Array.isArray)[0]
/** The made-up disease, with `change` made to its documents before they are read. */
function made(change = () => {}) {
  const disease = read('tests/made-up/content/ZZ/disease.json')
  const docs = Object.fromEntries(readdirSync('tests/made-up/content/ZZ').filter((f) => f.startsWith('ZZ_')).map((f) => [f.replace('.json', ''), read(`tests/made-up/content/ZZ/${f}`)]))
  const cycles = body(docs.ZZ_CHEMOTHERAPY_CYCLES)
  const rows = cycles.diseaseSubCodes.flatMap((s) => s.chemoCycles)
  const bundle = body(docs.ZZ_TREATMENT_BUNDLE_CARDS)
  change({
    disease, docs, cycles, bundle, rows,
    row: (cycle, drug = 'drugamine') => rows.find((r) => r.cycle === cycle && r.drug === drug),
    card: (plan, code) => bundle.diseaseSubCodes.flatMap((s) => s.treatmentBundleCards).find((c) => c.bundle === plan && c.card === code),
    branch: (plan) => body(docs.ZZ_TREATMENT_STRATUM).diseaseSubCodes.flatMap((s) => s.stratumTable).find((r) => r.bundle === plan)
  })
  return readDisease(disease, docs)
}

test('the made-up disease has none of these faults', () => {
  const data = made()
  expect([bandFaults(data), courseFaults(data, regimens), lengthFaults(data), wordFaults(data), ageRowFaults(data), roundingFaults(data)].flat()).toEqual([])
})

describe('dose bands', () => {
  const bands = (doses) => [{ from: 0.25, to: 0.44, dose: doses[0] }, { from: 0.45, to: 0.59, dose: doses[1] }]
  const falling = (note) => made(({ row, cycles }) => {
    Object.assign(row('CC-ONE-001'), { bands: bands([4, 3]) })
    if (!note) return
    cycles.reviewPoints = { p1: { question: 1, note, onOrders: true } }
    for (const plan of Object.values(body(made0.docs.ZZ_TREATMENT_BUNDLE_CARDS).planCourses)) for (const c of plan) if (c.id === 'CC-ONE-001') c.reviews = ['p1']
  })
  let made0
  made(({ docs }) => { made0 = { docs } })
  test('that fall as the body gets bigger are a fault', () => {
    expect(bandFaults(made(({ row }) => { row('CC-ONE-001').bands = bands([4, 3]) })).join()).toContain('the dose falls')
    // Rising bands that fall at the step to the dose per square metre (0.6 m² x 10 = 6 mg)
    expect(bandFaults(made(({ row }) => { row('CC-ONE-001').bands = bands([4, 7]) })).join()).toContain('the dose falls')
    expect(bandFaults(made(({ row }) => { row('CC-ONE-001').bands = bands([3, 4]) }))).toEqual([])
  })
  test('where the guideline\'s own table does, a person must be told on the orders; a fall that is not in the guideline is a fault', () => {
    const table = (doses) => ({ bands: [{ drug: 'Drugamine', amount: 10, rows: [['0.25-0.44 m²', `${doses[0]} mg`], ['0.45-0.59 m²', `${doses[1]} mg`]] }] })
    const data = made(({ row }) => { row('CC-ONE-001').bands = bands([4, 3]) })
    expect(bandFaults(data, table([4, 3])).join()).toContain('a person must decide')
    expect(bandFaults(data, table([3, 4])).join()).toContain('the table of the guideline does not')
    const told = made(({ row, cycles, bundle }) => {
      row('CC-ONE-001').bands = bands([4, 3])
      cycles.reviewPoints = { p1: { question: 1, note: 'The dose bands of Drugamine fall.', onOrders: true } }
      for (const plan of Object.values(bundle.planCourses)) for (const c of plan) if (c.id === 'CC-ONE-001') c.reviews = ['p1']
    })
    expect(bandFaults(told, table([4, 3]))).toEqual([])
  })
})

test('a course that a plan links to belongs to a regimen that the plan names', () => {
  const wrong = made(({ card }) => { card('ZZ-B-1', 'C1').chemoCycles = '["CC-ONE-001","CC-TWO-001"]' })
  expect(courseFaults(wrong, regimens)).toEqual([expect.stringMatching(/ZZ-B-1: card C1 links to course CC-TWO-001, which belongs to Regimen Two/)])
  const unnamed = made(({ branch }) => { branch('ZZ-B-1').regimen = 'Regimen One' })
  expect(courseFaults(unnamed, regimens).join()).toContain('the plan\'s row of the tree does not name')
})

test('the length of a course is the same in the plan, the order and the calendar', () => {
  const start = made(({ bundle }) => { bundle.planCourses['ZZ-B-1'][1].criteria = 'After cycle 1, which lasts 28 days.' })
  expect(lengthFaults(start).join()).toContain('CC-ONE-001: its length is not the same everywhere')
  expect(lengthFaults(made(({ row }) => { row('CC-ONE-001').dayList = [1, 29]; row('CC-ONE-001').days = '1, 29' })).join()).toContain('29 days on the last day of the calendar')
  expect(lengthFaults(made(({ cycles }) => { cycles.courses['CC-ONE-001'].notes = [{ when: [], text: 'Cycles are 4 weeks.' }] })).join()).toContain('28 days on a comment of the order')
})

test('the dose in words and the number the calculator uses are the same', () => {
  expect(wordFaults(made(({ row }) => { row('CC-ONE-001').drugdose = '12 mg/m²' })).join()).toContain('the words say 12 mg/m², the calculator uses 10 mg/m²')
  expect(wordFaults(made(({ row }) => { row('CC-ONE-001').drugdose = '10 mg/kg' })).join()).toContain('the calculator uses 10 mg/m²')
  expect(wordFaults(made(({ row }) => { row('CC-ONE-001').drugdose = '10 mg/m²; maximum 2 mg' })).join()).toContain('maximum')
  expect(wordFaults(made(({ row }) => Object.assign(row('CC-ONE-001'), { drugdose: '10 mg/m², maximum 2 mg', max: { amount: 2, unit: 'mg' } })))).toEqual([])
})

describe('strict age limits', () => {
  const over = (from) => made(({ branch }) => Object.assign(branch('ZZ-B-1'), { age: '>36 months', ageBox: '>36 months', ageLimits: { from, ...(from === 37 ? { over: 36 } : {}), at: 'diagnosis' } }))
  const gate = (data, months) => ageGate({ plan: data.plans.get('ZZ-B-1'), course: data.courses.get('CC-ONE-001'), n: 0, ageMonths: months, disease: data.disease, courses: data.courses, branches: data.branches })
  test('the limits of a plan must leave the boundary out', () => {
    expect(ageRowFaults(over(36)).join()).toContain('takes a patient of exactly 36 months')
    expect(ageRowFaults(over(37))).toEqual([])
  })
  test('nothing can be confirmed at exactly the limit', () => {
    for (const from of [36, 37]) expect(gate(over(from), 36).young).toMatch(/leaves out|over 36 months/)
    expect(gate(over(37), 37).young).toBe('')
  })
  test('where the guideline\'s own rows overlap there, the page says "Under review" instead', () => {
    const data = made(({ branch }) => {
      Object.assign(branch('ZZ-B-1'), { age: '36 months or older', ageBox: '36 months or older', kind: 'Kind K', histology: 'Kind K' })
      Object.assign(branch('ZZ-B-2'), { age: '≤36 months', ageBox: '≤36 months', kind: 'Kind K', histology: 'Kind K', ageLimits: { below: 37, at: 'diagnosis' } })
    })
    expect(gate(data, 36).review).toContain('rows overlap at this age: ZZ-B-2 takes it too')
    expect(gate(data, 36).young).toBe('')
    expect(gate(data, 40).review).toBe('')
    const itself = made(({ branch, card }) => {
      Object.assign(branch('ZZ-B-1'), { age: '≥36 months' })
      card('ZZ-B-1', 'E1').cardDescription = 'Eligibility: Made-up tumor, over 36 months.'
    })
    expect(gate(itself, 36).review).toContain('both take in and leave out')
  })
})

describe('a later course needs a child old enough to have had the earlier ones', () => {
  // Eight courses of 21 days, the last six on a card of their own, then a card for other patients
  const eight = () => made(({ bundle, card }) => {
    const plan = 'ZZ-B-3'
    const ids = (n) => JSON.stringify(Array(n).fill('CC-ONE-001'))
    const first = card(plan, 'C1')
    first.chemoCycles = ids(2)
    bundle.diseaseSubCodes[0].treatmentBundleCards.push({ ...first, card: 'C2', chemoCycles: ids(6) }, { ...first, card: 'C3', chemoCycles: ids(2), instead: true })
    bundle.planCourses[plan] = [1, 2, 3, 4, 5, 6, 7, 8, 1, 2].map((n) => ({ id: 'CC-ONE-001', label: `Cycle ${n}`, criteria: 'Made up.', phaseDays: 21 }))
  })
  const gate = (data, n, ageMonths) => ageGate({ plan: data.plans.get('ZZ-B-3'), course: data.courses.get('CC-ONE-001'), n, ageMonths, disease: data.disease, courses: data.courses, branches: data.branches })
  test('the eighth course of 21 days cannot start before 147 days', () => {
    const data = eight()
    const plan = data.plans.get('ZZ-B-3')
    expect([0, 1, 7, 8, 9].map((n) => earliestDays(plan, data.courses, n))).toEqual([0, 21, 147, 0, 21])
    expect(gate(data, 7, 3).young).toContain('cannot start before 147 days of age')
    expect(gate(data, 7, 4).young).toBe('')
    expect(gate(data, 7, 4).questions.map((q) => q.key)).toContain('earliest')
    expect(gate(data, 7, 5).questions.map((q) => q.key)).not.toContain('earliest')
    expect(gate(data, 7, null).needsAge).toBe(true)
    expect(gate(data, 8, 1).young).toBe('') // the other card starts again
  })
  test('a course that may be skipped, a step under a condition and leukemia are not counted', () => {
    const data = eight()
    const plan = data.plans.get('ZZ-B-3')
    const skipped = { ...plan, courseFacts: plan.courseFacts.map((f, k) => ({ ...f, label: 'Block', mayBeSkipped: k === 3 })) }
    expect(earliestDays(skipped, data.courses, 7)).toBe(126)
    const conditional = { ...plan, courseFacts: plan.courseFacts.map((f, k) => ({ ...f, label: 'Block', criteria: k === 0 ? '**Only if** made up.' : f.criteria })) }
    expect(earliestDays(conditional, data.courses, 2)).toBe(0)
    const named = { ...plan, courseFacts: plan.courseFacts.map((f) => ({ ...f, label: '6-mercaptopurine' })), cards: plan.cards.map((c) => ({ ...c, instead: c.courses.length > 0 })) }
    expect(earliestDays(named, data.courses, 2)).toBe(0) // the 6 is part of a name, not the sixth course
    expect(ageGate({ plan, course: data.courses.get('CC-ONE-001'), n: 7, ageMonths: 1, disease: { ...data.disease, code: 'ALL' }, courses: data.courses }).young).toBe('')
  })
  test('the page check asks for it', async () => {
    const data = eight()
    const view = await reader()
    view.pages.context.read = async () => data
    expect((await ageFaults(data, view)).filter((f) => f.includes('the courses before it'))).toEqual([])
    view.close()
  })
})

describe('rounding that the guideline states', () => {
  const stated = (round) => made(({ rows }) => {
    for (const r of rows.filter((x) => x.drug === 'drugamine')) if (round) r.round = { to: 5, unit: 'mg', mode: 'nearest' }
    rows[0].instructions = ['Round the dose to the nearest 5 mg.']
  })
  const dose = (data, weight) => doseFor(data.courses.get('CC-ONE-001').rows[0], { infant: false, patient: readPatient({ height: 115, weight }).patient, disease: data.disease })
  test('is applied to the calculated dose', () => {
    expect(dose(stated(true), 20).text).toBe('10 mg') // 0.8 m² x 10 = 8 mg
    expect(dose(stated(true), 20).how).toContain('= 8 mg, rounded to the nearest 5 mg')
    expect(dose(made(), 20).text).toBe('8 mg')
  })
  test('and a dose shown without it is a fault, also when the rule stands on a card', () => {
    expect(roundingFaults(stated(false)).join()).toContain('the calculator does not')
    expect(roundingFaults(stated(true))).toEqual([])
    const card = made(({ card }) => { card('ZZ-B-1', 'C1').cardDescription += ' Drugamine: round the dose to the nearest 5 mg.' })
    expect(roundingFaults(card).join()).toContain('CC-ONE-001, Drugamine')
    expect(roundingFaults(made(({ row }) => { row('CC-ONE-001').instructions = ['Dose may be rounded to the nearest 5 mg per local policy.'] }))).toEqual([])
  })
  test('a rule that leaves nothing gives no dose', () => {
    const data = made(({ row }) => Object.assign(row('CC-ONE-001'), { round: { to: 50, unit: 'mg', mode: 'nearest' } }))
    expect(dose(data, 20).none).toContain('work it out by hand')
  })
})

describe('how many times a day', () => {
  test('from the frequency, the parts of a day or the words', () => {
    const times = (row) => timesADay({ dose: { unit: 'mg' }, ...row })
    expect([{ frequency: 'twice daily' }, { frequency: 'every 8 hours' }, { divide: 4 }, { instructions: ['Given in 3 divided doses a day.'] }, { drugdose: '1 mg every 6 hours' }].map(times))
      .toEqual(['2 times a day', '3 times a day', '4 times a day', '3 times a day', '4 times a day'])
    expect([{ frequency: 'once daily' }, { frequency: 'twice a week' }, { drugdose: '5 mg' }].map(times)).toEqual(['', '', ''])
  })
  test('stands on the calendar, and the check sees it', async () => {
    const view = await reader()
    const data = await view.pages.context.read('made-up-tumor')
    expect(await timesFaults(data, view)).toEqual([])
    const app = await view.go('/made-up-tumor/treatment-plan/ZZ-B-1/3')
    expect(app.find('#cal-body').text()).toContain('4 times a day')
    view.close()
    // A page that was given the drug once: the check, which reads the documents for itself, finds it
    const silent = made(({ row }) => { row('CC-TWO-001', 'rescuol').frequency = 'once daily' })
    const again = await reader()
    again.pages.context.read = async () => silent
    const twice = made(({ row }) => Object.assign(row('CC-TWO-001', 'rescuol'), { frequency: '', instructions: ['Twice a day.'] }))
    expect((await timesFaults(twice, again)).join()).toMatch(/Rescuol: given \d times a day, which the calendar does not say/)
    again.close()
  })
})

describe('the tree', () => {
  const popup = { sNo: 1, displayType: 'Table', displayCode: 'Record', tableTitle: 'Made-up groups', tableCol1: 'Good (G)', tableCol2: '≥75' }
  const withGroups = () => made(({ docs }) => {
    docs.ZZ_TREATMENT_POPUPS = { _id: 'ZZ_TREATMENT_POPUPS', zz_val: [{ popupsData: [{ hyperLinkCategory: 'TCS', tableTitle: 'Made-up groups', RenderDetails: [{ ...popup, displayCode: 'Table Header', tableCol1: 'Group', tableCol2: 'Expected %' }, popup] }] }] }
  })
  test('shows the cut-offs of the survival groups with it, and the check sees when they are missing', async () => {
    const view = await reader()
    view.pages.context.read = async () => withGroups()
    expect(await treeFaults(withGroups(), view)).toEqual([])
    view.close()
    const again = await reader()
    expect((await treeFaults(withGroups(), again)).join()).toContain('the cut-off "Good (G) ≥75" is not shown')
    again.close()
  })
  const column = { field: 'marker', label: 'Marker' }
  test('keeps the guideline\'s words where a shortened label has, or loses, a negation', () => {
    expect(labelOf(column, { marker: 'No big finding', histology: 'No significant finding and no sign' })).toBe('No significant finding and no sign')
    expect(labelOf(column, { marker: 'Signs', histology: 'Signs, but not in the made-up organ' })).toBe('Signs, but not in the made-up organ')
    expect(labelOf(column, { marker: 'Short', histology: 'Short of a long sentence' })).toBe('Short')
    expect(labelOf({ field: 'a', words: { 'Not amplified gene': 'Not amp.' } }, { a: 'Not amplified gene' })).toBe('Not amplified gene')
    const long = 'No sign of any made-up finding in any of the places that the made-up guideline names here'
    const layout = layoutTree([{ marker: 'No sign', histology: long, plan: 'P-1' }, { marker: 'Signs', histology: 'Signs', plan: 'P-2' }], [column])
    const box = layout.nodes.find((n) => n.lines.join(' ') === long)
    expect(box.h).toBeGreaterThan(box.lines.length * 12) // the box, and its row, grow with its words
    expect(layout.plans[1].y).toBeGreaterThan(box.y + box.h - 42)
    expect(drawTree(layout, { label: 'x' }).tag).toBe('svg')
  })
})

describe('what the guideline does not say', () => {
  test('is found in the ways the pages write it', () => {
    for (const s of ['The guideline gives no length for this cycle.', 'The guideline does not say how long after.', 'Guideline 1.4 prints no dose.', 'The made-up guideline gives no end.', 'No group is given: the made-up guideline says its groups do not fit.', 'Not stated in the guideline.'])
      expect(ABSENCE.test(s), s).toBe(true)
    for (const s of ['The guideline does not recommend it.', 'No radiotherapy is given in stratum A.', 'The guideline gives 21 days.']) expect(ABSENCE.test(s), s).toBe(false)
  })
  const data = made()
  const says = 'The made-up guideline gives no end.'
  const statements = statementsOf(data).filter((s) => s.says === says)
  const about = statements[0].about
  const searched = { about, terms: ['end of treatment'], topics: topicsOf(says), version: '0' }
  const record = (hits = [], more = {}) => ({ guideline: { version: '0', pdfPages: 10, wordBlocks: 100 }, statements: [{ says, about, terms: ['end of treatment'], searched, hits, ...more }] })
  test('needs a search of the whole guideline, with every line found answered', () => {
    expect(about).toContain('Regimen Two')
    expect(absenceFaults(statements, undefined, data.disease).join()).toContain('not backed by a search of the guideline')
    expect(absenceFaults(statements, record(), data.disease)).toEqual([])
    expect(absenceFaults(statements, record([{ where: 'page 9', text: 'Regimen Two ends after 21-day intervals.', why: '' }]), data.disease)).toEqual([expect.stringContaining('may be wrong. The guideline says on page 9')])
    expect(absenceFaults(statements, record([{ where: 'page 9', text: 'x', why: 'About another regimen.' }]), data.disease)).toEqual([])
    expect(absenceFaults(statements, record([], { terms: ['other words'] }), data.disease).join()).toContain('search again')
    expect(absenceFaults(statements, { ...record(), guideline: undefined }, data.disease).join()).toContain('no search of the whole guideline')
    expect(absenceFaults(statements, record(), { ...data.disease, guideline: { version: '1' } }).join()).toContain('search again')
  })
  test('covers what the calculator and the calendar say by themselves', () => {
    const bands = made(({ row }) => Object.assign(row('CC-ONE-001'), { bands: [{ from: 0.25, to: 0.44, dose: 3 }] }))
    expect(statementsOf(bands).map((s) => s.says)).toContain('The guideline gives no dose below 0.25 m²')
    const endless = made(({ row }) => Object.assign(row('CC-TWO-001', 'rescuol'), { instructions: [], guidelineText: 'Made up.' }))
    expect(statementsOf(endless).map((s) => s.says).join()).toContain('The guideline gives no last day')
  })
  test('the pages make up no such sentence that the check does not collect', () => {
    const made = readdirSync('src/disease', { recursive: true }).filter((f) => /\.(js|vue)$/.test(f)).flatMap((f) => readFileSync(`src/disease/${f}`, 'utf8').split('\n').filter((l) => !/^\s*(\/\/|\/?\*)/.test(l) && ABSENCE.test(l)).map(() => f))
    // dose.js (three: bands, ages, infants) and the calendar in CourseOrder.vue
    expect(made.sort()).toEqual(['components/CourseOrder.vue', 'engine/dose.js', 'engine/dose.js', 'engine/dose.js'])
  })
  test('the leukemia statements that stood before the check are listed one by one; no other disease has such a list', () => {
    const owed = [{ says: LEUKEMIA_OWED[0], about: [] }]
    expect(absenceFaults(owed, undefined, { code: 'ALL', guideline: { version: '1.4' } })).toEqual([])
    expect(absenceFaults(owed, undefined, data.disease).join()).toContain('not backed')
  })
})
