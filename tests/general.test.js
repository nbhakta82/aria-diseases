import { readdirSync, readFileSync } from 'node:fs'
import { describe, expect, test, vi } from 'vitest'
import { ageMisfit, readAges } from '../src/disease/engine/ages.js'
import { calendarOf, statedDoses } from '../src/disease/engine/days.js'
import { doseFor } from '../src/disease/engine/dose.js'
import { pageFaults } from '../src/disease/engine/pagekinds.js'
import { radiotherapyGaps } from '../src/disease/engine/radiotherapy.js'
import { layoutTree } from '../src/disease/engine/tree.js'
import { formsFrom, moreGroups } from '../src/host/several.js'
import { report } from '../src/host/review.js'
import { ageFaults, countFaults, markupFaults, reader } from './walk.js'

/* General abilities and checks, on a made-up disease (tests/made-up). Its documents are written by pipeline/cycle_build.py
 * from made-up tables; tests_tools/test_pipeline.py checks that they are what the builder writes. */
vi.mock('../src/disease/content.js', async () => {
  const { readdirSync, readFileSync } = await import('node:fs')
  const read = (f) => JSON.parse(readFileSync(`tests/made-up/content/ZZ/${f}`, 'utf8'))
  return {
    DISEASES: [read('disease.json')],
    loadDocuments: async () => Object.fromEntries(readdirSync('tests/made-up/content/ZZ').filter((f) => f.startsWith('ZZ_')).map((f) => [f.replace('.json', ''), read(f)]))
  }
})
// A first page can take long to load on a busy machine
vi.setConfig({ testTimeout: 60000 })
const AT = '/made-up-tumor'
const open = async () => { const view = await reader(); return { view, data: await view.pages.context.read('made-up-tumor') } }
const size = async (app, { height = 115, weight = 20, years = '', months = '' }) => { for (const [k, v] of Object.entries({ height, weight, years, months })) await app.find(`#p-${k}`).setValue(String(v)) }
const doses = (app) => app.findAll('td[data-label="Calculated Dose"] strong').map((x) => x.text())
// A copy of the data with one thing wrong
const planted = (data, change) => { const copy = { ...data, plans: new Map([...data.plans].map(([k, p]) => [k, { ...p, cards: p.cards.map((c) => ({ ...c })) }])) }; copy.findPlan = (id) => copy.plans.get(id) || null; change(copy); return copy }

describe('age limits', () => {
  test('are read from the ways a plan states them', () => {
    const read = (t) => readAges(t).limits.map((l) => [l.from, l.below])
    expect(read('1 to <10 years')).toEqual([[12, undefined], [undefined, 120]])
    expect(read('3-5 years')).toEqual([[36, undefined], [undefined, 72]])
    expect(read('Kind (age >16 years)')).toEqual([[193, undefined]])
    expect(read('over 16 years; ≤18 months; <36 mos')).toEqual([[193, undefined], [undefined, 19], [undefined, 36]])
    expect(read('36 months or older, or 16 years and younger')).toEqual([[36, undefined], [undefined, 193]])
    expect(read('age ≥10')).toEqual([[120, undefined]])
    expect(read('residual ≤1.5 cm², 21 days')).toEqual([])
    expect(readAges('patients aged 16 years').unread).toEqual(['16 years'])
    expect(readAges('given for 2 years').unread).toEqual([])
  })
  test('on the day of first surgery: a younger patient never fits, an older one only if younger then', () => {
    expect(ageMisfit({ from: 36, at: 'first surgery' }, 35.9).young).toMatch(/36 months or older at first surgery/)
    expect(ageMisfit({ below: 36 }, 40).late).toBe('36 months')
    expect(ageMisfit({ below: 36 }, 35)).toEqual({})
    expect(ageMisfit({ from: 36, below: 192 }, 193).late).toBe('16 years')
    expect(ageMisfit({ from: 36 }, 40).early).toBe('36 months')
    expect(ageMisfit({ from: 36 }, 60)).toEqual({})
  })
  test('a plan "over 16 years" asks before it gives a young child a dose, and asks again for the next child', async () => {
    const { view } = await open()
    const app = await view.go(`${AT}/treatment-plan/ZZ-B-2/1`)
    await size(app, {})
    expect(doses(app)).toEqual([])
    expect(app.text()).toContain('Enter age')
    await size(app, { years: 6 })
    expect(app.text()).toContain('The plan says “>16 years”')
    expect(doses(app)).toEqual([])
    await app.find('.age-question input').setValue(true)
    expect(doses(app).length).toBeGreaterThan(0)
    await size(app, { years: 7 })
    expect(doses(app)).toEqual([])
    view.close()
  })
  // Only leukemia, as it already behaved, may leave these to its infant rule: any other disease is asked
  test.each([['under 12 months', 14], ['12 months or older', 11]])('a disease with its own infant rule still asks about "%s" before any dose', async (words, months) => {
    const { view, data } = await open()
    const limited = planted(data, (d) => {
      d.disease = { ...d.disease, infantRule: { guidelinePage: 1, text: 'Made-up infant rule.' } }
      const plan = d.plans.get('ZZ-B-1')
      plan.ageLimits = null
      plan.branches = [{ bundle: plan.id, stratum: 'Stratum B' }]
      plan.cards.find((c) => c.code === 'E1').cardDescription = `Eligibility: Made-up tumor, age ${words}.`
    })
    view.pages.context.read = async () => limited
    view.close()
    const again = await reader()
    again.pages.context.read = async () => limited
    const app = await again.go(`${AT}/treatment-plan/ZZ-B-1/1`)
    await size(app, {})
    expect(doses(app)).toEqual([])
    expect(app.text()).toContain('Enter age')
    await size(app, { years: Math.floor(months / 12), months: months % 12 })
    expect(doses(app)).toEqual([])
    again.close()
  })
})

