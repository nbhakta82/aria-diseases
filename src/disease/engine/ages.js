/* Age limits that a plan states, and whether the child typed in meets them. For every disease: read from the plan's own words
 * (its rows of the tree, its eligibility, its titles, the course that is open) and from `ageLimits` where the documents have them. */
const UNIT = '(years?|yrs?|months?|mos?)\\b'
const size = (unit) => (/^y/i.test(unit) ? 12 : 1)
const OLDER = 'or older|and older|or above|and above|or over|and over|or more'
const YOUNGER = 'or younger|and younger|or under|and under|or less'

const PATTERNS = [
  // "1 to under 10 years", "between 3 and 5 years", "3-5 years"
  [new RegExp(`(?:between\\s+(\\d+)\\s*(?:${UNIT})?\\s*and|(\\d+)\\s*(?:${UNIT})?\\s*(?:to|-|–))\\s*(<(?!=)|under\\s|less than\\s)?(?:≤|<=)?\\s*(\\d+)\\s*${UNIT}`, 'gi'),
    (m) => { const unit = m[7]; const first = m[2] || m[4] || unit; return [{ from: Number(m[1] || m[3]) * size(first) }, m[5] ? { below: Number(m[6]) * size(unit), strict: true } : { below: (Number(m[6]) + 1) * size(unit) }] }],
  [new RegExp(`(<=|>=|<|≤|>|≥|under|below|younger than|less than|up to|over|above|older than|more than|at least|from)\\s*(\\d+(?:\\.\\d+)?)\\s*${UNIT}`, 'gi'),
    (m) => [bound(m[1].toLowerCase(), Math.round(Number(m[2]) * size(m[3])))]],
  [new RegExp(`(\\d+(?:\\.\\d+)?)\\s*${UNIT}(?:\\s+of age|\\s+old)?\\s*(\\+|(?:${OLDER}|${YOUNGER})\\b)`, 'gi'),
    (m) => [bound(new RegExp(YOUNGER, 'i').test(m[3]) ? '≤' : '≥', Math.round(Number(m[1]) * size(m[2])))]],
  // "age >16" without a unit: years
  [new RegExp(`\\bage[ds]?\\s*(<=|>=|<|≤|>|≥)\\s*(\\d+)(?![\\d.]|\\s*${UNIT})`, 'gi'), (m) => [bound(m[1], Number(m[2]) * 12)]]
]

// "≤16 years" still holds at exactly 16; ">16 years" and "<16 years" do not: `strict`
function bound(sign, months) {
  if (['<', 'under', 'below', 'younger than', 'less than'].includes(sign)) return { below: months, strict: true }
  if (['<=', '≤', 'up to'].includes(sign)) return { below: months + 1 }
  if (['>', 'over', 'above', 'older than', 'more than'].includes(sign)) return { from: months + 1, strict: true }
  return { from: months }
}
/** The age in months at which a limit stands: the one that "≤" or "≥" takes in, and ">" or "<" leaves out. */
const edge = (l) => (l.from !== undefined ? l.from - (l.strict ? 1 : 0) : l.below - (l.strict ? 0 : 1))
const excludes = (l, months) => (l.from !== undefined ? months < l.from : months >= l.below)

/** -> { limits: [{ from | below (months), words }], unread: [words about an age that no rule reads] } */
export function readAges(text) {
  let rest = String(text || '')
  const limits = []
  for (const [pattern, read] of PATTERNS) {
    rest = rest.replace(pattern, (...found) => {
      for (const limit of read(found)) limits.push({ ...limit, words: found[0].trim() })
      return ' '.repeat(found[0].length)
    })
  }
  const about = /\bage[ds]?\b|\bold(er)?\b|younger/i.test(String(text || ''))
  return { limits, unread: about ? rest.match(new RegExp(`\\d+\\s*${UNIT}`, 'gi')) || [] : [] }
}

const NOT_WORDS = new Set(['bundle', 'plan', 'regimen', 'stratum', 'stratumCode', 'backbone', 'TCS'])

/** The texts in which a plan says who it is for. rows: one list for each row of the tree (the plan is for any of them). all: for every patient of the plan.
 * With n (the course that is open), also the words of that course and of its regimen. */
