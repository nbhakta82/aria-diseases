/* Doses for one patient, straight from the guideline's dose in the course row. Nothing is rounded to tablets or vials. */
const DAYS_IN_MONTH = 30.4375

/** Mosteller, rounded to two decimals first, as ARIA does. */
export const bsaOf = ({ height, weight }) => (height > 0 && weight > 0 ? Math.round(Math.sqrt((height * weight) / 3600) * 100) / 100 : null)

export const LIMITS = { height: [35, 210], weight: [1.5, 160], years: [0, 25], months: [0, 11], days: [0, 30] }
const num = (v) => (String(v ?? '').trim() === '' || v === null || v === undefined || Number.isNaN(Number(String(v).replace(',', '.'))) ? null : Number(String(v).replace(',', '.'))) // 7,5 is 7.5

/** What was typed -> numbers, and a sentence for everything that cannot be right. */
export function readPatient(input) {
  const typed = (k) => String(input[k] ?? '').trim() !== ''
  const p = Object.fromEntries(Object.keys(LIMITS).map((k) => [k, num(input[k])]))
  const problems = []
  // Days are asked for only in the first month. What the reader can no longer see must not count.
  const newborn = !p.years && !p.months && (typed('years') || typed('months'))
  if (!newborn) p.days = null
  for (const [k, [low, high]] of Object.entries(LIMITS)) {
    if (k === 'days' && !newborn) continue
    if (typed(k) && p[k] === null || p[k] !== null && k !== 'height' && k !== 'weight' && !Number.isInteger(p[k])) { problems.push(`${k[0].toUpperCase() + k.slice(1)} must be a ${k === 'height' || k === 'weight' ? 'number' : 'whole number'}.`); p[k] = null; continue }
    if (p[k] !== null && (p[k] < low || p[k] > high)) { problems.push(`${k[0].toUpperCase() + k.slice(1)} must be between ${low} and ${high}.`); p[k] = null }
  }
  // An age that is wrong in one part is no age: "0 years, 14 months" must not count as a newborn
  const wrongAge = ['years', 'months', ...(newborn ? ['days'] : [])].some((k) => typed(k) && p[k] === null)
  const known = !wrongAge && (p.years !== null || p.months !== null || p.days !== null)
  p.ageMonths = known ? (p.years || 0) * 12 + (p.months || 0) + (p.days || 0) / DAYS_IN_MONTH : null
  p.bsa = bsaOf(p)
  p.bmi = p.height && p.weight ? Math.round(p.weight / (p.height / 100) ** 2 * 10) / 10 : null
  // 75 kg typed for 7.5 kg: each number is possible, together they are not
  if (p.bmi && (p.bmi < 7 || p.bmi > 70)) problems.push(`Height and weight do not fit each other (BMI ${p.bmi} kg/m²).`)
  const fits = p.ageMonths === null ? true : p.ageMonths < 12 ? !(p.weight > 16 || p.height > 95) : p.ageMonths >= 120 ? !((p.weight && p.weight < 14) || (p.height && p.height < 100)) : p.ageMonths >= 60 ? !((p.weight && p.weight < 9) || (p.height && p.height < 80)) : !((p.weight && p.weight < 4) || (p.height && p.height < 55))
  if (!fits) problems.push('Height and weight do not fit the age.')
  p.wrong = problems.length > 0
  return { patient: p, problems }
}

export function show(value) {
  const digits = value >= 100 ? 0 : value >= 10 ? 1 : 2
  return String(Number(value.toFixed(digits)))
}

const byAge = (table, ageMonths) => table.rows.find((r) => r.below === null || ageMonths < r.below * 12)

export function infantAsparaginaseFactor(rule, ageMonths) {
  const step = rule.rows.find((r) => (r.belowDays ? ageMonths * DAYS_IN_MONTH < r.belowDays : ageMonths < r.belowMonths))
  return step ? step.factor : 1
}

// Guideline page 127: these are given to infants by body surface area, at the full dose
const FULL_FOR_INFANTS = ['blinatumomab', 'imatinib']

