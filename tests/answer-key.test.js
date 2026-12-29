import { readdirSync, readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { bsaOf, doseFor, readPatient } from '../src/disease/engine/dose.js'
import { readDisease } from '../src/disease/engine/documents.js'

/* Test children: the dose on the page against the dose that other code works out from the guideline's words (pipeline/answer_key.py). */
const read = (f) => JSON.parse(readFileSync(f, 'utf8'))
const load = (code) => {
  const disease = read(`content/${code}/disease.json`)
  return { disease, data: readDisease(disease, Object.fromEntries(readdirSync(`content/${code}`).filter((f) => f.startsWith(`${code}_`)).map((f) => [f.replace('.json', ''), read(`content/${code}/${f}`)]))) }
}
const csv = (text) => {
  const rows = [...text.matchAll(/(?:^|,|\n)(?:"((?:[^"]|"")*)"|([^,\n]*))/g)]
  const out = [[]]
  for (const m of rows) { if (m[0].startsWith('\n')) out.push([]); out.at(-1).push(m[1] !== undefined ? m[1].replaceAll('""', '"') : m[2]) }
  const [head, ...body] = out.filter((r) => r.length > 1)
  return body.map((r) => Object.fromEntries(head.map((h, i) => [h, r[i]])))
}
const numbers = (t) => (t.match(/[\d.]+/g) || []).map(Number)

describe.each(readdirSync('content'))('test children: %s', (code) => {
  const { disease, data } = load(code)
  test('every dose on the pages is the one worked out from the guideline', () => {
    const key = csv(readFileSync(`sources/${code}/answer-key.csv`, 'utf8'))
    expect(key.length).toBeGreaterThan(code === 'ALL' ? 150 : 0)
    const wrong = []
    for (const k of key) {
      const course = data.courses.get(data.plans.get(k.plan).courses[k.course_number - 1])
      const { patient } = readPatient({ height: k.height_cm, weight: k.weight_kg, years: k.age_years, months: k.age_months })
      if (patient.bsa !== Number(k.bsa_m2)) wrong.push(`${k.child}: BSA ${patient.bsa}, not ${k.bsa_m2}`)
      const row = course.rows.find((r) => r.guidelineText.split(' | ')[0] === k.guideline_words)
      const got = doseFor(row, { infant: Boolean(course.infant), patient, disease })
      const a = numbers(k.right_dose), b = got.values || numbers(got.text || '')
      if (a.length !== b.length || a.some((x, i) => Math.abs(b[i] / x - 1) > 0.002) || (got.values && got.perDay !== Number(k.times_a_day)) || !got.text.includes(k.right_dose.split(' ')[1].replace(',', ''))) wrong.push(`${k.plan}, ${k.course}, ${k.drug}, ${k.child}: page ${got.text || got.none || got.needs}, key ${k.right_dose}, ${k.times_a_day} a day`)
    }
    expect(wrong).toEqual([])
  })
  test('a bigger child never gets less, and no dose passes its maximum', () => {
    const sizes = [[80, 10], [95, 14], [110, 19], [130, 28], [150, 42], [170, 60], [190, 100]]
    const wrong = [], silent = new Set()
    for (const c of data.courses.values()) for (const r of c.rows.filter((x) => x.dose && !x.omit && x.drug !== 'crt' && !x.dose.fromIM1)) {
      let last = 0
      for (const [height, weight] of c.infant ? [[50, 3], [60, 5.5], [70, 8], [80, 11]] : sizes) {
        const got = doseFor(r, { infant: Boolean(c.infant), patient: readPatient({ height, weight, years: c.infant ? 0 : 5, months: c.infant ? 7 : 0 }).patient, disease })
        if (!got.values) { silent.add(`${r.drugName}: ${got.none}`); break }
        const top = Math.max(...got.values) * got.perDay
        if (top < last || (r.max && top / (r.max.perDay ? 1 : got.perDay) > r.max.amount + 1e-9)) wrong.push(`${c.id} ${r.drugName} ${weight} kg: ${got.text}`)
        last = top
      }
    }
    expect(wrong).toEqual([])
    // Where the guideline prints no infant dose and no expert has decided one, the page says so instead of calculating. All are decided now
    expect([...silent].sort()).toEqual([])
  })
})

describe('leukemia doses', () => {
  const { disease, data } = load('ALL')
  test('imatinib: 340 mg/m² is the dose of a whole day, divided above 600 mg (page 235)', () => {
    const row = [...data.courses.values()].flatMap((c) => c.rows).find((r) => r.drug === 'imatinib')
    const at = (height, weight) => doseFor(row, { infant: false, patient: readPatient({ height, weight, years: 8 }).patient, disease }).text
    expect([at(100, 13), at(128, 26), at(175, 78)]).toEqual(['204 mg once daily', '326 mg once daily', '332 mg twice daily'])
    expect(at(190, 100)).toBe('391 mg twice daily')
  })
  test('body sizes that cannot be right are questioned', () => {
    for (const input of [{ height: 110, weight: 4570 }, { height: 1.1, weight: 20 }, { height: 110, weight: 0.2 }]) expect(readPatient(input).problems.length).toBeGreaterThan(0)
    expect(bsaOf({ height: 0, weight: 20 })).toBe(null)
  })
})
