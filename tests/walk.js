/* The checks that look at the pages themselves, for any disease. Each returns a list of faults. Used by every-page.test.js
 * (every folder of content/) and general.test.js (the made-up disease, and faults planted in it). */
import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter, RouterView } from 'vue-router'
import { ageTexts, readAges } from '../src/disease/engine/ages.js'
import { preEvaluationPages } from '../src/disease/engine/blocks.js'
import { createDiseasePages } from '../src/disease/index.js'

/** The pages as a reader sees them, with one window that goes from address to address. */
export async function reader() {
  Element.prototype.scrollIntoView ||= () => {}
  window.scrollTo = () => {}
  const pages = createDiseasePages()
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/', component: { render: () => null } }, ...pages.routes] })
  await router.push('/')
  const app = mount(RouterView, { global: { plugins: [router, pages] }, attachTo: document.body })
  return {
    app, pages,
    async go(path) {
      await router.push(path)
      // By the clock, not by a number of tries: a busy machine is slow to load a page the first time
      for (const end = Date.now() + 30000; Date.now() < end;) {
        await flushPromises()
        if (app.find('h2').exists() || app.find('.ag-dis .s-note').exists()) return app
        await new Promise((r) => setTimeout(r, 5))
      }
      throw new Error(`No page at ${path}`)
    },
    close: () => app.unmount()
  }
}

const SIZES = [[12, 65, 7], [24, 80, 10], [60, 100, 15], [120, 125, 25], [Infinity, 165, 52]] // below months: cm, kg
async function child(app, months) {
  const [, height, weight] = SIZES.find((s) => (months ?? 84) < s[0])
  const typed = { height, weight, years: months === null ? '' : Math.floor(months / 12), months: months === null ? '' : months % 12 }
  // Emptied first: what was confirmed was about another child
  for (const k of Object.keys(typed)) await app.find(`#p-${k}`).setValue('')
  for (const [k, v] of Object.entries(typed)) await app.find(`#p-${k}`).setValue(String(v))
}
const calculated = (app) => app.findAll('table.doses td[data-label="Calculated Dose"] strong').map((x) => x.text())
const confirmAll = async (app) => { for (const box of app.findAll('.age-question input')) await box.setValue(true) }
const openCourse = async (data, view, plan, n) => {
  const app = await view.go(`/${data.disease.slug}/treatment-plan/${plan.id}/${n + 1}`)
  if (!app.find('#p-height').exists() || !app.findAll('h2').some((h) => h.text().includes(plan.id))) throw new Error(`The page of ${plan.id}, course ${n + 1}, did not open`)
  return app
}

// The check's own count of the days that must have passed: the courses before it on its card, and by its number ("Cycle 8": seven before it)
function daysBefore(data, plan, n) {
  const days = (k) => parseInt(data.courses.get(plan.courses[k]).length, 10) || 0
  const cards = plan.cards.flatMap((c) => c.courses.map(() => c))
  const own = plan.courses.map((_, k) => k).filter((k) => k < n && cards[k] === cards[n] && !plan.courseFacts[k].mayBeSkipped).reduce((a, k) => a + days(k), 0)
  const number = Number(/^\D*(?<![\d-])\b(\d{1,2})\b(?!-?[a-z])\D*$/i.exec(plan.courseFacts[n].label || '')?.[1] || 1)
  const stem = (k) => (plan.courseFacts[k].label || '').replace(/\d+/, '#')
  const length = Math.min(...plan.courses.map((_, k) => k).filter((k) => stem(k) === stem(n) && days(k)).map(days))
  return Math.max(own, Number.isFinite(length) ? (number - 1) * length : 0)
}

/** Faults "a plan limited by age calculated doses without asking", "a strict limit could be confirmed at exactly the limit" and "a later
 * course for a child too young to have had the earlier ones": every limit a plan states, a child just outside it. */