export function ageTexts(plan, course = null, n = null) {
  const rows = (plan.branches || []).map((b) => Object.entries(b).filter(([k, v]) => typeof v === 'string' && !NOT_WORDS.has(k)).map(([, v]) => v))
  const all = plan.cards.flatMap((c) => [c.title, ...(c.code === 'E1' || /^Evaluation/.test(c.title) || /Eligibility:/.test(c.cardDescription || '') ? [String(c.cardDescription || '').split('Eligibility:').pop()] : [])])
  if (n !== null) {
    const regimen = plan.regimens?.[n]
    all.push(regimen, plan.courseFacts?.[n]?.label, course?.name, ...plan.cards.filter((c) => regimen && c.regimen === regimen && c.courses.length).map((c) => c.cardDescription))
  }
  return { rows, all: all.filter(Boolean) }
}

/** Every limit the plan states that this age does not meet. A limit of one row of the tree counts only if no row is met. */
function unmet(texts, ageMonths, keep) {
  const outside = (l) => keep(l) && excludes(l, ageMonths)
  const rows = texts.rows.map((words) => words.flatMap((t) => readAges(t).limits).filter(outside))
  const out = [...(rows.length && rows.every((r) => r.length) ? rows.flat() : []), ...texts.all.flatMap((t) => readAges(t).limits).filter(outside)]
  return out.filter((l, i) => out.findIndex((x) => x.from === l.from && x.below === l.below) === i)
}

export const rowLimits = (row) => Object.entries(row).filter(([k, v]) => typeof v === 'string' && !NOT_WORDS.has(k)).flatMap(([, v]) => readAges(v).limits)

/** Do the guideline's own rows overlap at this age? Then neither "in" nor "out" is safe to say, and the page says "Under review".
 * -> '' or the words for it. Two rows are for the same patients if no column of the tree, other than one with an age, tells them apart. */
export function rowsOverlap({ plan, texts, branches = [], disease, months }) {
  const takesAt = (limits, at) => limits.length > 0 && !limits.some((l) => excludes(l, at))
  const takes = (limits) => takesAt(limits, months)
  const here = (limits) => limits.some((l) => edge(l) === months)
  const mine = (plan.branches || []).map((row) => ({ row, limits: rowLimits(row) }))
  const inside = mine.filter((m) => takes(m.limits))
  if (!inside.length) return ''
  const out = [...mine.flatMap((m) => m.limits), ...texts.all.flatMap((t) => readAges(t).limits)].some((l) => l.strict && edge(l) === months)
  if (out && inside.some((m) => here(m.limits))) return 'The guideline’s own words for this plan both take in and leave out this age.'
  const columns = disease.tree?.columns || []
  const open = (v) => !v || v === 'Any'
  const same = (a, b) => columns.every((c) => readAges(a[c.field]).limits.length || readAges(b[c.field]).limits.length || open(a[c.field]) || open(b[c.field]) || a[c.field] === b[c.field])
  // At the limit only: both rows take this month, and neither the month before nor the month after is taken by both
  const meet = (a, b) => [-1, 1].every((d) => !(takesAt(a, months + d) && takesAt(b, months + d)))
  const others = branches.filter((o) => o.plan !== plan.id && !o.pointer && inside.some((m) => { const limits = rowLimits(o); return o.stratumCode === m.row.stratumCode && o.backbone === m.row.backbone && same(m.row, o) && takes(limits) && (here(m.limits) || here(limits)) && meet(m.limits, limits) }))
  return others.length ? `The guideline’s rows overlap at this age: ${[...new Set(others.map((o) => o.plan))].join(', ')} ${others.length > 1 ? 'take' : 'takes'} it too.` : ''
}

const MONTH = 30.4375

/** The youngest a child can be, in days, when course n of a plan starts: the courses that must have come before it, even if the first began
 * at birth. Only what cannot be left out counts: no other regimen, no branch for other patients, no step under a condition, no course that may be skipped. */