describe('doses of other layouts', () => {
  const disease = {}
  const patient = (more) => ({ bsa: 0.5, weight: 10, ageMonths: 30, ...more })
  const dose = (row, more) => doseFor(row, { infant: false, patient: patient(more), disease })
  const row = { drug: 'x', frequency: '', dose: { amount: 10, unit: 'mg', per: 'm2' }, bands: [{ from: 0.25, to: 0.44, dose: 3 }, { from: 0.45, to: 0.59, dose: 4 }] }
  test('dose bands for a small child, each border on its side; below the first there is no dose', () => {
    expect([0.25, 0.44, 0.45, 0.59, 0.6].map((bsa) => dose(row, { bsa }).text)).toEqual(['3 mg', '3 mg', '4 mg', '4 mg', '6 mg'])
    expect(dose(row, { bsa: 0.2 }).none).toContain('no dose below 0.25')
  })
  test('by age, in parts, and a second dose that comes only later', () => {
    const ages = { drug: 'x', ages: [{ below: 12, dose: '1 mg', words: '<1 year' }, { below: 36, dose: '2 mg', words: '1-2 years' }] }
    expect([11, 12].map((ageMonths) => dose(ages, { ageMonths }).text)).toEqual(['1 mg', '2 mg'])
    expect(dose(ages, { ageMonths: 36 }).none).toContain('no dose from 3 years')
    expect(dose(ages, { ageMonths: null }).needs).toEqual(['age'])
    expect(dose({ drug: 'x', divide: 4, dose: { amount: 30, unit: 'mg', per: 'kg' } }, {}).text).toBe('300 mg a day, in 4 doses of 75 mg')
    expect(dose({ drug: 'x', later: 'only later', dose: { amount: [5, 10], unit: 'mcg', per: 'kg' } }, {})).toMatchObject({ text: '50 mcg', how: expect.stringContaining('only later') })
  })
  test('a long word in a box of the tree can take a wider line', () => {
    const t = (wide) => layoutTree([{ a: 'one two three four', plan: 'P' }], [{ field: 'a', label: 'A', wide }]).nodes.find((n) => n.lines[0].startsWith('one')).lines.length
    expect([t(4), t(30)]).toEqual([4, 1])
  })
})

describe('stated numbers of doses', () => {
  test('are read from the order', () => {
    expect(statedDoses({ instructions: ['every 6 hours for 11 doses.'] })).toBe('11 doses')
    expect(statedDoses({ instructions: ['for a minimum of 6 doses'] })).toBe('at least 6 doses')
    expect(statedDoses({ drugdose: 'weekly, up to a maximum of eight doses' })).toBe('at most 8 doses')
    expect(statedDoses({ instructions: ['until the level is low'] })).toBe('')
  })
  test('stand on the calendar, and the check sees it', async () => {
    const { view, data } = await open()
    const app = await view.go(`${AT}/treatment-plan/ZZ-B-1/3`)
    expect(app.find('#cal-body').text()).toContain('The order states 11 doses')
    expect(app.find('#cal-body').text()).not.toContain('no last day')
    expect(calendarOf(data.courses.get('CC-TWO-001')).lines.length).toBe(2)
    expect(await countFaults(data, view)).toEqual([])
    view.close()
  })
})

