import { readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { dependsOnAge, doseFor, readPatient } from '../src/disease/engine/dose.js'

/* Two rules of the Wilms guideline, every expected number worked by hand from its tables:
   1. Vincristine by BSA: "For children <1 year, administer 50% of vinCRIStine dose per BSA-dosing" (page 135, the COG dose-band tables).
   2. Severe acute malnutrition in strata C-D, SIOP: "reduce vincristine and dactinomycin by one-third" (page 76), and nothing for doxorubicin. */
const disease = JSON.parse(readFileSync('content/WIL/disease.json', 'utf8'))
const rows = JSON.parse(readFileSync('content/WIL/WIL_CHEMOTHERAPY_CYCLES.json', 'utf8')).wil_chemo_cycles_val[0].diseaseSubCodes.flatMap((s) => s.chemoCycles)
const patient = (input, sam) => readPatient({ ...input, sam }).patient
const dose = (row, input, { sam = false, malnutrition = null } = {}) => doseFor(row, { infant: false, patient: patient(input, sam), disease, malnutrition })

describe('vincristine by body surface area, children under 1 year', () => {
  const vcr = rows.find((r) => r.drug === 'vincristine' && r.bands)
  test('there is a COG vincristine row with dose bands', () => { expect(vcr).toBeTruthy() })
  // 78 cm, 12.5 kg: BSA 0.52 m2, the band 0.5-0.54 m2 gives 0.74 mg (Appendix II, vincristine 1.5 mg/m2)
  const child = (months) => ({ height: '78', weight: '12.5', years: String(Math.floor(months / 12)), months: String(months % 12) })
  test('a child of 14 months gets the dose of the band: 0.74 mg', () => { const d = dose(vcr, child(14)); expect(d.text).toMatch(/^0\.74 mg/); expect(d.how).not.toMatch(/1\/2/) })
  test('a child of 10 months gets half of it: 0.37 mg, and the page says why', () => { const d = dose(vcr, child(10)); expect(d.text).toMatch(/^0\.37 mg/); expect(d.how).toMatch(/1\/2 \(children under 1 year: 50% of the vincristine dose by BSA\)/) })
  test('a child of 11 months (the last month under 1 year) gets half too', () => { expect(dose(vcr, child(11)).text).toMatch(/^0\.37 mg/) })
  test('the age is needed: a dose that depends on it is never given in full without it', () => { expect(dose(vcr, { height: '78', weight: '12.5' }).needs).toEqual(['age']) })
  test('the rule is only for vincristine given by bands', () => {
    const dact = { drug: 'dactinomycin', dose: { amount: 0.045, unit: 'mg', per: 'kg' } }
    expect(dose(dact, child(10)).text).toBe('0.56 mg')
  })
})

describe('severe acute malnutrition, SIOP in strata C and D', () => {
  const rule = disease.malnutrition.find((m) => m.id === 'sam-siop-strata-c-d')
  const kg20 = { height: '110', weight: '20', years: '5' } // BSA 0.78 m2
  test('the rule is for SIOP in strata C and D, vincristine and dactinomycin, one-third less, page 76', () => { expect(rule.strata).toEqual(['C', 'D']); expect(rule.approaches).toEqual(['SIOP']); expect(rule.drugs).toEqual(['vincristine', 'dactinomycin']); expect(rule.factor).toEqual([2, 3]); expect(rule.guidelinePage).toBe(76) })
  test('vincristine 1.5 mg/m2 x 0.78 m2 = 1.17 mg; with the tick 0.78 mg', () => {
    const vcr = { drug: 'vincristine', dose: { amount: 1.5, unit: 'mg', per: 'm2' } }
    expect(dose(vcr, kg20, { malnutrition: rule }).text).toBe('1.17 mg')
    expect(dose(vcr, kg20, { sam: true, malnutrition: rule }).text).toBe('0.78 mg')
  })
  test('dactinomycin 0.045 mg/kg x 20 kg = 0.9 mg; with the tick 0.6 mg', () => {
    const dact = { drug: 'dactinomycin', dose: { amount: 0.045, unit: 'mg', per: 'kg' } }
    expect(dose(dact, kg20, { sam: true, malnutrition: rule }).text).toBe('0.6 mg')
  })
  test('doxorubicin is not reduced by the rule (the guideline gives no number for it)', () => {
    const dox = { drug: 'doxorubicin', dose: { amount: 30, unit: 'mg', per: 'm2' } }
    expect(dose(dox, kg20, { sam: true, malnutrition: rule }).text).toBe(dose(dox, kg20, { malnutrition: rule }).text)
  })
})

describe('the Age box of the course page: shown only where a dose depends on the age', () => {
  const find = (cycle, drug) => rows.find((r) => r.cycle === cycle && r.drug === drug)
  const vcrBand = rows.find((r) => r.drug === 'vincristine' && r.bands)
  const ageTable = rows.find((r) => r.small?.by === 'age' && r.dose)
  const weightTable = rows.find((r) => r.small?.by === 'weight' && r.dose)
  test('vincristine by dose band (halved under 1 year) depends on age', () => { expect(dependsOnAge(vcrBand, { disease, infant: false })).toBe(true) })
  test('a dose with a table of reduced doses by age (AHOPCA, COG weight-based under 1 year) depends on age', () => { expect(dependsOnAge(ageTable, { disease, infant: false })).toBe(true) })
  test('a dose with a table of reduced doses by weight (SIOP) does not', () => { expect(dependsOnAge(weightTable, { disease, infant: false })).toBe(false) })
  test('a plain dose by surface area does not', () => { expect(dependsOnAge(find('CC-PRN-002', 'doxorubicin'), { disease, infant: false })).toBe(false) })
  test('the table of doses by age of a disease (leukemia) and the infant asparaginase make it depend', () => {
    expect(dependsOnAge({ drug: 'methotrexate' }, { disease: { ageDoses: { methotrexate: {} } }, infant: false })).toBe(true)
    expect(dependsOnAge({ drug: 'asparaginase', infantDose: { table: 'asparaginase' } }, { disease: {}, infant: true })).toBe(true)
    expect(dependsOnAge({ drug: 'asparaginase', infantDose: { table: 'asparaginase' } }, { disease: {}, infant: false })).toBe(false)
  })
})
