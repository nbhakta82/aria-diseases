/* Checks on the documents that hold for any disease, against mistakes seen on websites of guidelines (docs/LESSONS.md).
 * Each returns a list of faults. Run by check-content.mjs on every folder of content/; general.test.js plants faults. */
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { rowLimits } from '../src/disease/engine/ages.js'
import { calendarOf, statedDoses } from '../src/disease/engine/days.js'
import { bsaOf, doseFor } from '../src/disease/engine/dose.js'

const HERE = dirname(fileURLToPath(import.meta.url))

const flat = (text) => String(text || '').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim()
const coursesOf = (data) => [...data.courses.values()]
const num = (text) => Number(String(text).replace(/,(?=\d{3}\b)/g, ''))
/** Every [course id, row] that a plan shows, with where it shows it. */
const uses = (data, id) => [...data.plans.values()].flatMap((p) => p.courses.map((c, n) => ({ plan: p, n, id: c }))).filter((u) => u.id === id)

/* ---------------------------------------------------------------- dose bands */

const patient = (bsa, weight) => ({ bsa, weight, ageMonths: 60, days: null, wrong: false })
const given = (row, course, disease, p) => doseFor(row, { infant: Boolean(course.infant), patient: p, disease }).values?.[0]

/** The amounts of a band table of the guideline, in its order: "a-b m²" rows, and a flat amount "from x up". */
const amountsOf = (rows) => rows.map((r) => /^(\d|≥)/.test(r[0]) && /^\s*([\d.]+)\s*mg(?!\s*\/)/.exec(r[1])).filter(Boolean).map((m) => Number(m[1]))
const falls = (list) => list.some((x, i) => i && x < list[i - 1] - 1e-9)

/** Dose-band amounts never fall as body size rises. Where the guideline's own table does, a person must have been told: a note
 * "Under review" on the orders that names the drug and its bands. */
export function bandFaults(data, tables = {}) {
  const faults = []
  for (const course of coursesOf(data)) {
    for (const row of course.rows.filter((r) => (r.bands || r.byWeight) && !r.omit)) {
      let amounts, theirs = null
      if (row.bands) {
        const bands = [...row.bands].sort((a, b) => a.from - b.from)
        const last = bands.at(-1)
        const above = given(row, course, data.disease, patient(Math.round((last.to + 0.01) * 100) / 100, 20))
        amounts = [...bands.map((b) => b.dose), ...(above === undefined ? [] : [above])]
        const source = tables.bands?.find((t) => flat(t.drug) === flat(row.drugName) && t.amount === row.dose?.amount)
        theirs = source ? amountsOf(source.rows) : null
        if (theirs && !falls(theirs) && falls(bands.map((b) => b.dose))) { faults.push(`${course.id}, ${row.drugName}: the dose bands fall as the body gets bigger, and the table of the guideline does not`); continue }
      } else {
        amounts = row.byWeight.filter((b) => b.upTo !== null).flatMap((b) => [b.upTo, b.upTo + 0.1].map((w) => given(row, course, data.disease, patient(bsaOf({ height: 7.5 * b.upTo, weight: w }), w))))
      }
      if (!falls(amounts.filter((a) => a !== undefined))) continue
      const told = (note) => flat(note).includes(flat(row.drugName)) && /band|by weight|weight/i.test(note)
      const unflagged = uses(data, course.id).filter((u) => ![...u.plan.courseFacts[u.n].reviewNotes, ...u.plan.reviewNotes.filter((r) => r.onOrders)].some((r) => !r.heading && told(r.note)))
      if (unflagged.length) faults.push(`${course.id}, ${row.drugName}: the dose falls as the body gets bigger (${amounts.join(', ')}). If the guideline's own table does this, a person must decide: write a point under review on the orders that names the drug and its dose bands (${unflagged[0].plan.id})`)
    }
  }
  return faults
}

/* ---------------------------------------------------------------- courses and regimens */

/** Every course that a plan links to belongs to a regimen that the plan names (and to its backbone). `regimens`: sources/<CODE>/regimens.json,
 * for the layouts that have one. */