/** -> { text, how } or { needs: ['height', 'weight', 'age'] } or { none: reason } */
export function doseFor(row, { infant, patient, disease }) {
  if (row.drug === 'crt') return { none: 'See the Radiotherapy page' }
  if (row.omit) return { none: `Not given: ${row.omit.charAt(0).toLowerCase()}${row.omit.slice(1)}` }
  if (!row.drug) return { none: 'See the dosage' }
  if (patient.wrong) return { none: 'Correct the measurements first' }
  const { ageMonths, bsa, weight } = patient
  if (ageMonths !== null && infant !== ageMonths < 12) {
    // An infant who turns one goes on with doses per kilogram until the next course (page 127)
    if (!infant) return { none: 'This plan is for age 12 months or older' }
    if (ageMonths >= 18) return { none: 'This plan is for age under 12 months' }
  }
  const table = disease.ageDoses?.[row.drug]
  if (table) {
    if (ageMonths === null) return { needs: ['age'] }
    return { text: byAge(table, ageMonths).dose, how: ageMonths < 12 ? 'Age under 1 year' : `Age ${Math.floor(ageMonths / 12)} year${ageMonths < 24 ? '' : 's'}` }
  }
  if (row.dose?.fromIM1) return { none: 'Depends on the dose reached in IM #1' }
  let dose = row.dose
  let factor = 1
  if (infant && row.infantDose) {
    dose = row.infantDose
    if (dose.table === 'asparaginase') {
      // The first week counts here: "0 months" alone does not say whether the child is 3 days or 3 weeks old
      if (ageMonths !== null && ageMonths < 1 && patient.days === null) return { needs: [...(bsa ? [] : ['height', 'weight']), 'days'] }
      if (ageMonths === null) return { needs: [...(bsa ? [] : ['height', 'weight']), 'age'] }
      // The first birthday changes nothing in the middle of a course (page 127)
      factor = infantAsparaginaseFactor(disease.infantAsparaginase, Math.min(ageMonths, 11.99))
      dose = row.dose
    }
  } else if (infant && dose?.per === 'm2' && !FULL_FOR_INFANTS.includes(row.drug)) {
    return { none: 'The guideline prints no dose for age under 12 months here' }
  }
  if (!dose) return { none: 'See the dosage' }
  const base = dose.per === 'kg' ? weight : dose.per === 'm2' ? bsa : 1
  if (!base) return { needs: dose.per === 'kg' ? ['weight'] : ['height', 'weight'] }
  const amounts = [dose.amount].flat().map((a) => a * base * factor)
  const cap = row.max?.amount
  const perDay = row.max?.perDay && row.frequency === 'twice daily' ? 2 : 1
  const capped = cap && amounts.some((a) => a * perDay > cap)
  const values = amounts.map((a) => (cap ? Math.min(a, cap / perDay) : a))
  const unit = dose.unit
  const per = dose.per === 'kg' ? `${weight} kg` : dose.per === 'm2' ? `${bsa} m²` : ''
  const rate = `${unit}${dose.per ? `/${dose.per === 'm2' ? 'm²' : 'kg'}` : ''}`
  // "daily. If dose is above 600 mg, divide dose into twice daily": the amount is that of the whole day
  if (row.divideAbove && values[0] > row.divideAbove) return { text: `${show(values[0] / 2)} ${unit} twice daily`, how: `${dose.amount} ${rate} x ${per}${capped ? `, limited to ${cap} ${row.max.unit} a day` : ''} = ${show(values[0])} ${unit} a day`, capped: Boolean(capped), values: [values[0] / 2], perDay: 2 }
  const each = { 'twice daily': 'twice daily', 'every 12 hours': 'every 12 hours', 'every 6 hours x 2': 'every 6 hours, 2 doses', 'once a week': 'once a week', 'continuous infusion': 'over 24 hours', 'once daily': 'once daily' }[row.frequency]
  // "Start at 25-50 mg/m2 then escalate": the dose above is the goal
  let start = null
  if (row.start) {
    const [amount, by, sign] = infant && row.start.infant ? [row.start.infant, weight, 'kg'] : [row.start.amount, bsa, 'm²']
    if (by) start = { text: `${[amount].flat().map((a) => show(a * by)).join('-')} ${row.start.unit}${each ? ` ${each}` : ''}`, how: `${[amount].flat().join('-')} ${row.start.unit}/${sign} x ${by} ${sign}`, if: row.start.if || '' }
  }
  return {
    start,
    text: `${values.map(show).join('-')} ${unit}${each ? ` ${each}` : ''}`,
    how: `${[dose.amount].flat().join('-')} ${rate} x ${per}${factor < 1 ? ` x ${factor * 100}% for age` : ''}${capped ? `, limited to ${cap} ${row.max.unit}${row.max.perDay ? ' a day' : ''}` : ''}`,
    capped: Boolean(capped), values, perDay: { 'twice daily': 2, 'every 12 hours': 2 }[row.frequency] || 1
  }
}
