import { readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { doseFor, readPatient } from '../src/disease/engine/dose.js'

/* Children below a weight or an age get the dose of the guideline's own table of reduced doses (Wilms, Appendix II).
   Every expected number is worked by hand from the table, not by the code. */
const disease = {}
const dose = (row, input) => doseFor(row, { infant: false, patient: readPatient(input).patient, disease })
const rows = JSON.parse(readFileSync('content/WIL/WIL_CHEMOTHERAPY_CYCLES.json', 'utf8')).wil_chemo_cycles_val[0].diseaseSubCodes.flatMap((s) => s.chemoCycles)
const row = (cycle, drug) => rows.find((r) => r.cycle === cycle && r.drug === drug)

const kg4 = { height: '55', weight: '4', years: '0', months: '2' }
const kg8 = { height: '70', weight: '8', years: '0', months: '8' }
const kg20 = { height: '110', weight: '20', years: '5' }

describe('SIOP table of reduced doses (weight under 12 kg), Wilms Africa AV', () => {
  const dact = row('CC-PRN-001', 'dactinomycin')
  const vcr = row('CC-PRN-001', 'vincristine')
  test('dactinomycin is omitted under 5 kg', () => { expect(dose(dact, kg4).none).toMatch(/Not given below 5 kg/) })
  test('dactinomycin 0.03 mg/kg from 5 to 12 kg: 8 kg gives 0.24 mg', () => { expect(dose(dact, kg8).text).toBe('0.24 mg') })
  test('vincristine 0.033 mg/kg under 5 kg: 4 kg gives 0.132 mg, shown to two decimals', () => { expect(dose(vcr, kg4).text).toBe('0.13 mg') })
  test('vincristine 0.05 mg/kg from 5 to 12 kg: 8 kg gives 0.4 mg', () => { expect(dose(vcr, kg8).text).toBe('0.4 mg') })
  test('from 12 kg the normal dose by surface area: 1.5 mg/m² x 0.78 m² is 1.17 mg', () => { expect(dose(vcr, kg20).text).toBe('1.17 mg') })
  test('weight is needed to know which dose applies', () => { expect(dose(vcr, { height: '110', years: '5' }).needs).toBeTruthy() })
})

describe('a drug that the table of reduced doses does not list (carboplatin in the SIOP table)', () => {
  // The row as the builder writes it for SIOP Bilateral Course 2 (strata C and D, built in a later step): the SIOP table has no row for carboplatin
  const carbo = { drug: 'carboplatin', dose: { amount: 200, unit: 'mg', per: 'm2' }, small: { by: 'weight', unit: 'kg', limit: 12, table: 'SIOP', steps: [], gap: "The guideline's table of reduced doses has no row for this drug" } }
  test('the row is marked as a gap', () => { expect(carbo.small.gap).toBeTruthy() })
  test('a child of 10 kg gets no dose, and the page says why', () => { expect(dose(carbo, kg8).none).toMatch(/has no dose for this drug/) })
  test('a child of 20 kg gets the normal dose', () => { expect(dose(carbo, kg20).text).toMatch(/mg$/) })
})

describe('by age: COG table (under 1 year) and AHOPCA tables (under 1 year, 1 to under 3 years)', () => {
  const cog = { drug: 'dactinomycin', dose: { amount: 0.045, unit: 'mg', per: 'kg' }, small: { by: 'age', unit: 'months', limit: 12, table: 'COG', steps: [{ below: 12, dose: { amount: 0.023, unit: 'mg', per: 'kg', each: true } }] } }
  const aho = { drug: 'vincristine', dose: { amount: 1.5, unit: 'mg', per: 'm2' }, small: { by: 'age', unit: 'months', limit: 36, table: 'AHOPCA', steps: [{ below: 12, dose: { amount: 0.025, unit: 'mg', per: 'kg', each: true } }, { below: 36, dose: { amount: 0.045, unit: 'mg', per: 'kg', each: true } }] } }
  test('COG: 6 months, 7 kg: 0.023 mg/kg x 7 kg is 0.161 mg', () => { expect(dose(cog, { height: '65', weight: '7', years: '0', months: '6' }).text).toBe('0.16 mg') })
  test('COG: from 1 year the normal dose per kg', () => { expect(dose(cog, { height: '78', weight: '10', years: '1' }).text).toBe('0.45 mg') })
  test('AHOPCA: 24 months, 10 kg: 0.045 mg/kg x 10 kg is 0.45 mg (the 1 to under 3 years table)', () => { expect(dose(aho, { height: '85', weight: '10', years: '2' }).text).toBe('0.45 mg') })
  test('AHOPCA: 8 months, 8 kg: 0.025 mg/kg x 8 kg is 0.2 mg (the under 1 year table)', () => { expect(dose(aho, { height: '70', weight: '8', years: '0', months: '8' }).text).toBe('0.2 mg') })
  test('age is needed', () => { expect(dose(cog, { height: '78', weight: '10' }).needs).toEqual(['age']) })
})

describe('carboplatin below 12 kg in SIOP HR-1 and HR-2 course 2: the dose named by the content expert (SIOP UMBRELLA protocol 2016, page 67)', () => {
  const carbo = rows.find((r) => r.drug === 'carboplatin' && r.small?.source)
  const kg4 = { height: '55', weight: '4', years: '0', months: '2' }
  test('the row is there, with its source', () => { expect(carbo).toBeTruthy(); expect(carbo.small.source).toMatch(/page 67/) })
  test('under 5 kg: 4.4 mg/kg x 4 kg = 17.6 mg, and the page says where the dose comes from', () => { const d = dose(carbo, kg4); expect(d.text).toBe('17.6 mg'); expect(d.how).toMatch(/SIOP UMBRELLA protocol 2016, page 67/) })
  test('5 to 12 kg: 6.6 mg/kg x 8 kg = 52.8 mg', () => { expect(dose(carbo, kg8).text).toBe('52.8 mg') })
  test('from 12 kg the dose by surface area: 200 mg/m2 x 0.78 m2 = 156 mg', () => { expect(dose(carbo, kg20).text).toBe('156 mg') })
})

describe('doxorubicin below 12 kg: 1.66 mg/kg from 5 to 12 kg, the figure of the SIOP protocol page 67 that the content expert chose over the 1.7 of Appendix II', () => {
  const dox = rows.find((r) => r.cycle === 'CC-PRN-002' && r.drug === 'doxorubicin')
  const kg4 = { height: '55', weight: '4', years: '0', months: '2' }
  test('under 5 kg: 1.1 mg/kg x 4 kg = 4.4 mg', () => { expect(dose(dox, kg4).text).toBe('4.4 mg') })
  test('5 to 12 kg: 1.66 mg/kg x 8 kg = 13.28 mg, shown as 13.3 mg (not 1.7 x 8 = 13.6), and the page names the source', () => { const d = dose(dox, kg8); expect(d.values[0]).toBeCloseTo(13.28, 6); expect(d.text).toBe('13.3 mg'); expect(d.how).toMatch(/page 67/) })
})