export function earliestDays(plan, courses, n) {
  const cards = plan.cards.flatMap((c) => c.courses.map(() => c))
  const facts = plan.courseFacts || []
  const line = (k) => (plan.alternatives.includes(plan.regimens[k]) ? plan.regimens[k] : '')
  const length = (k) => {
    const course = courses.get(plan.courses[k])
    if (!course || facts[k]?.mayBeSkipped) return 0
    return parseInt(course.length, 10) || (!/Part|III|Cycles/.test(course.name) && facts[k]?.phaseDays) || 0
  }
  const sum = (list) => list.reduce((a, k) => a + length(k), 0)
  // "Cycle 8", "Induction 2 of two": the number of the course, and what it counts. The 6 of "6-mercaptopurine" is part of a name
  const numbered = (k) => { const f = /^(.*?)(?<![\d-])\b(\d{1,2})\b(?!-?[a-z])(\D*)$/i.exec(facts[k]?.label || ''); return f ? { of: `${f[1]}#${f[3]}`.toLowerCase(), number: Number(f[2]) } : null }
  const groups = []
  for (let k = 0; k <= n; k++) {
    if (line(k) !== line(n)) continue
    if (groups.at(-1)?.card === cards[k]) groups.at(-1).at.push(k)
    else groups.push({ card: cards[k], at: [k] })
  }
  let before = 0, start = 0
  for (const [g, { card, at }] of groups.entries()) {
    // A card with OR stands for other patients than the one before it: it starts where that one did only if it goes on counting
    start = card?.instead ? (numbered(at[0])?.number > 1 ? start : 0) : before
    if (g === groups.length - 1) break
    const sure = !/\bif\b/i.test(card?.regimen || '') && !/\bonly if\b/i.test(facts[at[0]]?.criteria || '')
    const after = start + (sure ? sum(at) : 0)
    before = card?.instead ? Math.min(before, after) : after
  }
  const inLine = start + sum((groups.at(-1)?.at || []).filter((k) => k < n))
  // The number itself says how many came before, wherever they stand
  const own = numbered(n)
  let counted = 0
  for (let number = 1; own && number < own.number; number++) {
    const found = plan.courses.map((_, k) => k).filter((k) => k !== n && numbered(k)?.of === own.of && numbered(k).number === number).map(length).filter(Boolean)
    if (found.length) counted += Math.min(...found)
  }
  return Math.max(inLine, counted)
}

const MAY_HAVE_BEEN_YOUNGER = 24 // months: a treatment lasts about this long, so a patient just over a lower limit may have been under it then
const limitWords = (months) => (months % 12 || months < 72 ? `${months} months` : `${months / 12} years`)

/** Plans chosen by the age on an earlier day (`ageLimits`). -> { young: words } can never be right, { late: words } only if the patient was younger then, { early: words } only if old enough then. */
export function ageMisfit(limits, ageMonths) {
  if (!limits || ageMonths === null) return {}
  if (limits.from && ageMonths < limits.from) return { young: `This plan is for age ${limits.over ? `over ${limitWords(limits.over)}` : `${limitWords(limits.from)} or older`} at ${limits.at || 'diagnosis'}` }
  if (limits.below && ageMonths >= limits.below) return { late: limitWords(limits.below) }
  if (limits.from && ageMonths < limits.from + MAY_HAVE_BEEN_YOUNGER) return { early: limitWords(limits.from) }
  return {}
}

const ageWords = (months) => (months < 24 ? `${Math.floor(months)} months` : `${Math.floor(months / 12)} years`)

/** What must be known and confirmed before a dose is shown for course n of a plan.
 * -> { needsAge, young: why the plan can never be right, questions: [{ key, title, text, confirm }], review: a point under review at this age } */
/** Does the plan state an age limit (in its eligibility, its courses or the guideline's words)? Then the age is worth asking for, whatever the doses. */
export function statesAge({ plan, course, n }) {
  const texts = ageTexts(plan, course, n)
  return Boolean(plan.ageLimits) || [...texts.rows.flat(), ...texts.all].some((t) => readAges(t).limits.length > 0)
}

