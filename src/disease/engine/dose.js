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
  const fits = p.ageMonths === null ? true : p.ageMonths < 12 ? !(p.weight > 16 || p.height > 95) : p.ageMonths < 60 && (p.weight > 40 || p.height > 130) ? false : p.ageMonths >= 120 ? !((p.weight && p.weight < 14) || (p.height && p.height < 100)) : p.ageMonths >= 60 ? !((p.weight && p.weight < 9) || (p.height && p.height < 80)) : !((p.weight && p.weight < 4) || (p.height && p.height < 55))
  if (!fits) problems.push('Height and weight do not fit the age.')
  p.wrong = problems.length > 0
  p.sam = Boolean(input.sam) // severe acute malnutrition, ticked by the reader (a rule of the disease says what follows)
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

/** The factor of a rule of the disease (disease.json, malnutrition) that applies to this drug and this patient; 1 when none does */
export function reductionFor(row, patient, rule) {
  if (!patient.sam || !rule) return 1
  const drugs = rule.drugs === 'all' ? !(rule.except || []).includes(row.drug) : (rule.drugs || []).includes(row.drug)
  return drugs ? rule.factor[0] / rule.factor[1] : 1
}

/** A rule of the disease (disease.json, ageReductions) for a drug given by body surface area to a child below an age: -> { rule, factor } when
    it holds for this child, { rule, unknown: true } when the age is needed to know, null when it does not apply to this drug */
export function ageReductionFor(row, patient, rules) {
  const rule = (rules || []).find((r) => r.drugs.includes(row.drug) && (!r.onlyWith || row[r.onlyWith]))
  if (!rule) return null
  if (patient.ageMonths === null || patient.ageMonths === undefined) return { rule, unknown: true }
  return patient.ageMonths < rule.below ? { rule, factor: rule.factor[0] / rule.factor[1] } : null
}

/** Does a dose of this row depend on the age of the child? The places where doseFor reads the age, and no other: a table of reduced doses by age, the rule of a drug
    for children below an age, a list of doses by age, the table of doses by age of a disease, the asparaginase of an infant. The course page shows the Age box only then. */
export function dependsOnAge(row, { disease, infant }) {
  if (row.small?.by === 'age' && row.dose) return true
  if (ageReductionFor(row, { ageMonths: null }, disease.ageReductions)) return true
  if (row.ages || disease.ageDoses?.[row.drug]) return true
  return Boolean(infant && row.infantDose?.table === 'asparaginase')
}

/** -> { text, how } or { needs: ['height', 'weight', 'age'] } or { none: reason }.
    malnutrition: the rule of the disease for this plan (the plan's stratum and approach), if there is one */
export function doseFor(row, { infant, patient, disease, malnutrition }) {
  const sam = reductionFor(row, patient, malnutrition)
  const young = ageReductionFor(row, patient, disease.ageReductions)
  if (young?.unknown) return { needs: ['age'] } // a dose that depends on the age is never given in full without it
  const out = doseOf(row, { infant, patient, disease, reduced: sam * (young?.factor ?? 1), sam, young: young?.factor ?? 1 })
  // Said with every reduced dose, so that a prescriber sees why it is not the dose of the table
  if (sam < 1 && out.text && out.how) out.how += ` x ${malnutrition.factor[0]}/${malnutrition.factor[1]} (${malnutrition.short || 'severe acute malnutrition'})`
  if (young && out.text && out.how) out.how += ` x ${young.rule.factor[0]}/${young.rule.factor[1]} (${young.rule.short})`
  return out
}