describe('alternative regimens', () => {
  test('are chosen in a window, with their own radiotherapy card, and "Next" never leads from one into another', async () => {
    const { view } = await open()
    let app = await view.go(`${AT}/treatment-plan/ZZ-B-1`)
    const cards = () => app.findAll('.cards h3').map((h) => h.text())
    expect(app.text()).toContain('Made-up RT 10 Gy')
    expect(app.text()).not.toContain('Focal radiotherapy')
    await app.findAll('button').find((b) => b.text().includes('View alternative regimen')).trigger('click')
    await app.find('dialog input[type=radio]').setValue(true)
    await app.findAll('dialog button').find((b) => b.text() === 'OK').trigger('click')
    await vi.waitFor(() => { if (!app.text().includes('View principal chemotherapy')) throw new Error('wait') })
    expect(app.text()).toContain('Focal radiotherapy after induction')
    expect(app.text()).not.toContain('Made-up RT 10 Gy')
    expect(cards().filter((c) => c === 'Radiotherapy')).toHaveLength(1)
    expect(app.findAll('a.course').map((a) => a.text())).toEqual(['Induction 1', 'During focal RT'])
    app = await view.go(`${AT}/treatment-plan/ZZ-B-1/3`)
    expect(app.findAll('nav.next a').map((a) => a.text())).toEqual(['Next: During focal RT'])
    view.close()
  })
})

describe('the made-up disease passes the checks, and a planted fault does not', () => {
  test('ages, counts and raw marks', async () => {
    const { view, data } = await open()
    expect(await ageFaults(data, view)).toEqual([])
    expect(await markupFaults(data, view)).toEqual([])
    const marked = planted(data, (d) => { d.plans.get('ZZ-B-1').cards[0].title = 'Evaluation **now**' })
    view.pages.context.read = async () => marked
    view.close()
    const again = await reader()
    again.pages.context.read = async () => marked
    expect((await markupFaults(marked, again)).join()).toContain('raw marks on the screen')
    again.close()
  }, 60000)
  test('a radiotherapy card that an alternative regimen needs', async () => {
    const { view, data } = await open()
    expect(radiotherapyGaps(data)).toEqual([])
    const without = planted(data, (d) => { const p = d.plans.get('ZZ-B-1'); p.cards = p.cards.filter((c) => !(c.title === 'Radiotherapy' && c.regimen)) })
    expect(radiotherapyGaps(without)).toEqual([expect.stringContaining('ZZ-B-1: Regimen Two speaks of radiotherapy')])
    view.close()
  })
  test('a missing page needs a written reason', async () => {
    const { view, data } = await open()
    const { notBuilt } = JSON.parse(readFileSync('tests/made-up/sources/ZZ/pages.json', 'utf8'))
    expect(pageFaults(data, notBuilt)).toEqual([])
    const bare = { ...data, preEvaluations: { preEvaluation: data.preEvaluations.preEvaluation.filter((e) => e.evaluationType !== 'Background Information') } }
    expect(pageFaults(bare, notBuilt)).toEqual([expect.stringContaining('Background information')])
    expect(pageFaults(data)).toHaveLength(4)
    expect(pageFaults(data, { ...notBuilt, trees: 'no' })).toEqual([expect.stringContaining('is built')])
    view.close()
  })
})

describe('a second disease on the test site', () => {
  test('gets its own cards on the home page and its own question form', () => {
    const forms = formsFrom({ './review-form.json': { items: [] }, './review-form-ZZ.json': { items: [] } })
    expect(Object.keys(forms)).toEqual(['ALL', 'ZZ'])
    const [group] = moreGroups([{ code: 'ALL', slug: 'a' }, { code: 'ZZ', slug: 'made-up-tumor', name: 'Made-up tumor' }], forms)
    expect(group.choices.map((c) => c.to)).toContain('/review/ZZ')
    expect(report({ disease: 'made-up tumor', items: [] }, { name: 'N', role: 'R' }, {}, new Date(2000, 0, 1))).toContain('ARIA disease pages, made-up tumor')
  })
})

// The made-up documents must not reach the site
test('the made-up disease is not in content/', () => { expect(readdirSync('content')).not.toContain('ZZ'); expect(readFileSync('tests/made-up/content/ZZ/disease.json', 'utf8')).toContain('Made-up') })
