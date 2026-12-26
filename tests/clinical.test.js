import { readdirSync, readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { readDisease } from '../src/disease/engine/documents.js'

/* Statements of the ALL guideline (version 1.4), checked in the finished documents. Page numbers are those of the PDF. */
const read = (f) => JSON.parse(readFileSync(f, 'utf8'))
const docs = Object.fromEntries(readdirSync('content/ALL').filter((f) => f.startsWith('ALL_')).map((f) => [f.replace('.json', ''), read(`content/ALL/${f}`)]))
const data = readDisease(read('content/ALL/disease.json'), docs)
const rowsOf = (plan) => plan.courses.flatMap((id, n) => data.courses.get(id).rows.map((r) => ({ ...r, course: data.courses.get(id).name, n })))
const plans = [...data.plans.values()].map((p) => ({ ...p, b: p.branches[0], backbone: p.backbones[0], rows: rowsOf(p) }))
const child = plans.filter((p) => p.b.ageGroup === 'Child')
const words = (r) => (r.when || []).join(' ')
const rt = (p) => p.rows.filter((r) => r.drug === 'crt')
const ids = (list) => list.map((p) => p.id)

describe('cranial radiotherapy: who gets it (pages 107 to 109)', () => {
  test('never without an age of 2 years or older in its condition', () => {
    expect(ids(plans.filter((p) => rt(p).some((r) => !/≥2 year/.test(words(r)))))).toEqual([])
  })
  test('B-cell ALL in strata C, D and E: only for CNS 3', () => {
    const some = plans.filter((p) => p.b.subtype !== 'T-cell' && 'CDE'.includes(p.stratum))
    expect(some.length).toBeGreaterThan(50)
    expect(ids(some.filter((p) => rt(p).some((r) => !/CNS 3/.test(words(r)))))).toEqual([])
  })
  test('Down syndrome: only for CNS 3', () => {
    expect(ids(plans.filter((p) => p.b.downSyndrome === 'Yes' && rt(p).some((r) => !/CNS 3/.test(words(r)))))).toEqual([])
  })
  test('standard risk T-cell ALL on COG in strata D and E gets no preventive radiotherapy, and high risk does', () => {
    const group = (risk) => child.filter((p) => p.b.subtype === 'T-cell' && p.b.downSyndrome === 'No' && p.backbones.includes('COG') && 'DE'.includes(p.stratum) && p.b.riskGroup === risk)
    expect(ids(group('Standard'))).toHaveLength(4)
    expect(ids(group('Standard').filter((p) => rt(p).some((r) => /CNS 1/.test(words(r)))))).toEqual([])
    expect(group('High').every((p) => rt(p).some((r) => /CNS 1/.test(words(r))))).toBe(true)
  })
  test('non-high risk T-cell ALL on BFM in stratum E: preventive only from a white cell count of 100,000', () => {
    const p = data.plans.get('ALL-E-BFM-T1')
    expect(rowsOf(p).filter((r) => r.drug === 'crt' && /1200/.test(r.drugdose)).map((r) => /WBC ≥100k/.test(words(r)))).toEqual([true])
  })
})

describe('drugs that depend on a condition', () => {
  test('low-dose intrathecal cytarabine names days 8 and 29 as exceptions, never as days of giving', () => {
    const rows = plans.flatMap((p) => p.rows.filter((r) => r.drug === 'it-cytarabine-low'))
    expect(rows.length).toBeGreaterThan(20)
    expect(rows.filter((r) => r.dayList?.length || !/twice weekly \(except Days 8 and 29\)/.test(r.days))).toEqual([])
    expect(rows.filter((r) => !/CNS 3/.test(words(r)))).toEqual([])
  })
  test('pegaspargase in interim maintenance #1: only for CNS 3 in B-cell ALL of stratum A, for all in T-cell ALL and in stratum B (pages 132 to 169, 235)', () => {
    const rows = plans.filter((p) => 'AB'.includes(p.stratum)).flatMap((p) => p.rows.filter((r) => r.course === 'IM #1' && r.drug === 'pegaspargase').map((r) => ({ id: p.id, limited: /CNS 3/.test(words(r)), expected: p.stratum === 'A' && p.b.subtype !== 'T-cell' })))
    expect(rows.filter((r) => r.expected).length).toBeGreaterThan(4)
    expect(rows.filter((r) => r.limited !== r.expected)).toEqual([])
  })
  test('days that are omitted for CNS 3 stand in the drug line itself', () => {
    const notes = [...data.courses.values()].flatMap((c) => (c.notes || []).map((n) => n.text)).filter((t) => /Omit Days?|Also give on/i.test(t))
    expect(notes).toEqual([])
    expect(plans.flatMap((p) => p.rows).filter((r) => r.omitIf).every((r) => /CNS 3/.test(r.omitIf))).toBe(true)
  })
  test('nelarabine only in T-cell ALL of strata D and E, crossed out where it is not available', () => {
    const having = plans.filter((p) => p.rows.some((r) => r.drug === 'nelarabine'))
    expect(having.every((p) => p.b.subtype === 'T-cell' && 'DE'.includes(p.stratum) && p.b.downSyndrome === 'No')).toBe(true)
    expect(having.filter((p) => p.b.nelarabine === 'Not available').flatMap((p) => p.rows.filter((r) => r.drug === 'nelarabine' && !r.omit))).toEqual([])
    expect(having.filter((p) => p.b.nelarabine === 'Available').flatMap((p) => p.rows.filter((r) => r.drug === 'nelarabine' && r.omit))).toEqual([])
  })
  test('imatinib in every Philadelphia-positive plan and in no other', () => {
    expect(ids(plans.filter((p) => p.rows.some((r) => r.drug === 'imatinib') !== /Ph/.test(p.b.subtype)))).toEqual([])
  })
  test('blinatumomab exactly where the plan says that it is available', () => {
    expect(ids(plans.filter((p) => p.rows.some((r) => r.drug === 'blinatumomab') !== (p.b.blinatumomab === 'Available') && p.courses.length > 1))).toEqual([])
  })
  test('high-dose and intermediate-dose methotrexate always come with folinate', () => {
    expect(plans.flatMap((p) => p.rows.filter((r) => r.drug === 'methotrexate-iv' && !p.rows.some((x) => x.n === r.n && x.drug === 'calcium-folinate')).map(() => p.id))).toEqual([])
  })
  test('Down syndrome: folinate for every child who gets intrathecal methotrexate, never under a condition that the methotrexate does not have (pages 114, 169, 173, 177)', () => {
    const covered = (r, all) => all.some((x) => x.n === r.n && x.drug === 'calcium-folinate' && (x.when || []).every((w) => (r.when || []).includes(w)))
    const missing = plans.filter((p) => p.b.downSyndrome === 'Yes').flatMap((p) => p.rows.filter((r) => ['it-methotrexate', 'it-triple'].includes(r.drug) && !covered(r, p.rows)).map((r) => `${p.id} ${r.cycleName} ${r.days}`))
    expect(missing).toEqual([])
  })
  test('strata A and B: mercaptopurine of maintenance starts low, and 75 mg/m² is the goal (pages 131 to 137, 235)', () => {
    const some = plans.filter((p) => 'AB'.includes(p.stratum) && !(p.b.downSyndrome === 'Yes' && p.b.riskGroup === 'Standard')).flatMap((p) => p.rows.filter((r) => r.drug === 'mercaptopurine' && r.cycleName.startsWith('Maintenance')).map((r) => ({ id: p.id, r })))
    expect(some.length).toBeGreaterThan(10)
    expect(some.filter(({ r }) => !r.start || r.start.if).map((x) => x.id)).toEqual([])
    const starts = plans.flatMap((p) => p.rows.filter((r) => r.start).map((r) => ({ id: p.id, r, always: 'AB'.includes(p.stratum) })))
    expect(starts.filter(({ r, always }) => Boolean(r.start.if) === always || JSON.stringify([r.start.amount, r.start.infant ?? null]) !== JSON.stringify(r.dose.amount === 75 ? [[25, 50], r.start.infant ? [0.8, 1.7] : null] : [25, r.start.infant ? 0.8 : null])).map((x) => x.id)).toEqual([])
  })
  test('nobody waits for counts after induction without a remission (pages 187, 204, 223, 228)', () => {
    const some = plans.filter((p) => p.b.backbone === 'BFM' && p.b.riskGroup === 'High' && p.cards.some((c) => c.transferTo))
    expect(some.length).toBeGreaterThan(8)
    expect(some.filter((p) => !p.cards.some((c) => /not in complete remission.*without waiting/.test(c.cardDescription))).map((p) => p.id)).toEqual([])
  })
  test('every course says that chemotherapy is not held for low counts alone', () => {
    expect(plans.filter((p) => p.courses.some((_, n) => !data.plans.get(p.id).courseFacts[n].footnoteTexts.some((t) => /NOT be held mid-cycle/.test(t)))).map((p) => p.id)).toEqual([])
  })
  test('Down syndrome: folinate after intrathecal methotrexate in every course that has it', () => {
    const missing = plans.filter((p) => p.b.downSyndrome === 'Yes').flatMap((p) => p.courses.filter((_, n) => p.rows.some((x) => x.n === n && x.drug === 'it-methotrexate') && !p.rows.some((x) => x.n === n && x.drug === 'calcium-folinate')).map((id) => `${p.id} ${id}`))
    expect(missing).toEqual([])
  })
})

describe('infants', () => {
  const infants = plans.filter((p) => p.b.ageGroup === 'Infant')
  test('strata A and B: palliative treatment is named first, unless KMT2A-g is identified (pages 124 and 125)', () => {
    const some = infants.filter((p) => 'AB'.includes(p.stratum))
    expect(some.length).toBeGreaterThan(8)
    for (const p of some) {
      expect(p.cards[0].cardDescription).toMatch(/unless KMT2A-g is identified, the guideline recommends palliative treatment.*NO KMT2A rearrangement/) // page 122: g means germline
      expect(JSON.stringify(data.detail(p, p.cards[0]))).toMatch(/prednisolone 1 mg\/kg PO twice daily/)
    }
  })
  test('stratum C: palliative care is considered with high risk features', () => {
    for (const p of infants.filter((x) => x.stratum === 'C')) expect(p.cards[0].cardDescription).toMatch(/consider palliative care/)
  })
})

describe('when a course starts', () => {
  const start = (id, n) => data.plans.get(id).courseFacts[n - 1].criteria
  test('the same course can start on another day in another plan', () => {
    expect(start('ALL-A-COG-B1', 3)).toMatch(/^Day 29 of consolidation/)
    expect(start('ALL-C-COG-B4', 4)).toMatch(/^Day 36 of blinatumomab block #1/)
    expect(start('ALL-D-COG-T1', 4)).toMatch(/^Day 57 of consolidation/)
    expect(start('ALL-D-COG-T2', 4)).toMatch(/^Day 78 of consolidation/)
  })
  test('Protocol III: three cycles, each with its own start', () => {
    expect([6, 9, 12].map((n) => start('ALL-D-BFM-B2', n).slice(0, 26))).toEqual(['As early as possible after', 'Day 36 of IM #1, or as soo', 'Day 36 of IM #2, or as soo'])
  })
  test('the second part of a phase has its own day and its own counts', () => {
    expect(start('ALL-C-BFM-B1', 5)).toMatch(/^Day 36 of this phase.*ANC ≥500/)
    for (const p of plans) p.courses.forEach((id, n) => { if (/Part 2|IIIB/.test(data.courses.get(id).name)) expect(p.courseFacts[n].criteria).toMatch(/^Day \d+ of this phase/) })
  })
})

describe('guide pages', () => {
  const risk = Object.fromEntries(data.risk.sections.map((s) => [s.id, s]))
  test('testicular disease and steroid pre-treatment mean high risk on COG (page 89)', () => {
    expect(risk['cog-b'].important.join(' ')).toMatch(/testicular disease.*high risk.*steroid pre-treatment.*high risk/)
    expect(risk.steroids.lists).toHaveLength(4)
  })
  test('the NCI, genetic and response definitions stand under COG, not under both backbones', () => {
    expect(risk.start.tables.map((t) => t.number)).toEqual([8])
    expect(risk['cog-b'].tables.map((t) => t.number)).toEqual([12, 13, 14, 15, 16, 17, 18, 19, 20, 21])
  })
  test('tables for the end of consolidation say for whom they are', () => {
    for (const [id, number] of [['cog-b', 21], ['bfm-b', 23], ['bfm-t', 25]]) expect(risk[id].tables.find((t) => t.number === number).condition).toMatch(/^only for patients/)
  })
  test('no platelet count per litre', () => { expect(JSON.stringify(docs)).not.toMatch(/\d+k\/m?L/) })
  test('strata: only a site with every resource of Table 26 qualifies (page 98)', () => {
    const rows = data.disease.strataDefinition.rows.map((r) => [r[0], r.slice(1).filter((x) => x === 'Yes').length])
    expect(rows).toEqual([['A', 0], ['B', 2], ['C', 3], ['D', 6], ['E', 7]])
  })
  test('orchiectomy asks for a biopsy of the other side', () => { expect(JSON.stringify(docs.ALL_DISEASE_SURGERY)).toMatch(/contralateral testicle is necessary/) })
})

describe("the content expert's decisions of 25 December 2026 (sources/ALL/decisions.json)", () => {
  const infantRows = (drug) => [...data.courses.values()].filter((c) => c.infant).flatMap((c) => c.rows.filter((r) => r.drug === drug))
  test('questions 10, 11, 26 and 28: infant doses', () => {
    expect(infantRows('mercaptopurine').filter((r) => r.infantDose?.amount === 0.83)).toEqual([])
    expect(infantRows('daunorubicin').some((r) => r.infantDose?.amount === 0.83)).toBe(true) // the same number of another drug stays
    expect(infantRows('cytarabine').filter((r) => !r.infantDose)).toEqual([])
    expect(infantRows('calcium-folinate').filter((r) => r.infantDose?.per !== 'm2')).toEqual([])
    const premedication = infantRows('dexamethasone').filter((r) => /START of BLIN/.test(r.guidelineText))
    expect(premedication.map((r) => `${r.drugCode} ${r.infantDose?.amount} ${r.infantDose?.per}`)).toEqual(Array(3).fill('Dx5 5 m2'))
  })
  test('question 20: favorable high risk starts maintenance on day 64', () => {
    const late = plans.filter((p) => p.courses.some((_, n) => /Day 64 of delayed intensification/.test(data.plans.get(p.id).courseFacts[n].criteria) && /^Maintenance/.test(data.courses.get(p.courses[n]).name)))
    expect(ids(late.filter((p) => /favorable/i.test(p.b.riskGroup)))).toHaveLength(6)
    expect(plans.flatMap((p) => data.plans.get(p.id).courseFacts.filter((f) => /no start day/.test(f.criteria)))).toEqual([])
  })
  test('question 25: no day 29 for standard risk Down syndrome in stratum E, and folinate stays', () => {
    const last = data.courses.get(data.plans.get('ALL-E-COG-D1').courses.at(-1)).rows
    expect(last.filter((r) => r.drug === 'it-methotrexate').map((r) => r.days)).toEqual(['1'])
    expect(last.some((r) => r.drug === 'calcium-folinate')).toBe(true)
  })
  test('question 27: the white cell limit in BFM stratum E high risk T-cell ALL, not in stratum D', () => {
    const limited = (id) => rowsOf(data.plans.get(id)).filter((r) => r.drug === 'crt' && /1200/.test(r.drugdose)).every((r) => /WBC ≥100k/.test(words(r)))
    expect([limited('ALL-E-BFM-T2'), limited('ALL-E-BFM-IT2'), limited('ALL-D-BFM-T2'), limited('ALL-D-BFM-IT2')]).toEqual([true, true, false, false])
    // Children the limit leaves without radiotherapy: their spinal treatment is not decided yet (question 31), and the pages say so
    for (const id of ['ALL-E-BFM-T2', 'ALL-E-BFM-IT2']) {
      const p = data.plans.get(id)
      expect(p.reviewNotes.map((n) => n.question)).toContain(31)
      expect(p.courseFacts.at(-1).reviewNotes.map((n) => n.question), id).toContain(31)
    }
  })
  test('question 29: infants with T-cell ALL are high risk; the other plans open, say so and are in no tree', () => {
    const retired = [...data.plans.values()].filter((p) => p.retired)
    expect(ids(retired)).toEqual(['C', 'D', 'E'].flatMap((s) => [`ALL-${s}-BFM-IT1`, `ALL-${s}-BFM-IT3`]).sort())
    expect(data.branches.filter((b) => b.backbone === 'BFM' && b.ageGroup === 'Infant' && b.subtype === 'T-cell' && b.riskGroup !== 'High')).toEqual([])
    for (const p of retired) {
      expect(p.cards[0].cardDescription).toContain('Not to be used.')
      expect(data.plans.get(p.retired.instead).retired).toBe(null)
    }
  })
  test('no plan gives radiotherapy twice without saying so', () => {
    const silent = [...data.plans.values()].filter((p) => {
      const seen = new Set()
      return p.courses.some((id, n) => data.courses.get(id).rows.filter((r) => r.drug === 'crt').some((r) => {
        const key = `${r.guidelineText}|${words(r)}`
        const again = seen.has(key)
        seen.add(key)
        return again && !p.courseFacts[n].reviewNotes.some((x) => /^radiotherapy-(repeat|two-parts)$/.test(x.id))
      }))
    })
    expect(ids(silent)).toEqual([])
  })
})