export function courseFaults(data, regimens) {
  const faults = []
  const families = (regimens?.regimens || []).map((r) => ({ ids: new Set(r.courses.map((c) => c.id)), names: [r.name, ...(r.as || [])], courses: r.courses }))
  for (const plan of data.plans.values()) {
    const named = flat(plan.branches.map((b) => b.regimen || '').join(' , '))
    for (const card of plan.cards.filter((c) => c.courses.length)) {
      if (card.regimen && named && !named.includes(flat(card.regimen))) faults.push(`${plan.id}: card ${card.code} shows ${card.regimen}, which the plan's row of the tree does not name`)
      for (const id of new Set(card.courses)) {
        const course = data.courses.get(id)
        if (!course) continue
        if (course.backbones.length && !plan.backbones.some((b) => course.backbones.includes(b))) faults.push(`${plan.id}: course ${id} is of the backbone ${course.backbones}, not ${plan.backbones}`)
        if (!families.length) continue
        const own = families.filter((f) => f.ids.has(id))
        // The regimen's name, another name the guideline has for it, or the course's own name where the regimen's name is made of those
        const names = own.flatMap((f) => [...f.names, ...f.courses.filter((c) => c.id === id).map((c) => c.name.replace(/[:\d].*$/, '')).filter((n) => flat(n).length > 3 && f.names.some((x) => flat(x).includes(flat(n))))])
        const says = flat(card.regimen ? `${card.regimen} ${card.cardDescription}` : `${named} ${card.cardDescription}`)
        if (!names.some((n) => flat(n) && says.includes(flat(n)))) faults.push(`${plan.id}: card ${card.code} links to course ${id}, which belongs to ${own.map((f) => f.names[0]).join(', ') || 'no regimen'}, not to ${card.regimen || 'a regimen that the card names'}`)
      }
    }
  }
  return faults
}

/* ---------------------------------------------------------------- the length of a course */

const WHOLE = (course) => !/Part|III|Cycles/.test(course.name)
// "Cycles are 21 days", "a 28-day cycle", "repeated every 3 weeks"
const LENGTH = [/\b(\d+)[- ](day|week) (?:cycle|course|block)s?\b/gi, /\b(?:each )?cycles? (?:is|are|lasts?|of) (\d+) (day|week)s?\b/gi, /\bcycles? (?:is |are )?(?:repeated|given|repeats?) every (\d+) (day|week)s?\b/gi]
const lengthsIn = (text) => LENGTH.flatMap((p) => [...String(text || '').matchAll(p)].map((m) => Number(m[1]) * (m[2].toLowerCase() === 'week' ? 7 : 1)))
/** The lengths that a comment states for course number `number`. A sentence about other cycles ("for cycles 2-6 ...") or with two
 * different lengths is about more than this course, and is left to the readers. */
function lengthsFor(text, number) {
  return String(text || '').split(/(?<=[.!?])\s+/).flatMap((sentence) => {
    const spans = new Set([...sentence.matchAll(/(\d+)[- ](day|week)s?\b/gi)].map((m) => `${m[1]} ${m[2].toLowerCase()}`))
    const named = [...sentence.matchAll(/\bcycles?\s+(\d+[a-z]?(?:\s*(?:,|and|&|-|–|to)\s*\d+[a-z]?)*)/gi)].flatMap((m) => {
      const range = /^(\d+)\s*(?:-|–|to)\s*(\d+)$/.exec(m[1])
      return range ? Array.from({ length: range[2] - range[1] + 1 }, (_, i) => Number(range[1]) + i) : m[1].match(/\d+/g).map(Number)
    })
    return spans.size > 1 || (named.length && number && !named.includes(number)) ? [] : lengthsIn(sentence)
  })
}

