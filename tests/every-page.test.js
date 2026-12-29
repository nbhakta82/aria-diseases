import { existsSync, readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { pageFaults } from '../src/disease/engine/pagekinds.js'
import { radiotherapyGaps } from '../src/disease/engine/radiotherapy.js'
import { DISEASES } from '../src/disease/index.js'
import { ageFaults, countFaults, markupFaults, reader, timesFaults, treeFaults } from './walk.js'

/* Faults found when a second disease was built (docs/LESSONS.md), looked for on the pages of every folder in content/. */
const LONG = 600000

describe.each(DISEASES.map((d) => [d.code, d]))('%s', (code, disease) => {
  const open = async () => { const view = await reader(); return { view, data: await view.pages.context.read(disease.slug) } }
  const check = async (look) => {
    const { view, data } = await open()
    const faults = await look(data, view)
    view.close()
    expect(faults.slice(0, 10)).toEqual([])
  }
  test('every kind of page is built, or has a written reason', () => {
    const why = `sources/${code}/pages.json`
    return check((data) => pageFaults(data, existsSync(why) ? JSON.parse(readFileSync(why, 'utf8')).notBuilt : JSON.parse(readFileSync('scripts/not-built.json', 'utf8'))[code] || {}))
  }, LONG)
  test('an alternative regimen with radiotherapy says so on a radiotherapy card', () => check((data) => radiotherapyGaps(data)), LONG)
  test('no dose outside an age limit that a plan states, unless it is confirmed; none at a strict limit, or before the earlier courses can be over', () => check(ageFaults), LONG)
  test('a stated number of doses is on the calendar', () => check(countFaults), LONG)
  test('the calendar says how many times a day', () => check(timesFaults), LONG)
  test('the cut-offs stand with each tree, and no shortened label turns a finding round', () => check(treeFaults), LONG)
  test('no screen shows raw marks', () => check(markupFaults), LONG)
})