export async function ageFaults(data, view) {
  const faults = [], done = new Set()
  const other = data.disease.code !== 'ALL' // Leukemia may show doses before an age is typed, as approved for it (engine/ages.js)
  const kind = (plan) => `${plan.id.replace(/\d+$/, '')} ${JSON.stringify(plan.ageLimits)}`
  for (const plan of data.plans.values()) {
    if (plan.retired) continue
    for (const [n, id] of plan.courses.entries()) {
      // A child who cannot be old enough, whatever is confirmed
      const need = other ? daysBefore(data, plan, n) : 0
      const young = Math.floor((need + 1) / 30.4375) - 1 // the oldest age in whole months that is surely under it
      if (need && young >= 0 && !done.has(`${id} ${need} ${kind(plan)}`)) {
        done.add(`${id} ${need} ${kind(plan)}`)
        const app = await openCourse(data, view, plan, n)
        await child(app, young)
        await confirmAll(app)
        if (calculated(app).length) faults.push(`${plan.id}, course ${n + 1}: the courses before it take ${need} days, but doses are calculated for a child of ${young} months`)
      }
      if (n > 0 && n < plan.courses.length - 1) continue // the first and the last course
      const texts = ageTexts(plan, data.courses.get(id), n)
      const limits = [...texts.rows.flat(), ...texts.all].flatMap((t) => readAges(t).limits)
      if (plan.ageLimits?.from) limits.push({ from: plan.ageLimits.from, words: 'ageLimits.from' })
      if (plan.ageLimits?.below) limits.push({ below: plan.ageLimits.below, words: 'ageLimits.below' })
      const ages = limits.map((l) => [l.from !== undefined ? l.from - 1 : l.below, l.words]).filter(([months]) => months >= 0)
      if (limits.length && other) ages.push([null, 'no age typed'])
      for (const [months, words] of ages) {
        const key = `${id} ${months} ${words} ${kind(plan)}`
        if (done.has(key)) continue
        done.add(key)
        const app = await openCourse(data, view, plan, n)
        await child(app, months)
        if (calculated(app).length) faults.push(`${plan.id}, course ${n + 1}: the plan says "${words}", but doses are calculated ${months === null ? 'before an age is typed' : `for a child of ${months} months`}`)
      }
      // "Over 18 months" leaves 18 months out: nothing can be confirmed there, unless the page says that the guideline's rows overlap
      const strict = other ? (list) => list.flatMap((t) => readAges(t).limits).filter((l) => l.from !== undefined && /^\s*(>(?!=)|over\b|above\b|older than|more than)/i.test(l.words)) : () => []
      const everyRow = texts.rows.length && texts.rows.every((r) => strict(r).length) ? texts.rows.flatMap(strict) : []
      for (const l of [...strict(texts.all), ...everyRow]) {
        const key = `${id} strict ${l.from} ${kind(plan)}`
        if (done.has(key)) continue
        done.add(key)
        const app = await openCourse(data, view, plan, n)
        await child(app, l.from - 1)
        await confirmAll(app)
        if (calculated(app).length && !/Under review\. The guideline.s (own )?(words|rows)/.test(app.text())) faults.push(`${plan.id}, course ${n + 1}: the plan says "${l.words}", but doses can be confirmed at exactly ${l.from - 1} months`)
      }
    }
  }
  return faults
}

// Its own reading of how often in a day an order gives a drug
function inADay(row) {
  if (row.divide > 1) return row.divide
  const words = row.frequency || [row.drugdose, ...(row.instructions || []), row.guidelineText].join(' ')
  const hours = /every (4|6|8|12) hours(?! x 2)/i.exec(words)
  const often = /\b(twice|two|three|four|[2-4]) (?:times )?(?:a |per )?(?:day|daily)\b/i.exec(words)
  return /x 2$/.test(words) ? 2 : hours ? 24 / Number(hours[1]) : often ? { twice: 2, two: 2, three: 3, four: 4 }[often[1].toLowerCase()] || Number(often[1]) : 1
}

