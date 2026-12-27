import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { readDisease } from '../src/disease/engine/documents.js'

/* Lessons that hold for every disease (docs/LESSONS.md). A new folder in content/ is checked without anybody adding it here.
   The doses of every disease are checked in answer-key.test.js, its trees in engine.test.js, its comparison with ARIA in instructions.test.js. */
const read = (f) => JSON.parse(readFileSync(f, 'utf8'))
const load = (code) => readDisease(read(`content/${code}/disease.json`), Object.fromEntries(readdirSync(`content/${code}`).filter((f) => f.startsWith(`${code}_`)).map((f) => [f.replace('.json', ''), read(`content/${code}/${f}`)])))

describe.each(readdirSync('content'))('%s', (code) => {
  const data = load(code)

  test('the records of its readings and open points are there (docs/ADD-A-DISEASE.md)', () => {
    const records = ['amg-tables.json', 'second-reading.json', 'second-reading-settled.json', 'answer-key.csv', 'review.json'].map((f) => `sources/${code}/${f}`)
    expect(records.filter((f) => !existsSync(f))).toEqual([])
  })
  test('the second reading covers every backbone, stratum, subtype and age group (rule R8)', () => {
    const sample = new Set(read(`sources/${code}/second-reading.json`).plans.map((p) => p.plan))
    const missing = []
    for (const field of ['backbone', 'stratumCode', 'subtype', 'ageGroup']) {
      const seen = new Set(data.branches.filter((b) => sample.has(b.plan)).map((b) => b[field]))
      for (const value of new Set(data.branches.map((b) => b[field]))) if (!seen.has(value)) missing.push(`${field} ${value}`)
    }
    expect(missing).toEqual([])
  })
  test('statements of its guideline are tests of their own', () => {
    const     own = readdirSync('tests').filter((f) => f.endsWith('.test.js') && !['every-disease.test.js', 'answer-key.test.js', 'engine.test.js', 'instructions.test.js'].includes(f))
    expect(own.filter((f) => readFileSync(`tests/${f}`, 'utf8').includes(`content/${code}/`))).not.toEqual([])
  })
  test('a plan that is not to be used names one that is', () => {
    const wrong = [...data.plans.values()].filter((p) => p.retired && data.plans.get(p.retired.instead)?.retired !== null)
    expect(wrong.map((p) => p.id)).toEqual([])
  })
  test('the pages say which guideline and version they show', () => {
    expect(data.disease.guideline?.name && data.disease.guideline?.version).toBeTruthy()
  })
})
