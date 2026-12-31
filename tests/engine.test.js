import { readdirSync, readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { calendarOf, parseDays } from '../src/disease/engine/days.js'
import { bsaOf, doseFor, readPatient } from '../src/disease/engine/dose.js'
import { pieces } from '../src/disease/engine/text.js'
import { layoutTree, rowsOf, treeFor, treeParts } from '../src/disease/engine/tree.js'
import { readDisease } from '../src/disease/engine/documents.js'
import { treeFiles } from '../scripts/trees.mjs'

const CODES = readdirSync('content')
const disease = JSON.parse(readFileSync('content/ALL/disease.json', 'utf8'))
const dose = (row, input, infant = false) => doseFor(row, { infant, patient: readPatient(input).patient, disease })
const five = { height: '110', weight: '20', years: '5' }
const infant = { height: '65', weight: '7', years: '0', months: '7' }
const vcr = { drug: 'vincristine', dose: { amount: 1.5, unit: 'mg', per: 'm2' }, infantDose: { amount: 0.05, unit: 'mg', per: 'kg' }, max: { amount: 2, unit: 'mg' } }

describe('doses', () => {
  test('body surface area by Mosteller, two decimals', () => { expect(bsaOf({ height: 110, weight: 20 })).toBe(0.78) })
  test('per square metre, with the maximum', () => {
    expect(dose(vcr, five).text).toBe('1.17 mg')
    expect(dose(vcr, { height: '170', weight: '65', years: '16' }).text).toBe('2 mg')
  })
  test('infants per kilogram', () => { expect(dose(vcr, infant, true).text).toBe('0.35 mg') })
  test('pegaspargase for infants: by body surface area, reduced by age (Table 33)', () => {
    const peg = { drug: 'pegaspargase', dose: { amount: 2500, unit: 'IU', per: 'm2' }, infantDose: { table: 'asparaginase' } }
    const at = (months, days = '0') => dose(peg, { height: '60', weight: '6', years: '0', months, days }, true).values[0] / (2500 * bsaOf({ height: 60, weight: 6 }))
    expect([at('0', '3'), at('0', '7'), at('5', '30'), at('6'), at('11')].map((x) => Math.round(x * 100))).toEqual([50, 70, 70, 80, 80])
  })
  test('under one month pegaspargase asks for the days, because the first week has another reduction', () => {
    const peg = { drug: 'pegaspargase', dose: { amount: 2500, unit: 'IU', per: 'm2' }, infantDose: { table: 'asparaginase' } }
    for (const age of [{ years: '0' }, { months: '0' }]) expect(dose(peg, { height: '50', weight: '3.5', ...age }, true).needs).toEqual(['days'])
  })
  test('intrathecal methotrexate by age, each border on the right side (Table 27)', () => {
    const it = { drug: 'it-methotrexate' }
    expect([['0', '11'], ['1', '0'], ['2', '0'], ['3', '0'], ['8', '11'], ['9', '0']].map(([years, months]) => dose(it, { years, months }, years === '0').text)).toEqual(['6 mg', '8 mg', '10 mg', '12 mg', '12 mg', '15 mg'])
    expect(dose(it, five, false).how).toBe('Age 5 years')
  })
  test('something missing is asked for, never guessed', () => {
    expect(dose(vcr, {}).needs).toEqual(['height', 'weight'])
    expect(dose({ drug: 'it-methotrexate' }, { height: '110', weight: '20' }).needs).toEqual(['age'])
    expect(readPatient({ height: '11', weight: '20' }).problems).toHaveLength(1)
  })
  test('an age that is wrong in one part is asked for again, never read as a newborn', () => {
    const it = { drug: 'it-methotrexate' }
    for (const age of [{ years: '0', months: '14' }, { years: '30', months: '0' }]) { expect(readPatient(age).problems).toHaveLength(1); expect(dose(it, age).none).toMatch(/^Correct/); expect(dose(vcr, { height: '110', weight: '20', ...age }).none).toMatch(/^Correct/) }
  })
  test('a slip in the decimal point of the weight gives no dose', () => {
    expect(dose(vcr, { height: '66', weight: '75', years: '0', months: '7' }, true).none).toMatch(/^Correct/)
    for (const [height, weight] of [['40', '1.5'], ['50', '3.5'], ['66', '7.5'], ['120', '18'], ['170', '150']]) expect(readPatient({ height, weight }).problems).toEqual([])
  })
  test('a decimal comma is a decimal point, and words are not a number', () => {
    expect(readPatient({ height: '66', weight: '7,5', years: '0', months: '7' }).patient.weight).toBe(7.5)
    expect(readPatient({ height: '66', weight: 'seven' }).problems).toEqual(['Weight must be a number.'])
  })
  test('height and weight must fit the age', () => {
    expect(readPatient({ height: '150', weight: '42', years: '0', months: '7' }).problems).toHaveLength(1)
    expect(readPatient({ height: '70', weight: '8', years: '9' }).problems).toHaveLength(1)
    expect(readPatient({ height: '75', weight: '10', years: '1', months: '0' }).problems).toEqual([])
  })
  test('days that are no longer on the screen do not count', () => {
    expect(readPatient({ years: '', months: '', days: '7' }).patient.ageMonths).toBe(null)
    expect(readPatient({ years: '1', months: '0', days: '20' }).patient.ageMonths).toBe(12)
  })
  test('the first birthday does not change pegaspargase in the middle of an infant course (page 127)', () => {
    const peg = { drug: 'pegaspargase', dose: { amount: 2500, unit: 'IU', per: 'm2' }, infantDose: { table: 'asparaginase' } }
    const at = (years, months) => dose(peg, { height: '68', weight: '8', years, months, days: '' }, true).text
    expect(at('1', '0')).toBe(at('0', '11'))
  })
  test('a starting dose is shown as the start, and the dose of the table as the goal', () => {
    const mp = { drug: 'mercaptopurine', dose: { amount: 75, unit: 'mg', per: 'm2' }, infantDose: { amount: 2.5, unit: 'mg', per: 'kg' }, frequency: 'once daily', start: { amount: [25, 50], infant: [0.8, 1.7], unit: 'mg', per: 'm2' } }
    const child = dose(mp, { height: '120', weight: '30', years: '5' })
    expect([child.start.text, child.text]).toEqual(['25-50 mg once daily', '75 mg once daily'])
    expect(dose(mp, infant, true).start.text).toBe('5.6-11.9 mg once daily')
  })
  test('a plan for older children gives an infant no dose, and the other way round', () => {
    expect(dose(vcr, infant).none).toMatch(/12 months or older/)
    expect(dose(vcr, five, true).none).toMatch(/under 12 months/)
  })
  test('a drug that is not available has no dose', () => { expect(dose({ ...vcr, omit: 'Nelarabine is not available' }, five).none).toMatch(/^Not given/) })
})

describe('days, text and tree', () => {
  test('ranges and single days', () => {
    expect(parseDays('1-3, 8')).toEqual([1, 2, 3, 8])
    expect(parseDays('twice weekly (except Days 8 and 29) until CSF negative x 3')).toEqual([])
  })
  test('the calendar runs to the end of the course and leaves out what is not given', () => {
    const c = calendarOf({ length: '28 days', rows: [{ drug: 'vincristine', days: '1, 8', dayList: [1, 8] }, { drug: 'nelarabine', days: '1-5', dayList: [1, 2, 3, 4, 5], omit: 'Nelarabine is not available' }] })
    expect(c.days).toHaveLength(28)
    expect(c.lines.map((l) => l.row.drug)).toEqual(['vincristine'])
  })
  test('the calendar keeps words for what has no fixed day', () => {
    const c = calendarOf({ rows: [{ drug: 'vincristine', days: '1, 8', dayList: [1, 8] }, { drug: 'it-cytarabine-low', days: 'twice weekly' }] })
    expect(c.days).toHaveLength(8)
    expect(c.lines[1].words).toBe('twice weekly')
  })
  test("ARIA's text marks", () => { expect(pieces('5 g/m^2^ **now**').map((p) => p.tag)).toEqual([undefined, 'sup', undefined, 'strong']); expect(pieces('~6.5% stroke risk; ~10% later').map((p) => p.tag)).toEqual([undefined]) })
  test('every plan of the tree gets a box, and an unused column takes no room', () => {
    const t = layoutTree([{ a: 'x', plan: 1 }, { a: 'y', plan: 2 }], [{ field: 'a', label: 'A' }, { field: 'b', label: 'B' }], { root: 'R' })
    expect(t.plans).toHaveLength(2)
    expect(t.heads.map((h) => h.text)).toEqual(['A', 'Treatment Plan'])
  })
  test.each(CODES)('%s: in every tree of the pages no line runs through a box, and no two boxes touch', (code) => {
    const files = treeFiles(code)
    const wrong = []
    for (const [name, svg] of Object.entries(files)) {
      const tags = (tag) => [...svg.matchAll(new RegExp(`<${tag} ([^>]*)>`, 'g'))].map((m) => Object.fromEntries([...m[1].matchAll(/([\w-]+)="([^"]*)"/g)].map((a) => [a[1], Number(a[2])])))
      const boxes = tags('rect').filter((r) => r.rx === 10)
      // The diagnosis box is the first one: the spine of its branches runs through its middle, under it
      const [root, ...others] = boxes
      if (!tags('line').some((l) => l.x1 === l.x2 && Math.abs(l.x1 - (root.x + root.width / 2)) < 1)) wrong.push(`${name}: the branches do not hang from the middle of the diagnosis box`)
      for (const l of tags('line')) for (const b of others) if (Math.max(l.x1, l.x2) > b.x + 0.5 && Math.min(l.x1, l.x2) < b.x + b.width - 0.5 && Math.max(l.y1, l.y2) > b.y + 0.5 && Math.min(l.y1, l.y2) < b.y + b.height - 0.5) wrong.push(`${name}: line ${l.x1},${l.y1} to ${l.x2},${l.y2}`)
      boxes.forEach((a, i) => boxes.slice(i + 1).forEach((b) => { if (a.x < b.x + b.width + 4 && b.x < a.x + a.width + 4 && a.y < b.y + b.height + 4 && b.y < a.y + a.height + 4) wrong.push(`${name}: boxes at ${a.x},${a.y} and ${b.x},${b.y}`) }))
    }
    expect(wrong).toEqual([])
  })
  test.each(CODES)('%s: following the lines from a plan back to the diagnosis reads exactly the path of that plan', (code) => {
    const disease = JSON.parse(readFileSync(`content/${code}/disease.json`, 'utf8'))
    const data = readDisease(disease, Object.fromEntries(readdirSync(`content/${code}`).filter((f) => f.startsWith(`${code}_`)).map((f) => [f.replace('.json', ''), JSON.parse(readFileSync(`content/${code}/${f}`, 'utf8'))])))
    const wrong = []
    let checked = 0
    const filter = disease.filters?.[0]
    for (const stratum of disease.strata) for (const s of disease.subtypes.filter((x) => x.strata.includes(stratum))) for (const age of filter?.options || [null]) {
      const rows = rowsOf(data, stratum, s.code, age ? { [filter.field]: age.value } : {})
      // one tree for the rows, or one for each table of the guideline where the disease draws them so (tree.byTable)
      for (const part of treeParts(rows, disease.tree)) {
      const t = layoutTree(part, disease.tree.columns, { root: treeFor(part, disease.tree).root })
      const right = (n) => [n.x + n.w, n.y + n.h / 2]
      // A line leads from left to right, or along a fork up or down. Walking back: left along a level line, then to where the fork is fed
      const back = (x, y) => {
        const words = []
        for (let turn = 0; turn < 40; turn++) {
          const box = t.nodes.find((n) => Math.abs(right(n)[0] - x) < 1 && Math.abs(right(n)[1] - y) < 1)
          if (box?.root) return words
          if (box) { words.unshift(box.lines.join(' ')); x = box.x; continue }
          const level = t.lines.find(([a, b]) => a[1] === b[1] && Math.abs(a[1] - y) < 1 && Math.abs(b[0] - x) < 1 && a[0] < x - 1)
          if (level) { x = level[0][0]; continue }
          const fork = t.lines.find(([a, b]) => a[0] === b[0] && Math.abs(a[0] - x) < 1 && y >= Math.min(a[1], b[1]) - 1 && y <= Math.max(a[1], b[1]) + 1)
          if (!fork) return null
          const root = t.nodes[0]
          if (Math.abs(root.x + root.w / 2 - x) < 1) return words
          const feeds = t.lines.filter(([a, b]) => a[1] === b[1] && Math.abs(b[0] - x) < 1 && a[0] < x - 1 && a[1] >= Math.min(fork[0][1], fork[1][1]) - 1 && a[1] <= Math.max(fork[0][1], fork[1][1]) + 1)
          const feed = feeds.find(([a]) => t.nodes.some((n) => Math.abs(right(n)[0] - a[0]) < 1 && Math.abs(right(n)[1] - a[1]) < 1))
          if (!feed) return null
          y = feed[0][1]; x = feed[0][0]
        }
        return null
      }
      for (const p of t.plans) {
        const expected = disease.tree.columns.filter((c) => p.row[c.field]).map((c) => c.words?.[p.row[c.field]] || p.row[c.field])
        const read = back(p.x, p.y + p.h / 2)
        checked++
        if (JSON.stringify(read) !== JSON.stringify(expected)) wrong.push(`${stratum} ${s.code} ${age?.value || ''} ${p.row.plan}: the lines say ${read}, the list says ${expected}`)
      }
      }
    }
    expect(wrong).toEqual([])
    expect(checked).toBe(data.branches.length)
  })
  test.each(CODES)('%s: the SVG files of content/ are the trees of today (node scripts/trees.mjs writes them)', (code) => {
    const files = treeFiles(code)
    expect(readdirSync(`content/${code}/trees`).sort()).toEqual(Object.keys(files).sort())
    for (const [name, svg] of Object.entries(files)) expect(readFileSync(`content/${code}/trees/${name}`, 'utf8'), name).toBe(svg)
  })
})