/** Fault "the calendar shows one mark a day for a drug that is given several times a day". */
export async function timesFaults(data, view) {
  const faults = [], done = new Set()
  for (const plan of data.plans.values()) {
    if (plan.retired) continue
    for (const [n, id] of plan.courses.entries()) {
      const often = data.courses.get(id).rows.filter((r) => r.drug !== 'crt' && !r.omit && inADay(r) > 1)
      if (done.has(id) || !often.length) continue
      done.add(id)
      const app = await openCourse(data, view, plan, n)
      if (!app.find('#cal-body').exists()) continue
      const lines = app.findAll('#cal-body th[scope="row"], #cal-body p').map((x) => x.text())
      for (const row of often) {
        const says = row.divideAbove ? /times a day/ : new RegExp(`(?<!\\d)${inADay(row)} times a day`)
        if (!lines.some((l) => l.startsWith(row.drugName) && says.test(l))) faults.push(`${id}, ${row.drugName}: given ${inADay(row)} times a day, which the calendar does not say`)
      }
    }
  }
  return faults
}

const TURNED = /\b(no|not|non|without|none|neither|nor|never|absent|absence)\b|\bnon-?\w|\bun-?(favou?rable|differentiated|resect|amplif)|\bincomplete/i

/** Faults "the cut-offs of the survival groups are not where the tree is read" and "a shortened label with a negation". */
export async function treeFaults(data, view) {
  const faults = []
  const popup = data.popups.find((p) => p.hyperLinkCategory === 'TCS')
  const cutoffs = (popup?.RenderDetails || []).filter((r) => r.displayCode === 'Record').map((r) => [r.tableCol1, r.tableCol2])
  for (const stratum of data.strata) {
    for (const backbone of data.disease.subtypes.filter((s) => s.strata.includes(stratum))) {
      for (const option of data.disease.filters?.[0]?.options || [null]) {
        const field = data.disease.filters?.[0]?.field
        const app = await view.go(`/${data.disease.slug}/treatment-plan?${new URLSearchParams({ stratum, backbone: backbone.code, ...(option ? { [field]: option.value } : {}) })}`)
        const where = `the tree of stratum ${stratum}, ${backbone.code}${option ? `, ${option.value}` : ''}`
        const shown = app.findAll('p').map((p) => p.text())
        for (const [group, value] of cutoffs) if (!shown.some((t) => t.includes(group) && t.includes(value))) faults.push(`${where}: the cut-off "${group} ${value}" is not shown with it`)
        const boxes = new Set(app.findAll('.tree svg g[aria-hidden] text').map((t) => t.findAll('tspan').map((s) => s.text()).join(' ').toLowerCase()))
        for (const row of data.branches.filter((b) => b.stratumCode === stratum && b.backbone === backbone.code && (!option || b[field] === option.value))) {
          for (const column of data.disease.tree.columns.filter((c) => row[c.field])) {
            const full = String((column.field === 'marker' && row.histology) || row[column.field])
            const short = column.words?.[row[column.field]] || String(row[column.field])
            if (short.length < full.length && (TURNED.test(short) || TURNED.test(full)) && !boxes.has(full.split(' ').filter(Boolean).join(' ').toLowerCase())) faults.push(`${where}: "${short}" is a shortened label beside a negation; the guideline's words are "${full}"`)
          }
        }
      }
    }
  }
  return [...new Set(faults)]
}

/** Fault "the calendar says there is no last day, although the order states a number of doses". */
export async function countFaults(data, view) {
  const faults = [], done = new Set()
  for (const plan of data.plans.values()) {
    for (const [n, id] of plan.courses.entries()) {
      const stated = data.courses.get(id).rows.filter((r) => r.goesOn).map((r) => ({ row: r, count: [r.drugdose, ...(r.instructions || []), r.total, r.guidelineText].join(' ').match(/\b(\d+)\s+(?:total\s+|more\s+)?doses\b/i)?.[1] }))
      if (done.has(id) || plan.retired || !stated.some((s) => s.count)) continue
      done.add(id)
      const calendar = (await view.go(`/${data.disease.slug}/treatment-plan/${plan.id}/${n + 1}`)).find('#cal-body')
      const text = calendar.exists() ? calendar.text() : ''
      for (const { row, count } of stated) if (count && !new RegExp(`\\b${count} doses\\b`).test(text)) faults.push(`${id}, ${row.drugName}: the order states ${count} doses, the calendar does not`)
      if (stated.every((s) => s.count) && /no last day/.test(text)) faults.push(`${id}: the calendar says there is no last day, but the orders state a number of doses`)
    }
  }
  return faults
}