export function ageGate({ plan, course, n, ageMonths, disease, courses, branches }) {
  const texts = ageTexts(plan, course, n)
  // Leukemia keeps the behaviour approved for it: doses before an age is typed, and its first birthday left to its infant rule
  // (dose.js). Code and not a setting of disease.json, so that no other disease can switch the question off
  const leukemia = disease.code === 'ALL'
  const keep = (l) => !(leukemia && disease.infantRule && (l.from === 12 || l.below === 12))
  const stated = [...texts.rows.flat(), ...texts.all].flatMap((t) => readAges(t).limits).filter(keep)
  const earliest = !leukemia && courses && n !== null ? earliestDays(plan, courses, n) : 0
  const needsAge = Boolean(plan.ageLimits) || Boolean(disease.ages?.upTo) || earliest > 0 || stated.length > 0 && !leukemia
  if (ageMonths === null) return { needsAge, young: '', questions: [], review: '' }
  const at = plan.ageLimits?.at || 'diagnosis'
  const own = ageMisfit(plan.ageLimits, ageMonths)
  const printed = disease.ages ? plan.branches[0]?.age : '' // the age as the guideline writes it: ">18 months" is not "18 or older"
  const lower = plan.ageLimits?.over ? `over ${limitWords(plan.ageLimits.over)}` : ''
  const questions = []
  const whole = Math.floor(ageMonths)
  const review = leukemia ? '' : rowsOverlap({ plan, texts, branches, disease, months: whole })
  const stop = (young) => ({ needsAge, young, questions: [], review })
  // Completed months or years say the youngest the child can be; the oldest is one day before the next month
  const youngest = ageMonths * MONTH
  const oldest = Number.isInteger(ageMonths) ? (ageMonths + 1) * MONTH - 1 : youngest
  if (earliest && oldest < earliest) return stop(`This course cannot start before ${earliest} days of age: the courses before it take that long, even if the first began at birth. The age typed in is ${ageWords(ageMonths)}`)
  if (earliest && youngest < earliest) questions.push({ key: 'earliest', title: 'Earliest possible age.', text: `The courses before this one take at least ${earliest} days.`, confirm: `The child is at least ${earliest} days old` })
  if (own.late) questions.push({ key: 'late', title: `Age at ${at}.`, text: `This plan is for patients ${printed || `under ${own.late}`} at ${at}.`, confirm: printed ? 'The patient was in this age group then' : `The patient was under ${own.late} then` })
  if (own.early) questions.push({ key: 'early', title: `Age at ${at}.`, text: `This plan is for patients ${printed || lower || `${own.early} or older`} at ${at}.`, confirm: printed ? 'The patient was in this age group then' : `The patient was ${lower || `${own.early} or older`} then` })
  // Doses by weight for young infants: a later cycle can find the child a little older, never much older
  const cap = plan.courseFacts?.[n]?.ageCap
  if (cap && ageMonths >= cap.below) return stop(`This cycle gives doses by weight for ${cap.words}. The age typed in is ${ageWords(ageMonths)}`)
  if (cap) questions.push({ key: 'infant', title: 'Doses by weight for young infants.', text: `This cycle is only for ${cap.words}. The age counts when the treatment began; what the page allows for later cycles is a limit against typing errors, not a rule of the guideline.`, confirm: 'All of this was true for this patient when the treatment began' })
  const notFor = plan.courseFacts?.[n]?.notFor
  if (notFor?.refuse && ageMonths < notFor.below) return stop(`This cycle is not for ${notFor.words}: use the cards for infants of this plan. The age typed in is ${ageWords(ageMonths)}`)
  if (notFor && ageMonths < notFor.below) questions.push({ key: 'notFor', title: 'The guideline has doses by weight.', text: `They are for ${notFor.words}. This cycle goes by body surface area.`, confirm: notFor.confirm || 'The doses by weight are not meant for this patient' })
  const { upTo, boundary } = disease.ages || {}
  if (upTo && ageMonths >= (upTo.years + 1) * 12) questions.push({ key: 'upTo', title: 'Age at diagnosis.', text: `The guideline is for patients of ${upTo.years} years or younger at diagnosis (page ${upTo.page}).`, confirm: `The patient was ${upTo.years} years or younger then` })
  if (boundary && whole === boundary.months && [plan.ageLimits?.from, plan.ageLimits?.below].some((m) => m === boundary.months || m === boundary.months + 1)) questions.push({ key: 'boundary', title: `${boundary.months} months old.`, text: boundary.text, confirm: 'I have checked the other rows, and this plan is right for this patient' })
  const covered = (l) => (l.from !== undefined ? l.from === plan.ageLimits?.from : l.below === plan.ageLimits?.below)
  for (const l of cap ? [] : unmet(texts, ageMonths, (x) => keep(x) && !covered(x))) {
    const onIt = !leukemia && l.strict && whole === edge(l)
    // At exactly a strict limit nothing can be confirmed. Where the guideline's own rows overlap there, `review` says so instead
    if (onIt && review) continue
    if (onIt && l.from !== undefined) return stop(`This plan says “${l.words}”, which leaves out ${ageWords(ageMonths)}`)
    const then = onIt ? { confirm: `The patient was ${l.words.toLowerCase()} at ${at}` } : {}
    questions.push({ key: `${l.from !== undefined ? 'from' : 'below'}-${l.from ?? l.below}`, title: 'Age limit of this plan.', text: `The plan says “${l.words}”; the age typed in is ${ageWords(ageMonths)}. The limit can be about an earlier day, or about one kind of patient only.`, confirm: `This plan is right for this patient, although it says “${l.words}”`, ...then })
  }
  return { needsAge, young: own.young || '', questions, review }
}