/** A course's cycle length agrees everywhere it is shown: plan, order and calendar. */
export function lengthFaults(data) {
  const faults = new Set()
  for (const plan of data.plans.values()) {
    plan.courses.forEach((id, n) => {
      const course = data.courses.get(id)
      if (!course) return
      const facts = plan.courseFacts[n]
      const shown = []
      const own = parseInt(course.length, 10)
      if (own) shown.push([own, 'the order'])
      if (facts.phaseDays && WHOLE(course)) shown.push([facts.phaseDays, 'the plan'])
      const numberIn = (text) => Number(/(?<![\d-])\b(\d{1,2})\b(?!-?[a-z])(?!.*\b\d)/i.exec(text || '')?.[1] || 0)
      const number = numberIn(facts.label) || numberIn(course.name)
      for (const note of course.notes || []) for (const d of lengthsFor(note.text, number)) shown.push([d, 'a comment of the order'])
      for (const card of plan.cards) if (card.courses.length && card.courses.every((c) => c === id)) for (const d of lengthsFor(card.cardDescription, number)) shown.push([d, `card ${card.code} of the plan`])
      const label = flat(facts.label)
      const next = plan.courses.findIndex((_, m) => m > n && plan.regimens[m] === plan.regimens[n])
      if (next > 0 && label) {
        const words = flat(plan.courseFacts[next].criteria)
        for (const m of words.matchAll(new RegExp(`(?<!least )\\b(\\d+) days after the start of (?:the previous cycle|${label})(?![\\p{L}\\p{N}])`, 'gu'))) shown.push([Number(m[1]), 'the start of the next course'])
        for (const m of words.matchAll(new RegExp(`after ${label} which lasts (\\d+) days`, 'gu'))) shown.push([Number(m[1]), 'the start of the next course'])
      }
      const length = own || (WHOLE(course) && facts.phaseDays) || 0
      const last = calendarOf(course, length).days.at(-1)
      if (length && last > length) shown.push([last, 'the last day of the calendar'])
      const days = new Set(shown.map((s) => s[0]))
      if (days.size > 1) faults.add(`${id}: its length is not the same everywhere (${[...new Set(shown.map(([d, where]) => `${d} days on ${where}`))].join(', ')}), in ${plan.id}`)
    })
  }
  return [...faults]
}

/* ---------------------------------------------------------------- the dose in words */

const UNITS = { mg: 'mg', mcg: 'mcg', microgram: 'mcg', micrograms: 'mcg', g: 'mg', gram: 'mg', grams: 'mg', iu: 'IU', units: 'units', unit: 'units', cgy: 'cGy', gy: 'Gy' }
const AMOUNT = /(\d[\d,]*(?:\.\d+)?)(?:\s*(?:-|–|to)\s*(\d[\d,]*(?:\.\d+)?))?\s*(× 10⁶(?: cells)?|mg|mcg|micrograms?|grams?|g|IU|units?|cGy|Gy)(?![\p{L}])(?:\s*\/\s*(m²|kg))?/giu
const amountsIn = (text) => [...text.matchAll(AMOUNT)].map((m) => ({ values: [m[1], m[2]].filter(Boolean).map((v) => num(v) * (/^g(ram)?s?$/i.test(m[3]) ? 1000 : 1)), unit: m[3].startsWith('×') ? '× 10⁶ cells' : UNITS[m[3].toLowerCase()] || m[3], per: m[4] === 'm²' ? 'm2' : m[4] || null }))
const squared = (text) => String(text || '').replace(/\^2\^|(?<=m)2\b/g, '²')
const same = (a, b) => a.length === b.length && a.every((x, i) => Math.abs(x - b[i]) < 1e-9)
const says = (x) => `${x.values.join('-')} ${x.unit}${x.per ? `/${x.per === 'm2' ? 'm²' : x.per}` : ''}`

