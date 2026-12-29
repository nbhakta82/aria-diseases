// @vitest-environment node
import { execFileSync, spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { approved, at, compare, exitCode, loadEngine, now, outcome, today } from '../scripts/clinical-effect.mjs'

/* The list of what changes for patients (RULES.md, R10). A difference that it misses lets a change of doses pass unsaid. */
const current = outcome(now, 'ALL')

describe('what would change for patients', () => {
  test('the same documents and the same calculator: no difference', () => {
    const found = compare(current, outcome(now, 'ALL'))
    expect([...found.groups, ...found.texts]).toEqual([])
    expect(found.touched + found.added).toBe(0)
  })

  // The script used to work out both versions with today's calculator, and could not see this
  test('a change of the calculator alone is listed, with the plans that use the drug', () => {
    const halved = (row, patient) => today.doseFor(row.drug === 'vincristine' && row.max ? { ...row, max: { ...row.max, amount: row.max.amount / 2 } } : row, patient)
    const found = compare(current, outcome(now, 'ALL', { ...today, doseFor: halved }))
    expect(found.touched).toBeGreaterThan(0)
    expect([...found.groups.keys()].filter((g) => !/vincristine/i.test(g.split('\n')[0]))).toEqual([])
    expect([...found.groups.values()].flat()).toContain('ALL-A-COG-B1')
  })

  // 2 mg lowered to 1.8 mg: the 8-year-old's 1.44 mg stays, so only a large patient shows it
  test('a lower maximum that only the large adolescent reaches is listed', () => {
    const lower = (row, patient) => today.doseFor(row.drug === 'vincristine' && row.max ? { ...row, max: { ...row.max, amount: 1.8 } } : row, patient)
    const found = compare(current, outcome(now, 'ALL', { ...today, doseFor: lower }))
    expect([...found.groups.values()].flat()).toContain('ALL-A-COG-B1')
    for (const group of found.groups.keys()) {
      const [, was, is] = group.split('\n')
      expect(was).toContain('8 years, 26 kg: 1.44 mg; 16 years, 78 kg: 2 mg')
      expect(is).toContain('8 years, 26 kg: 1.44 mg; 16 years, 78 kg: 1.8 mg')
    }
  })

  // The children of the list cannot show this: in courses for infants the script must work out doses for infants
  test('a change of the calculator that only reaches infants is listed, in courses for infants only', () => {
    const calculator = (change) => outcome(now, 'ALL', { ...today, doseFor: (row, given) => today.doseFor(row, given.infant ? change(given) : given) })
    expect([...compare(current, calculator((given) => given)).groups]).toEqual([])
    const heavier = (given) => ({ ...given, patient: { ...given.patient, weight: given.patient.weight * 2 } })
    const found = compare(current, calculator(heavier))
    expect(found.texts).toEqual([])
    expect(found.touched).toBeGreaterThan(0)
    for (const group of found.groups.keys()) {
      const [, was, is] = group.split('\n')
      for (const text of [was, is]) {
        expect(text).toContain('7 months, 7.5 kg: ')
        expect(text).toContain('2 months, 5 kg: ')
        expect(text).not.toContain('8 years, 26 kg')
      }
    }
    const files = now.list('content/ALL').filter((f) => f.startsWith('ALL_'))
    const data = today.readDisease(now.read('content/ALL/disease.json'), Object.fromEntries(files.map((f) => [f.replace('.json', ''), now.read(`content/ALL/${f}`)])))
    const forInfants = [...data.plans.values()].filter((p) => p.courses.some((id) => data.courses.get(id).infant)).map((p) => p.id)
    expect([...new Set([...found.groups.values()].flat())].sort()).toEqual(forInfants.sort())
  })

  test('the calculator of a committed version is loaded, works, and leaves no folder behind', async () => {
    const engine = await loadEngine('HEAD')
    expect(engine.failed).toBeUndefined()
    expect(engine.doseFor).not.toBe(today.doseFor)
    expect(existsSync(engine.temp)).toBe(false)
    const version = at('HEAD')
    const read = (name) => version.read(`content/ALL/${name}.json`)
    const row = Object.values(read('ALL_CHEMOTHERAPY_CYCLES')).find(Array.isArray)[0].diseaseSubCodes
      .flatMap((s) => s.chemoCycles).find((r) => r.drug === 'vincristine' && r.dose?.per === 'm2')
    const { patient } = engine.readPatient({ height: 128, weight: 26, years: 8 })
    expect(engine.doseFor(row, { infant: false, patient, disease: read('disease') }).text).toMatch(/^[\d.]+ mg/)
    expect(approved(version, 'ALL', engine).reason).toBeUndefined()
  })

  test('a calculator that cannot be loaded or fails is reported, and today\'s is used instead', async () => {
    const engine = await loadEngine('no-such-version')
    expect(engine.failed).toContain('no-such-version')
    expect(approved(now, 'ALL', engine)).toEqual({ outcome: current, reason: engine.failed })
    const broken = { ...today, doseFor: () => { throw new Error('broken calculator') } }
    expect(approved(now, 'ALL', broken)).toEqual({ outcome: current, reason: 'broken calculator' })
  })

  test('run as a command, the script prints the list', () => {
    const text = execFileSync(process.execPath, ['scripts/clinical-effect.mjs', '--base', 'HEAD'], { encoding: 'utf8', env: { ...process.env, GITHUB_STEP_SUMMARY: '' } })
    expect(text).toContain('## What changes for patients')
    expect(text).not.toContain('could not be run')
  })

  test('words explain a listed difference, but cannot make up for a comparison that was not made', () => {
    expect(exitCode({ fallback: 1, words: 1 }, true)).toBe(1)
    expect(exitCode({ fallback: 1 }, false)).toBe(0)
    expect(exitCode({ notCompared: 1, words: 1 }, true)).toBe(1)
    expect(exitCode({ listed: 3, words: 1 }, true)).toBe(0)
    expect(exitCode({ listed: 3 }, true)).toBe(1)
    expect(exitCode({}, true)).toBe(0)
  })

  // With no folder for temporary files the approved calculator cannot be loaded
  test('run as a command without the approved calculator, the script fails only with --require-words', () => {
    const nowhere = 'no-such-folder'
    const env = { ...process.env, TMPDIR: nowhere, TMP: nowhere, TEMP: nowhere, GITHUB_STEP_SUMMARY: '' }
    const run = (...more) => spawnSync(process.execPath, ['scripts/clinical-effect.mjs', '--base', 'HEAD', ...more], { encoding: 'utf8', env })
    const [required, byHand] = [run('--require-words'), run()]
    expect([required.status, byHand.status]).toEqual([1, 0])
    expect(required.stdout).toContain('words alone do not pass this')
    expect(byHand.stdout).toBe(required.stdout)
  })
})