function doseOf(row, { infant, patient, disease, reduced, sam, young }) {
  if (row.drug === 'crt') return { none: 'See the Radiotherapy page' }
  if (row.omit) return { none: `Not given: ${row.omit.charAt(0).toLowerCase()}${row.omit.slice(1)}` }
  if (!row.drug) return { none: 'See the dosage' }
  if (patient.wrong) return { none: 'Correct the measurements first' }
  const { ageMonths, bsa, weight } = patient
  // Children below a weight or an age get the dose from the guideline's own table of reduced doses (a Wilms row names it): never a dose worked out from the dose per m²
  if (row.small && row.dose) {
    const s = row.small
    const measure = s.by === 'weight' ? weight : ageMonths
    if (measure === null || measure === undefined) return { needs: [s.by === 'weight' ? 'weight' : 'age'] }
    if (measure < s.limit) {
      const below = `${s.limit} ${s.by === 'weight' ? 'kg' : 'months'}`
      if (s.gap || !s.steps.length) return { none: `The table of reduced doses (Appendix II) has no dose for this drug below ${below}` }
      const step = s.steps.find((x) => measure < x.below)
      if (!step) return { none: `The table of reduced doses (Appendix II) has no dose for this drug below ${below}` }
      if (!step.dose) return { none: `Not given below ${step.below} ${s.by === 'weight' ? 'kg' : 'months'}: the table of reduced doses says to omit it` }
      const d = step.dose
      const base = d.per === 'kg' ? weight : bsa
      if (!base) return { needs: d.per === 'kg' ? ['weight'] : ['height', 'weight'] }
      const amount = d.amount * base * reduced
      const unit = `${d.per === 'kg' ? 'kg' : 'm²'}`
      return { text: `${show(amount)} ${d.unit}`, how: `${d.amount} ${d.unit}/${unit} x ${base} ${unit} (${s.source || `${s.table} table of reduced doses`}, ${s.by === 'weight' ? `weight under ${step.below} kg` : `age under ${step.below} months`})`, capped: false, values: [amount], perDay: 1 }
    }
  }
  // Only a disease that has doses of its own for infants divides its plans at the first birthday
  if (disease.infantRule && ageMonths !== null && infant !== ageMonths < 12) {
    // An infant who turns one goes on with doses per kilogram until the next course (page 127)
    if (!infant) return { none: 'This plan is for age 12 months or older' }
    if (ageMonths >= 18) return { none: 'This plan is for age under 12 months' }
  }
  const unreduced = { none: 'Severe acute malnutrition: the calculator does not reduce this dose; work it out from the guideline' }
  if (row.ages) {
    if (reduced < 1) return unreduced
    if (ageMonths === null) return { needs: ['age'] }
    const step = row.ages.find((a) => a.below === null || ageMonths < a.below)
    const last = row.ages.at(-1).below
    return step ? { text: step.dose, how: `Age ${ageMonths < 24 ? `${Math.floor(ageMonths)} months` : `${Math.floor(ageMonths / 12)} years`}: ${step.words}` } : { none: `The guideline gives no dose from ${last % 12 ? `${last} months` : `${last / 12} years`} on` }
  }
  const table = disease.ageDoses?.[row.drug]
  if (table) {
    if (reduced < 1) return unreduced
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
  // One drug by weight up to a limit, by body surface area above it
  if (row.byWeight) {
    if (!weight) return { needs: ['height', 'weight'] }
    dose = row.byWeight.find((b) => b.upTo === null || weight <= b.upTo).dose
  }
  if (!dose) return { none: 'See the dosage' }
  const base = dose.per === 'kg' ? weight : dose.per === 'm2' ? bsa : 1
  if (!base) return { needs: dose.per === 'kg' ? ['weight'] : ['height', 'weight'] }
  // Small children: the dose of their band, not a dose per square metre
  if (row.bands && sam < 1) return unreduced
  if (row.bands && bsa < row.bands[0].from) return { none: `The guideline gives no dose below ${row.bands[0].from} m²` }
  const band = row.bands?.find((b) => bsa >= b.from && bsa <= b.to)
  if (band) return { text: `${show(band.dose * young)} ${dose.unit}${{ 'once a week': ' once a week', 'once daily': ' once daily', 'twice daily': ' twice daily' }[row.frequency] || ''}`, how: `Dose band for ${band.from}-${band.to} m²`, capped: false, values: [band.dose * young], perDay: row.frequency === 'twice daily' ? 2 : 1 }
  if (row.start && reduced < 1) return unreduced
  const amounts = [dose.amount].flat().map((a) => a * base * factor * reduced)
  const cap = row.max?.amount
  const perDay = row.max?.perDay && row.frequency === 'twice daily' ? 2 : 1
  const capped = cap && amounts.some((a) => a * perDay > cap)
  const exact = amounts.map((a) => (cap ? Math.min(a, cap / perDay) : a))
  // A rounding rule of the guideline for this drug is applied to what is given at one time
  const rule = row.round?.unit === dose.unit ? row.round : null
  const steps = { up: (x) => Math.ceil(x - 1e-9), down: (x) => Math.floor(x + 1e-9), nearest: (x) => Math.round(x + 1e-9) }
  const round = (v) => (rule ? Math.min(steps[rule.mode](v / rule.to) * rule.to, cap ? cap / perDay : Infinity) : v)
  const rounded = (before) => (rule ? ` = ${show(before)} ${dose.unit}, rounded ${{ up: 'up to a multiple of', down: 'down to a multiple of', nearest: 'to the nearest' }[rule.mode]} ${rule.to} ${rule.unit}` : '')
  const values = exact.map(round)
  if (rule && values.some((v) => !(v > 0))) return { none: `The guideline rounds to steps of ${rule.to} ${rule.unit}, which leaves nothing of ${show(exact[0])} ${dose.unit}: work it out by hand` }
  const unit = dose.unit
  const per = dose.per === 'kg' ? `${weight} kg` : dose.per === 'm2' ? `${bsa} m²` : ''
  const rate = `${unit}${dose.per ? `/${dose.per === 'm2' ? 'm²' : 'kg'}` : ''}`
  // "daily. If dose is above 600 mg, divide dose into twice daily": the amount is that of the whole day
  if (row.divideAbove && exact[0] > row.divideAbove) return { text: `${show(round(exact[0] / 2))} ${unit} twice daily`, how: `${dose.amount} ${rate} x ${per}${capped ? `, limited to ${cap} ${row.max.unit} a day` : ''} = ${show(exact[0])} ${unit} a day${rule ? `, each half rounded to steps of ${rule.to} ${rule.unit}` : ''}`, capped: Boolean(capped), values: [round(exact[0] / 2)], perDay: 2 }
  const each = { 'twice daily': 'twice daily', 'every 12 hours': 'every 12 hours', 'every 6 hours x 2': 'every 6 hours, 2 doses', 'every 6 hours': 'every 6 hours', 'once a week': 'once a week', 'continuous infusion': 'over 24 hours', 'once daily': 'once daily' }[row.frequency]
  // Mesna: the dose of a day, given in parts
  if (row.divide) {
    const part = round(exact[0] / row.divide)
    const day = rule ? part * row.divide : values[0]
    return { text: `${show(day)} ${unit} a day, in ${row.divide} doses of ${Math.abs(Number(show(part)) * row.divide - Number(show(day))) > 0.001 ? 'about ' : ''}${show(part)} ${unit}`, how: `${dose.amount} ${rate} a day x ${per}${rule ? `, each dose rounded to steps of ${rule.to} ${rule.unit}` : ''}`, capped: false, values: [day], perDay: 1 }
  }
  // Two doses, the second only later and under a condition: never a range to choose from
  if (row.later) return { text: `${show(values[0])} ${unit}`, how: `${dose.amount[0]} ${rate} x ${per}${rounded(exact[0])}. Later ${show(values[1])} ${unit} (${dose.amount[1]} ${rate}), ${row.later}`, capped: Boolean(capped), values, perDay: 1 }
  // "Start at 25-50 mg/m2 then escalate": the dose above is the goal
  let start = null
  if (row.start) {
    const [amount, by, sign] = infant && row.start.infant ? [row.start.infant, weight, 'kg'] : [row.start.amount, bsa, 'm²']
    if (by) start = { text: `${[amount].flat().map((a) => show(round(a * by))).join('-')} ${row.start.unit}${each ? ` ${each}` : ''}`, how: `${[amount].flat().join('-')} ${row.start.unit}/${sign} x ${by} ${sign}`, if: row.start.if || '' }
  }
  return {
    start,
    text: `${values.map(show).join('-')} ${unit}${each ? ` ${each}` : ''}`,
    how: `${[dose.amount].flat().join('-')} ${rate} x ${per}${factor < 1 ? ` x ${factor * 100}% for age` : ''}${capped ? `, limited to ${cap} ${row.max.unit}${row.max.perDay ? ' a day' : ''}` : ''}${rounded(exact[0])}`,
    capped: Boolean(capped), values, perDay: { 'twice daily': 2, 'every 12 hours': 2, 'every 6 hours': 4 }[row.frequency] || 1
  }
}