function rowFaults(row, course, disease) {
  let words = squared(row.drugdose)
  const out = []
  words = words.replace(/,?\s*(then )?escalate by [\d.,]+\s*(mcg|mg)\s*\/\s*(m²|kg)( per dose)?/gi, '')
  words = words.replace(/\bBSA\s*([<≥])\s*([\d.]+)\s*m²/gi, (all, sign, limit) => {
    const end = row.bands && Math.round((Math.max(...row.bands.map((b) => b.to)) + 0.01) * 100) / 100
    if (row.bands && Math.abs(end - Number(limit)) > 1e-9) out.push(`the words say "${all}", the dose bands end below ${end} m²`)
    return ''
  })
  words = words.replace(/\bmax(?:imum|\.)?(?: dose)?:?\s*([\d.,]+)\s*(mcg|mg|g)\b/gi, (all, value, unit) => {
    if (!row.max || num(value) * (unit.toLowerCase() === 'g' ? 1000 : 1) !== row.max.amount) out.push(`the words say "${all}", the calculator's maximum is ${row.max?.amount ?? 'none'}`)
    return ''
  })
  if (row.ages) {
    for (const a of row.ages) if (!words.includes(`${a.words}: ${a.dose}`)) out.push(`the calculator gives ${a.dose} for ${a.words}, the words do not`)
    return out
  }
  if (row.byWeight) {
    for (const b of row.byWeight) if (!amountsIn(words).some((x) => same(x.values, [b.dose.amount].flat()) && x.per === b.dose.per && x.unit === b.dose.unit)) out.push(`the calculator uses ${b.dose.amount} ${b.dose.unit}/${b.dose.per}, the words do not say it`)
    return out
  }
  const dose = course.infant && row.infantDose && !row.infantDose.table ? row.infantDose : row.dose
  if (!dose || dose.fromIM1 || disease.ageDoses?.[row.drug]) return out
  const found = amountsIn(words.replace(/weight\s*[<>≤≥]\s*[\d.]+\s*kg/gi, ''))
  const used = { values: [dose.amount].flat(), unit: dose.unit, per: dose.per }
  if (!found.length) out.push(`the calculator uses ${says(used)}, the words give no number`)
  else if (!same(found[0].values, used.values) || found[0].unit !== used.unit || found[0].per !== used.per) out.push(`the words say ${says(found[0])}, the calculator uses ${says(used)}`)
  for (const more of found.slice(1)) if (!(same(more.values, used.values) && more.unit === used.unit && more.per === used.per)) out.push(`the words also say ${says(more)}, which the calculator does not use`)
  return out
}

/** The dose written in words and the number the calculator uses are the same: in the order, and in the tables of dose bands on the cards. */
export function wordFaults(data) {
  const faults = new Set()
  for (const course of coursesOf(data)) for (const row of course.rows.filter((r) => r.drug !== 'crt')) for (const f of rowFaults(row, course, data.disease)) faults.add(`${course.id}, ${row.drugName}: ${f}`)
  for (const plan of data.plans.values()) {
    const rows = plan.courses.flatMap((id) => data.courses.get(id)?.rows || []).filter((r) => r.bands)
    for (const card of plan.cards) {
      for (const line of linesOf(data.detail(plan, card)).filter((l) => l.table)) {
        const title = /^(.*?),\s*([\d.]+)\s*mg\/m²/.exec(squared(line.title))
        const mine = title && rows.filter((r) => flat(r.drugName) === flat(title[1]) && r.dose?.amount === Number(title[2]))
        if (!mine?.length) continue
        for (const cells of line.table) {
          const size = /^([\d.]+)\s*-\s*([\d.]+)/.exec(cells[0] || ''), dose = /^\s*([\d.]+)\s*mg/.exec(cells[1] || '')
          if (size && dose && !mine.every((r) => r.bands.some((b) => b.from === Number(size[1]) && b.to === Number(size[2]) && b.dose === Number(dose[1])))) faults.add(`${plan.id}, card ${card.code}: the table of dose bands of ${title[1]} says ${cells[1]} for ${cells[0]}, the calculator does not`)
        }
      }
    }
  }
  return [...faults]
}

/** The lines of the details of a card: { text } or { title, table: rows of cells }. */
function linesOf(detail) {
  return (detail?.cardViewSection || []).flatMap((s) => (s.cardViewSubSection || []).flatMap((u) => (u.cardViewSubSectionDtl || []).map((d) => {
    if (!d.CardViewExtension) return { text: d.description || '' }
    const cells = (r) => Object.keys(r).filter((k) => /^col\d+$/.test(k)).sort((a, b) => num(a.slice(3)) - num(b.slice(3))).map((k) => r[k])
    return { title: d.CardViewExtension[0]?.tableTitle || '', table: d.CardViewExtension.map(cells) }
  })))
}

/* ---------------------------------------------------------------- ages in the rows of the tree */

