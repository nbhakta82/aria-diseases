import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, test, vi } from 'vitest'
import { createMemoryHistory, createRouter, RouterView } from 'vue-router'
import form from '../src/host/review-form.json'
import { blank, report, stamp } from '../src/host/review.js'
import { createDiseasePages } from '../src/disease/index.js'

/* The module inside another application, as ARIA would use it. */
Element.prototype.scrollIntoView ||= () => {}
const ALL = '/acute-lymphoblastic-leukemia'

async function open(path, options) {
  const pages = createDiseasePages(options)
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => 'home' } }, ...pages.routes] })
  router.push(path)
  await router.isReady()
  const app = mount(RouterView, { global: { plugins: [router, pages] }, attachTo: document.body })
  // By the clock, not by a number of tries: on a very busy computer a page takes long the first time
  for (const end = Date.now() + 60000; Date.now() < end && !app.find('h2').exists() && !app.find('[role=alert]').exists();) {
    await flushPromises()
    await new Promise((r) => setTimeout(r, 25))
  }
  return app
}

vi.setConfig({ testTimeout: 200000 }) // one test opens four pages

describe('the module in a host application', () => {
  test("opens at the stratum of the user's hospital and tells the host which disease is open", async () => {
    const seen = []
    const app = await open(`${ALL}/treatment-plan`, { stratum: () => 'D', onDisease: (d) => seen.push(d.code) })
    expect(app.text()).toContain('Resource-Defined Stratum D')
    expect(seen).toEqual(['ALL'])
  })
  test('shows the exception for CNS 3 beside the drug', async () => {
    const app = await open(`${ALL}/treatment-plan/ALL-C-COG-B2/2`)
    expect(app.text()).toMatch(/Omit if:\s*CNS 3/)
  })
  test('without a review address, as in production, there is a note but no link to the questions', async () => {
    const app = await open(`${ALL}/treatment-plan/ALL-D-BFM-B2/11`) // radiotherapy listed again: question 30 is open
    expect(app.text()).toContain('Under review.')
    expect(app.findAll('a').filter((a) => /Question/.test(a.text()))).toHaveLength(0)
  })
  test('a plan that is not to be used says so, gives nothing to prescribe from and is not in the tree (question 29)', async () => {
    for (const path of ['ALL-D-BFM-IT1/1', 'ALL-D-BFM-IT1', 'ALL-E-BFM-IT1?details=E2']) {
      const app = await open(`${ALL}/treatment-plan/${path}`)
      expect(app.text(), path).toContain('Not to be used.')
      expect(app.findAll('table.doses, table.calendar, a.course, .cards'), path).toHaveLength(0)
      expect(app.text(), path).not.toMatch(/mg\/|cGy/)
      app.unmount()
    }
    const tree = await open(`${ALL}/treatment-plan?stratum=D&backbone=BFM&ageGroup=Infant`)
    expect(tree.text()).toContain('ALL-D-BFM-IT2')
    expect(tree.text()).not.toContain('ALL-D-BFM-IT1')
  })
  test('the first birthday: an infant plan gives doses only for a course that began before it (page 127)', async () => {
    const app = await open(`${ALL}/treatment-plan/ALL-A-COG-IB/2`)
    for (const [id, value] of [['p-height', '75'], ['p-weight', '9'], ['p-years', '1'], ['p-months', '0']]) await app.find(`#${id}`).setValue(value)
    const table = () => app.find('table.doses').text()
    expect(table()).toContain('Not for a course that starts after the first birthday')
    expect(table()).not.toMatch(/22\.5 mg/)
    await app.find('input[type=checkbox]').setValue(true)
    expect(table()).toMatch(/22\.5 mg/) // mercaptopurine 2.5 mg/kg
  })
  test('1,5 years is not 15 years', async () => {
    const app = await open(`${ALL}/treatment-plan/ALL-A-COG-B1/1`)
    for (const [id, value] of [['p-height', '80'], ['p-weight', '10'], ['p-years', '1,5']]) { expect(app.find(`#${id}`).attributes('type')).toBe('text'); await app.find(`#${id}`).setValue(value) }
    expect(app.text()).toContain('Years must be a whole number.')
    expect(app.find('table.doses').text()).toContain('Correct the measurements first')
  })
  test('a plan for one age at diagnosis gives no induction doses for the other', async () => {
    const app = await open(`${ALL}/treatment-plan/ALL-D-COG-D4/1`)
    for (const [id, value] of [['p-height', '150'], ['p-weight', '42'], ['p-years', '16']]) await app.find(`#${id}`).setValue(value)
    expect(app.find('table.doses').text()).toContain('This plan is for age <10 years at diagnosis')
  })
  test('a course that does not exist says so', async () => {
    expect((await open(`${ALL}/treatment-plan/ALL-D-BFM-B2/99`)).find('[role=alert]').text()).toContain('There is no course 99')
  })
  test('documents that cannot be loaded give a message and a way to try again', async () => {
    const app = await open(`${ALL}/treatment-plan`, { load: () => Promise.reject(new Error('offline')) })
    expect(app.find('[role=alert]').text()).toMatch(/could not be loaded[\s\S]*Try again/)
  })
})

describe('the questions for experts', () => {
  test('an answer belongs to the words that were read', () => {
    const [q] = form.items
    expect(stamp(q)).toBe(stamp({ ...q }))
    expect(stamp({ ...q, now: `${q.now} not` })).not.toBe(stamp(q))
  })
  test('a question that already has an answer is not asked again in the file that is sent', () => {
    const answers = Object.fromEntries(form.items.map((i) => [i.id, blank(i)]))
    const settled = form.items.filter((i) => i.settled)
    const sent = () => report(form, { name: 'A', role: 'Other' }, answers, new Date())
    expect(settled.length).toBeGreaterThan(0)
    expect(sent()).toContain(`Answered: 0 of ${form.items.length - settled.length} open questions`)
    expect(sent().split('Not answered: ')[1].split(', ')).not.toContain(String(settled[0].number))
    answers[settled[0].id].pick = 0 // given before it was folded away, and not sent yet
    expect(sent()).toContain(`(${settled[0].id})`)
  })
  test('numbers run on, names are unique, and every link leads to a plan', async () => {
    expect(form.items.map((i) => i.number)).toEqual(form.items.map((_, n) => n + 1))
    expect(new Set(form.items.map((i) => i.id)).size).toBe(form.items.length)
    for (const i of form.items) {
      expect(i.options.length).toBeGreaterThan(1)
      if (i.recommended !== null) for (const r of [i.recommended].flat()) expect(i.options[r]).toBeTruthy()
      for (const l of i.linked) expect(form.items.some((x) => x.id === l)).toBe(true)
      if (!i.to) continue
      const app = await open(i.to)
      expect(app.find('[role=alert]').exists(), i.to).toBe(false)
      app.unmount()
    }
  }, 60000)
})