// Marks of ARIA's text, or of HTML, that reached the screen as they are written
const RAW = /\*\*|\]\(|\^[^\s^]+\^|(?<![\w~])~[^\s~]+~|<\/?[a-z][^<>]*>|&(?:nbsp|amp|lt|gt|quot|#\d+);/
function raw(app, where, faults) {
  const text = app.element.textContent || ''
  const found = text.match(RAW)
  if (found) faults.push(`${where}: raw marks on the screen: "${text.slice(Math.max(0, found.index - 40), found.index + 40)}"`)
}
const click = async (app, selector, words) => {
  const button = app.findAll(selector).find((b) => !words || b.text().includes(words))
  if (!button) return false
  await button.trigger('click')
  await flushPromises()
  return true
}
const closeWindows = async (app) => { for (const b of app.findAll('dialog .btn-close')) { await b.trigger('click'); await flushPromises() } }

/** Fault "raw marks on the screen": every kind of page of a disease. */
export async function markupFaults(data, view) {
  const faults = []
  const at = `/${data.disease.slug}`
  const see = async (path) => { const app = await view.go(path); raw(app, path, faults); return app }
  for (const stratum of data.strata) {
    for (const backbone of data.disease.subtypes.filter((s) => s.strata.includes(stratum))) {
      for (const option of data.disease.filters?.[0]?.options || [null]) {
        const query = new URLSearchParams({ stratum, backbone: backbone.code, ...(option ? { [data.disease.filters[0].field]: option.value } : {}) })
        const app = await see(`${at}/treatment-plan?${query}`)
        for (const words of ['Table View', null]) {
          if (await click(app, words ? 'button' : '.stratum-label button', words)) { raw(app, `${at} ${stratum}, ${words || 'stratum definition'}`, faults); await closeWindows(app) }
        }
        if (await click(app, '.define')) { raw(app, `${at} survival groups`, faults); await closeWindows(app) }
      }
    }
  }
  const courses = new Set()
  for (const plan of data.plans.values()) {
    let app = await see(`${at}/treatment-plan/${plan.id}`)
    if (await click(app, 'button', 'View alternative regimen')) { raw(app, `${plan.id}, choice of regimen`, faults); await closeWindows(app) }
    for (const regimen of plan.alternatives) await see(`${at}/treatment-plan/${plan.id}?regimen=${encodeURIComponent(regimen)}`)
    for (const card of plan.cards.filter((c) => c.viewDetails === 'Y')) {
      const key = `card ${card.code} ${card.cardDescription} ${data.detail(plan, card)?.plans.join()}`
      if (courses.has(key)) continue
      courses.add(key)
      await see(`${at}/treatment-plan/${plan.id}?${new URLSearchParams({ details: card.code, ...(plan.alternatives.includes(card.regimen) ? { regimen: card.regimen } : {}) })}`)
    }
    for (const [n, id] of plan.courses.entries()) {
      const facts = plan.courseFacts[n]
      const key = `${id} ${facts.label} ${facts.criteria} ${facts.footnoteTexts.join()} ${facts.reviewNotes.map((x) => x.id)} ${plan.reviewNotes.map((x) => x.id)}`
      if (courses.has(key)) continue
      courses.add(key)
      app = await see(`${at}/treatment-plan/${plan.id}/${n + 1}`)
    }
  }
  for (const [s, page] of preEvaluationPages(data.preEvaluations).entries()) {
    for (const t of page.parts.keys()) await see(`${at}/pre-evaluations?section=${s + 1}&tab=${t + 1}`)
  }
  for (const section of data.risk?.sections || []) await see(`${at}/staging-risk?section=${section.id}`)
  for (const page of ['staging-risk', 'surgery-details', 'radiotherapy-details']) await see(`${at}/${page}`)
  return faults
}