/** A strict age in the words of a row is strict in the plan's limits too: ">18 months" does not take 18 months. */
export function ageRowFaults(data) {
  const faults = []
  for (const row of data.branches) {
    const limits = row.ageLimits
    if (!limits) continue
    for (const l of rowLimits(row).filter((x) => x.strict)) {
      if (l.from !== undefined && limits.from !== undefined && limits.from === l.from - 1) faults.push(`${row.plan}: the guideline writes "${l.words}", but the plan takes a patient of exactly ${l.from - 1} months (ageLimits.from)`)
      if (l.below !== undefined && limits.below === l.below + 1) faults.push(`${row.plan}: the guideline writes "${l.words}", but the plan takes a patient of exactly ${l.below} months (ageLimits.below)`)
    }
  }
  return faults
}

/* ---------------------------------------------------------------- rounding */

// pipeline/cycle_build.py reads the same words. "May be rounded ... per institutional policy" is no rule
const ROUNDING = /\bround(?:ed)?\b(?:\s+(?:the|each)\s+(?:calculated\s+)?doses?)?(?:\s+(?:of\s+)?[\w-]+){0,3}?(?:\s+(up|down))?\s+to\s+(?:the\s+)?nearest\s+(\d+(?:\.\d+)?)\s*(mg|mcg|g|units?|IU)\b/gi
function rulesIn(text) {
  return [...String(text || '').matchAll(ROUNDING)].filter((m) => !/\bmay\b[^.;]*$/i.test(text.slice(0, m.index))).map((m) => ({ to: Number(m[2]) * (m[3].toLowerCase() === 'g' ? 1000 : 1), unit: UNITS[m[3].toLowerCase()] }))
}
const strings = (x, out = []) => {
  if (typeof x === 'string') out.push(x)
  else if (x && typeof x === 'object') for (const v of Object.values(x)) strings(v, out)
  return out
}

/** A rounding rule that the guideline states for a drug goes with its dose, wherever on the pages the rule stands. */
export function roundingFaults(data) {
  const names = new Map(coursesOf(data).flatMap((c) => c.rows).filter((r) => r.drugName && r.dose).map((r) => [flat(r.drugName), r.drugName]))
  const stated = new Map()
  const add = (drug, text) => { for (const rule of rulesIn(text)) stated.set(drug, [...(stated.get(drug) || []), rule]) }
  const seen = new Set()
  const look = (text) => {
    if (seen.has(text)) return
    seen.add(text)
    for (const line of String(text).split('\n')) if (rulesIn(line).length) for (const [key] of names) if (` ${flat(line)} `.includes(` ${key} `)) add(key, line)
  }
  for (const course of coursesOf(data)) {
    for (const r of course.rows) for (const t of [r.drugdose, r.guidelineText, ...(r.instructions || [])]) add(flat(r.drugName), t)
    for (const n of course.notes || []) look(n.text)
  }
  for (const plan of data.plans.values()) {
    strings([plan.cards.map((c) => c.cardDescription), plan.courseFacts.map((f) => [f.footnoteTexts, f.reviewNotes.map((r) => r.note)]), plan.reviewNotes.map((r) => r.note)]).forEach(look)
    for (const card of plan.cards) {
      for (const line of linesOf(data.detail(plan, card))) {
        if (!line.table) look(line.text)
        else for (const [key] of names) if (flat(line.title).startsWith(key)) for (const cells of line.table) add(key, cells.join(' '))
      }
    }
  }
  const faults = new Set()
  for (const course of coursesOf(data)) {
    for (const row of course.rows.filter((r) => r.dose && !r.omit)) {
      for (const rule of stated.get(flat(row.drugName)) || []) {
        if (rule.unit !== row.dose.unit) continue
        if (row.round?.to !== rule.to) { faults.add(`${course.id}, ${row.drugName}: the guideline says to round to the nearest ${rule.to} ${rule.unit}, the calculator does not`); continue }
        for (const [height, weight] of [[65, 7], [100, 15], [125, 25], [165, 55]]) {
          const got = doseFor(row, { infant: Boolean(course.infant), patient: patient(bsaOf({ height, weight }), weight), disease: data.disease })
          const banded = row.bands && bsaOf({ height, weight }) <= Math.max(...row.bands.map((b) => b.to))
          if (!banded && got.values?.some((v) => Math.abs(v / rule.to - Math.round(v / rule.to)) > 1e-6 && v !== row.max?.amount)) faults.add(`${course.id}, ${row.drugName}: ${got.text} is shown beside "round to the nearest ${rule.to} ${rule.unit}"`)
        }
      }
    }
  }
  return [...faults]
}

