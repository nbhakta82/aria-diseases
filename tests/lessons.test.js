import { readdirSync, readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { readDisease } from '../src/disease/engine/documents.js'

/* What went wrong in earlier drafts of leukemia for the website, or is easy to get wrong. Each test is a statement of the guideline, with its page. */
const read = (f) => JSON.parse(readFileSync(f, 'utf8'))
const data = readDisease(read('content/ALL/disease.json'), Object.fromEntries(readdirSync('content/ALL').filter((f) => f.startsWith('ALL_')).map((f) => [f.replace('.json', ''), read(`content/ALL/${f}`)])))
const plans = [...data.plans.values()].map((p) => ({ ...p, b: p.branches[0], list: p.courses.map((id, n) => ({ ...data.courses.get(id), n, facts: p.courseFacts[n] })) }))
const rows = (pick) => plans.flatMap((p) => p.list.flatMap((c) => c.rows.filter((r) => pick(r, c, p)).map((r) => ({ p, c, r, where: `${p.id} ${c.name} ${r.drugName} ${r.days}`, only: [...(r.when || []), r.limit, r.omitIf].filter(Boolean).join(' ') }))))
const notes = (c) => (c.notes || []).map((n) => `${n.when.join(' ')} ${n.text}`).join(' | ')
const names = (list) => [...new Set(list.map((x) => x.where || x.id || x))]

describe('conditions stay with the drug', () => {
  test('intrathecal methotrexate on day 29 of maintenance is for the first cycles without radiotherapy only (pages 131 to 181)', () => {
    const some = rows((r, c) => /^Maintenance/.test(c.name) && r.drug === 'it-methotrexate' && r.dayList?.includes(29))
    expect(some.length).toBeGreaterThan(40)
    expect(names(some.filter((x) => !/first [24] cycles.*cRT/.test(x.only)))).toEqual([])
    // Page 179 is the one exception: question 25
    expect(names(some.filter((x) => /first 4/.test(x.only) !== (x.p.b.subtype === 'T-cell')))).toEqual(['ALL-E-COG-D1 Maintenance IT Methotrexate 29'])
  })
  test('intrathecal methotrexate every 6 weeks in BFM maintenance: B-cell intermediate risk only for CNS 3 without radiotherapy', () => {
    const some = rows((r, c, p) => /every 6 weeks/.test(r.days) && p.b.subtype === 'B-cell' && p.b.riskGroup === 'Intermediate')
    expect(some.length).toBeGreaterThan(5)
    expect(names(some.filter((x) => !/CNS 3/.test(x.only)))).toEqual([])
  })
  test('extra intrathecal days in Protocol IIIA and re-intensification part 1 are for CNS 3', () => {
    const some = rows((r, c) => /IIIA|Re-intensification.*Part 1/.test(c.name) && r.drug === 'it-methotrexate')
    expect(some.length).toBeGreaterThan(20)
    expect(names(some.filter((x) => !/CNS 3/.test(x.only)))).toEqual([])
  })
})

describe('instructions that change the next step', () => {
  test('high-dose and intermediate-dose methotrexate wait for neutrophils (ANC), not white cells', () => {
    const some = [...new Set(rows((r, c) => r.drug === 'methotrexate-iv' && !/^HR/.test(c.name)).map((x) => x.c))]
    expect(some.length).toBeGreaterThan(5)
    expect(some.filter((c) => !/Each (HD|ID)MTX dose count-dependent ANC/.test(notes(c))).map((c) => `${c.id} ${notes(c)}`)).toEqual([])
  })
  test('strata C and D: a substitute for high-dose methotrexate changes the start of interim maintenance #2 (pages 141 to 176)', () => {
    const some = plans.filter((p) => p.backbones.includes('COG') && 'CD'.includes(p.stratum) && p.list.some((c) => c.rows.some((r) => r.drug === 'methotrexate-iv')) && p.list.some((c) => c.name === 'IM #2'))
    expect(some.length).toBeGreaterThan(5)
    expect(names(some.filter((p) => !p.list.some((c) => /less than MTD in IM #1/.test(notes(c)))))).toEqual([])
  })
  test('BFM standard, intermediate and non-high risk: the induction says when to move to high risk treatment', () => {
    const some = plans.filter((p) => p.backbones[0] === 'BFM' && /Standard|Intermediate|Non-high/.test(p.b.riskGroup))
    expect(some.length).toBeGreaterThan(20)
    expect(names(some.filter((p) => !/PPR.*(HR|HIGH RISK|T-CELL)/i.test(notes(p.list[0]))))).toEqual([])
  })
  test('a transfer stays in the same stratum, age group and Down syndrome group', () => {
    const wrong = []
    for (const p of plans) for (const card of p.cards) for (const id of card.transferTo || []) {
      const to = data.plans.get(id).branches[0]
      for (const k of ['stratumCode', 'ageGroup', 'downSyndrome', 'subtype']) if (to[k] !== p.b[k]) wrong.push(`${p.id} -> ${id}: ${k}`)
    }
    expect(wrong).toEqual([])
  })
  test('every maintenance says how long it lasts', () => {
    expect(names(plans.filter((p) => p.courses.length > 1 && !p.list.some((c) => /^Maintenance/.test(c.name) && /until \d|104 weeks/.test(notes(c)))))).toEqual([])
  })
  test('imatinib: at most 800 mg a day, divided above 600 mg (pages 235 to 243)', () => {
    expect(plans.flatMap((p) => p.list.flatMap((c) => c.rows.filter((r) => r.drug === 'imatinib' && r.divideAbove !== 600).map(() => `${p.id} ${c.name}`)))).toEqual([])
    expect(names(rows((r) => r.drug === 'imatinib' && !(r.max?.amount === 800 && r.max.perDay)))).toEqual([])
  })
})

describe('schedules', () => {
  test('oral methotrexate in cycles 1 to 3 with nelarabine includes day 57 (page 146)', () => {
    const some = rows((r, c) => /Cycles 1-3/.test(c.name) && r.drug === 'methotrexate-po')
    expect(some.length).toBeGreaterThan(3)
    expect(names(some.filter((x) => !x.r.dayList?.includes(57)))).toEqual([])
  })
  test('the two schedules of T-cell maintenance with nelarabine are two courses', () => {
    for (const p of plans.filter((x) => x.b.nelarabine === 'Available')) expect(p.list.filter((c) => /^Maintenance/.test(c.name)).map((c) => c.name)).toEqual(['Maintenance – Cycles 1-3', 'Maintenance – Cycles ≥4'])
  })
  test('length of the BFM phases (page 186): consolidation 42, Protocol M 70 and re-intensification 56 days', () => {
    const p = plans.find((x) => x.id === 'ALL-D-BFM-B1')
    expect(p.list.slice(0, 5).map((c) => c.facts.phaseDays)).toEqual([35, 42, 70, 56, 56])
  })
  test('single doses are single: cyclophosphamide 500 mg/m² in Protocol III, dexamethasone before blinatumomab', () => {
    const some = rows((r, c) => (r.drug === 'cyclophosphamide' && r.dose?.amount === 500) || (r.drug === 'dexamethasone' && /prior to START of BLIN/.test(r.guidelineText)))
    expect(some.length).toBeGreaterThan(10)
    expect(names(some.filter((x) => x.r.dayList?.length !== 1 || /daily/.test(x.r.frequency || '') || !/IV|PO\/IV/.test(x.r.route)))).toEqual([])
  })
  test('cytarabine 2000 mg/m² in the high risk blocks: every 12 hours', () => {
    const some = rows((r) => r.drug === 'cytarabine' && r.dose?.amount === 2000)
    expect(some.length).toBeGreaterThan(5)
    expect(names(some.filter((x) => x.r.frequency !== 'every 12 hours'))).toEqual([])
  })
})

describe('no word of the guideline is lost', () => {
  test('every word of a drug line stands on the page, or is one of the names and fillers below', () => {
    // Short names that the page writes out, and words without a meaning of their own
    const fillers = new Set('vcr mtx mp tg crt hdmtx idmtx mtd higher starting days day on the and of dose mg kg m2 for age months maximum iv po sc im if is above divide into mins prior to start blin infusion instead give over also omit only 1 8 15 22 31'.split(' '))
    const lost = new Set()
    for (const c of data.courses.values()) for (const r of c.rows) {
      const line = r.guidelineText.replace(/\[[^\]]*age ?< ?12 months\s*\]/g, ' ')
      const shown = [r.drugName, r.drugdose.replaceAll('^', ''), r.dose?.amount, r.days, r.frequency, r.limit, r.total, r.route, r.omitIf, ...(r.when || []), r.max?.amount, ...(r.instructions || [])].join(' ').toLowerCase()
      for (const w of line.match(/[A-Za-zµ]+|\d[\d.,-]*/g) || []) for (const part of w.toLowerCase().split(',')) {
        const word = part.replace(/[.,-]+$/, '')
        if (word && !shown.includes(word) && !fillers.has(word) && !(c.infant && /^\d/.test(word))) lost.add(`${r.drugName}: "${w}" of "${r.guidelineText.slice(0, 160)}"`)
      }
    }
    expect([...lost]).toEqual([])
  })
  test('triple intrathecal treatment replaces methotrexate on the same days, it is never given on top (pages 132, 145)', () => {
    const some = rows((r) => r.drug === 'it-triple')
    expect(some.length).toBeGreaterThan(20)
    expect(names(some.filter((x) => !x.r.instructions?.some((i) => /^Instead of IT methotrexate/.test(i))))).toEqual([])
    expect(names(some.filter((x) => !x.c.rows.some((r) => r.drug === 'it-methotrexate' && /triple/.test(r.omitIf || ''))))).toEqual([])
  })
  test('dexamethasone before blinatumomab says how long before', () => {
    expect(names(rows((r) => r.drug === 'dexamethasone' && /BLIN infusion/.test(r.guidelineText) && !r.instructions?.some((i) => /30-60 minutes before the START/.test(i))))).toEqual([])
  })
})
