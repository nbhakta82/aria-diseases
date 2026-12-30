import { readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { doseFor, readPatient, reductionFor } from '../src/disease/engine/dose.js'

/* Severe acute malnutrition, strata A and B: "reduce all chemotherapy doses by one-third until nutritional recovery" (guideline page 76).
   Every expected number is worked by hand: the dose of the table x 2/3. */
const disease = JSON.parse(readFileSync('content/WIL/disease.json', 'utf8'))
const rule = disease.malnutrition[0]
const rows = JSON.parse(readFileSync('content/WIL/WIL_CHEMOTHERAPY_CYCLES.json', 'utf8')).wil_chemo_cycles_val[0].diseaseSubCodes.flatMap((s) => s.chemoCycles)
const row = (cycle, drug) => rows.find((r) => r.cycle === cycle && r.drug === drug)
const child = (input, sam) => readPatient({ ...input, sam }).patient
const dose = (r, input, sam, malnutrition = rule) => doseFor(r, { infant: false, patient: child(input, sam), disease: {}, malnutrition })

const kg20 = { height: '110', weight: '20', years: '5' } // BSA 0.78 m2
const kg8 = { height: '70', weight: '8', years: '0', months: '8' }

describe('the rule of the disease', () => {
  test('it is for strata A and B, one-third less, from the guideline page 76', () => { expect(rule.strata).toEqual(['A', 'B']); expect(rule.factor).toEqual([2, 3]); expect(rule.guidelinePage).toBe(76) })
  test('it reduces chemotherapy, not G-CSF or mesna', () => { expect(reductionFor({ drug: 'filgrastim' }, { sam: true }, rule)).toBe(1); expect(reductionFor({ drug: 'mesna' }, { sam: true }, rule)).toBe(1); expect(reductionFor({ drug: 'vincristine' }, { sam: true }, rule)).toBeCloseTo(2 / 3) })
  test('nothing is reduced unless the reader ticks severe acute malnutrition', () => { expect(reductionFor({ drug: 'vincristine' }, { sam: false }, rule)).toBe(1); expect(reductionFor({ drug: 'vincristine' }, { sam: true }, null)).toBe(1) })
})

describe('doses of Wilms Africa AV (CC-PRN-001) for a child of 20 kg, 110 cm (0.78 m2)', () => {
  const vcr = row('CC-PRN-001', 'vincristine')
  test('without the tick: 1.5 mg/m2 x 0.78 m2 is 1.17 mg', () => { expect(dose(vcr, kg20, false).text).toBe('1.17 mg') })
  test('with the tick: 1.17 mg x 2/3 is 0.78 mg, and the page says why', () => { const d = dose(vcr, kg20, true); expect(d.text).toBe('0.78 mg'); expect(d.how).toMatch(/2\/3 \(severe acute malnutrition\)/) })
  test('dactinomycin 0.045 mg/kg x 20 kg is 0.9 mg; with the tick 0.6 mg', () => { const dact = row('CC-PRN-001', 'dactinomycin'); expect(dose(dact, kg20, false).text).toBe('0.9 mg'); expect(dose(dact, kg20, true).text).toBe('0.6 mg') })
  test('doxorubicin of AVD6: the dose per m2 x 0.78 m2, then x 2/3', () => {
    const dox = row('CC-PRN-002', 'doxorubicin'); const full = dox.dose.amount * 0.78
    expect(dose(dox, kg20, false).text).toBe(`${Number(full.toFixed(full >= 10 ? 1 : 2))} mg`)
    const cut = full * 2 / 3
    expect(dose(dox, kg20, true).text).toBe(`${Number(cut.toFixed(cut >= 10 ? 1 : 2))} mg`)
  })
})

describe('children below 12 kg: the dose of the SIOP table, then the same reduction', () => {
  test('dactinomycin 0.03 mg/kg from 5 to 12 kg: 8 kg gives 0.24 mg; with the tick 0.16 mg', () => { const dact = row('CC-PRN-001', 'dactinomycin'); expect(dose(dact, kg8, false).text).toBe('0.24 mg'); expect(dose(dact, kg8, true).text).toBe('0.16 mg') })
})

describe('a dose that the calculator cannot reduce is never given in full without saying so', () => {
  const made = { drug: 'vincristine', dose: { amount: 1.5, unit: 'mg', per: 'm2' }, bands: [{ from: 0.25, to: 0.59, dose: 0.5 }, { from: 0.6, to: 9, dose: 1.5 }] }
  test('a dose by band with the tick gives no number', () => { expect(dose(made, kg20, true).none).toMatch(/does not reduce this dose/) })
  test('the same dose without the tick is the band dose', () => { expect(dose(made, kg20, false).text).toBe('1.5 mg') })
})