/* ---------------------------------------------------------------- "the guideline gives no ..." */

// Every sentence in which the pages say what the guideline does not say. A version number ("guideline 1.4") does not end the sentence
export const ABSENCE = /\b(?:guideline|AMG)\b(?:[^.;:]|\.(?=\d)){0,90}?\b(?:gives?\s+(?:no|none|neither)\b|gives?\b[^.;]{0,60}?\bbut no\b|(?:does|do)\s+not\s+(?:say|state|give|name|specify|define|mention|describe|tell|list|include|address|provide|print)\b|says?\s+(?:nothing|neither|no)\b|states?\s+no\b|names?\s+(?:no|neither)\b|ha(?:s|ve)\s+no\b|prints?\s+(?:no|none)\b|sets?\s+no\b|offers?\s+no\b|contains?\s+no\b|is\s+silent\b)|\b(?:no|not)\s+[\p{L} ]{0,40}?\b(?:given|stated|named|specified|defined|mentioned)\s+(?:in|by)\s+(?:the\s+)?(?:[\p{L}-]+\s+)?guideline\b|\bno [\p{L} ]{0,40}?\bis (?:given|stated|named)\b[^.]*\bguideline\b/iu
const sentences = (text) => String(text || '').replace(/\*\*/g, '').split(/(?<=[.!?”])\s+|\n+/).map((s) => s.trim()).filter(Boolean)
// What a statement is about, in the words a guideline uses: "Cycle 3" and "Induction" say nothing; a regimen's name does, without its number
const short = (name) => String(name || '').split(/[,:(]/)[0].replace(/\s+\d+\b.*$/, '').trim()
const generic = /^(cycle|course|block|induction|consolidation|maintenance|principal|alternative|part)\b/i

/** Every "the guideline gives no ..." that the pages show or make up, with what each is about. -> [{ says, about }] */
export function statementsOf(data, extra = []) {
  const found = new Map()
  const add = (text, about = []) => {
    for (const says of sentences(text).filter((s) => ABSENCE.test(s))) {
      const entry = found.get(says) || found.set(says, new Set()).get(says)
      for (const name of about.map(short)) if (name.length > 2 && !generic.test(name)) entry.add(name)
    }
  }
  const all = (x, about, skip = []) => { if (typeof x === 'string') add(x, about); else if (x && typeof x === 'object') for (const [k, v] of Object.entries(x)) if (!skip.includes(k)) all(v, about, skip) }
  const names = (id, regimen) => { const c = data.courses.get(id); return c ? [regimen || '', c.cycleName || c.name] : [] }
  for (const course of coursesOf(data)) {
    for (const r of course.rows) all(r, [r.drugName, course.cycleName || course.name], ['guidelineText', 'drugName', 'drugCode'])
    all(course.notes, [course.cycleName || course.name])
    for (const row of course.rows) {
      const about = [row.drugName]
      // What the calculator itself says where it has no number
      for (const p of [row.bands && patient(row.bands[0].from - 0.01, 3), row.ages && { ...patient(0.8, 20), ageMonths: 12 * 30 }, { ...patient(0.35, 6), ageMonths: 6 }]) if (p) add(doseFor(row, { infant: Boolean(course.infant) || p.ageMonths < 12 && Boolean(data.disease.infantRule), patient: p, disease: data.disease }).none, about)
      // and the calendar, under a drug that goes on
      if (row.goesOn && !statedDoses(row)) add('The guideline gives no last day: see the dosage in the table above.', about)
    }
  }
  for (const plan of data.plans.values()) {
    plan.courses.forEach((id, n) => {
      const about = [...names(id, plan.regimens[n]), ...(n ? names(plan.courses[n - 1], plan.regimens[n - 1]) : [])]
      const f = plan.courseFacts[n]
      all([f.criteria, f.footnoteTexts, f.reviewNotes.map((r) => r.note)], about)
    })
    for (const card of plan.cards) {
      const about = [card.regimen || '', ...card.courses.map((id) => data.courses.get(id)?.cycleName || '')]
      all([card.cardDescription, linesOf(data.detail(plan, card))], about)
    }
    all(plan.reviewNotes.map((r) => r.note), plan.regimens)
  }
  all([data.disease, data.preEvaluations, data.radiotherapy, data.surgery, data.popups, data.risk, ...extra], [], ['guidelineText'])
  return [...found].map(([says, about]) => ({ says, about: [...about].sort() })).sort((a, b) => a.says.localeCompare(b.says))
}

/** The question form of a disease: it is shown on the site too. */
export function forms(code) {
  const path = join(HERE, `../src/host/review-form${code === 'ALL' ? '' : `-${code}`}.json`)
  try { return [JSON.parse(readFileSync(path, 'utf8'))] } catch (e) { if (e.code === 'ENOENT') return []; throw e }
}

const TOPICS = JSON.parse(readFileSync(join(HERE, 'absence-topics.json'), 'utf8'))
export const topicsOf = (says) => TOPICS.filter((t) => new RegExp(t.when, 'i').test(says)).map((t) => t.name)

// Statements of the leukemia pages that stood before this check; its guideline files were not at hand to search them.
// Only these, only for leukemia. Remove each once `python3 pipeline/absences.py ALL ...` has searched it.
export const LEUKEMIA_OWED = [
  'A 4-year-old with standard risk and CNS 1 in stratum D, plan ALL-D-COG-B1: the card gives radiotherapy in weeks 3 and 4 of consolidation, the guideline gives none.',
  'After induction the guideline gives no fixed rule for malnutrition: decide by tolerance, nutritional and clinical status.',
  'Guideline 1.4 gives no start day for favorable high risk, which has no second interim maintenance.',
  'Guideline 1.4 prints no infant dose in this table.',
  'Guideline 1.4 prints no infant dose.',
  'No survival group is given for infants: the guideline says its groups do not reflect them.',
  'Table 40 of guideline 1.4 (page 274) gives none to children with CNS 3 who had cranial radiotherapy.',
  'The guideline is silent for infants, so we suggest nothing.',
  'The guideline prints no dose for age under 12 months here',
  "The guideline's section on infants does not say what happens when an infant reaches the age of 2.",
  'The treatment table of guideline 1.4 prints no limit.'
]

/** A statement of absence must be backed by a search of the whole guideline, appendices included (pipeline/absences.py), and every line
 * it found must be answered. record: sources/<CODE>/absences.json. */
export function absenceFaults(statements, record, disease) {
  const faults = []
  const owed = disease.code === 'ALL' ? new Set(LEUKEMIA_OWED) : new Set()
  const open = statements.filter((s) => !owed.has(s.says))
  const read = record?.guideline
  if (open.length && !(read?.pdfPages > 0 && read?.wordBlocks > 0)) faults.push(`${open.length} statements say what the guideline does not say, and no search of the whole guideline is recorded (python3 pipeline/absences.py ${disease.code} --pdf ... --word ...)`)
  for (const s of open) {
    const entry = record?.statements?.find((e) => e.says === s.says)
    if (!entry) { faults.push(`not backed by a search of the guideline: "${s.says}"`); continue }
    const searched = { about: entry.about, terms: entry.terms, topics: topicsOf(s.says), version: disease.guideline.version }
    if (!entry.terms?.length && !(searched.topics.length && entry.about?.length)) faults.push(`no words to search for: "${s.says}" (write "terms" for it in absences.json)`)
    else if (s.about.some((a) => !entry.about.includes(a)) || JSON.stringify(entry.searched) !== JSON.stringify(searched)) faults.push(`search again (the statement, its words or the guideline's version changed): "${s.says}"`)
    else for (const hit of entry.hits.filter((h) => !String(h.why || '').trim())) faults.push(`"${s.says}" may be wrong. The guideline says on ${hit.where}: "${hit.text.slice(0, 200)}". Correct the statement, or write in absences.json why this line does not answer it`)
  }
  return faults
}
