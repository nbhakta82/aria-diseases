/* Checks the documents of every disease in content/: do all parts fit together, and can ARIA 6.3.0 read them? node scripts/check-content.mjs */
import { existsSync, readdirSync, writeFileSync } from 'node:fs'
import { ageTexts, readAges } from '../src/disease/engine/ages.js'
import { pageFaults } from '../src/disease/engine/pagekinds.js'
import { radiotherapyGaps } from '../src/disease/engine/radiotherapy.js'
import { absenceFaults, ageRowFaults, bandFaults, courseFaults, forms, lengthFaults, LEUKEMIA_OWED, roundingFaults, statementsOf, wordFaults } from './guards.mjs'
import { load, read } from './load.mjs'

const faults = []
const fault = (code, text) => faults.push(`${code}: ${text}`)

for (const code of readdirSync('content')) {
  const dir = `content/${code}`
  const data = load(code)
  // 1. ARIA's envelope: _id is the file name, one *_val list named after it
  for (const f of readdirSync(dir).filter((n) => n.startsWith(`${code}_`) && !n.endsWith('_RISK.json'))) {
    const doc = read(`${dir}/${f}`)
    if (doc._id !== f.replace('.json', '')) fault(code, `${f}: _id is ${doc._id}`)
    const keys = Object.keys(doc).filter((k) => Array.isArray(doc[k]))
    if (keys.length !== 1 || !keys[0].startsWith(code.toLowerCase())) fault(code, `${f}: list named ${keys}`)
    if (doc[keys[0]]?.[0]?.diseaseCode !== code) fault(code, `${f}: diseaseCode`)
  }
  // 2. Every branch leads to a plan, every plan to courses that exist, every course is used
  const used = new Set()
  for (const b of data.branches) if (!data.plans.has(b.plan)) fault(code, `branch ${b.sNo} leads to ${b.plan}, which does not exist`)
  for (const p of data.plans.values()) {
    if (!p.branches.length) fault(code, `${p.id} stands in no branch of the tree`)
    // Only where the guideline itself names no regimen, and the card says so with its page
    if (!p.courses.length && !p.cards.some((c) => /page \d+/.test(c.noCourse || ''))) fault(code, `${p.id} has no course`)
    const cards = p.cards.map((c) => c.code)
    if (new Set(cards).size !== cards.length) fault(code, `${p.id}: a card code stands twice, ARIA would mix up their details`)
    p.courses.forEach((id, n) => {
      used.add(id)
      if (!data.courses.has(id)) return fault(code, `${p.id}: course ${id} does not exist`)
      if (n > 0 && !p.courseFacts[n].criteria) fault(code, `${p.id}, course ${n + 1}: no word on when it starts`)
    })
    for (const c of p.cards) {
      if (c.viewDetails === 'Y' && !data.detail(p, c)) fault(code, `${p.id}: no details for card ${c.code}`)
      for (const t of c.transferTo || []) if (!data.plans.has(t)) fault(code, `${p.id} sends the patient to ${t}, which does not exist`)
    }
  }
  for (const c of data.courses.values()) {
    if (!used.has(c.id)) fault(code, `course ${c.id} is used by no plan`)
    // 3. Every row can be read by ARIA and by people
    for (const r of c.rows) {
      const where = `${c.id}, ${r.drugName}`
      for (const k of ['drugCode', 'drugName', 'route', 'days', 'drugdose']) if (!String(r[k] ?? '').trim()) fault(code, `${where}: ${k} is empty`)
      if ((r.when || []).some((w) => !w.trim())) fault(code, `${where}: empty condition`)
      // A day beyond 12 weeks is a fault, unless the course itself is longer (Wilms Africa runs up to 27 weeks): then no day may lie beyond the course's own length
      const longest = Math.max(84, parseInt(c.length, 10) || 0)
      if (r.dayList?.length && (Math.min(...r.dayList) < 0 || Math.max(...r.dayList) > longest)) fault(code, `${where}: days ${r.days}`)
      if (/except|unless/i.test(r.days) && r.dayList?.length) fault(code, `${where}: "${r.days}" has an exception but also fixed days`)
    }
    if ((c.notes || []).some((n) => /only:$|years:$/i.test(n.text))) fault(code, `${c.id}: a condition stands among the comments, so its drugs look unconditional`)
  }
  // 4. What a clinician must not miss: every kind of page is built or has its reason, every age limit can be read,
  // and an alternative regimen with radiotherapy says so on a radiotherapy card
  const why = `sources/${code}/pages.json`
  for (const f of pageFaults(data, existsSync(why) ? read(why).notBuilt : read('scripts/not-built.json')[code] || {})) fault(code, f)
  for (const g of radiotherapyGaps(data)) fault(code, g)
  // Mistakes seen on websites of guidelines (guards.mjs): bands, courses, lengths, the dose in words, strict ages, rounding
  const source = (name) => (existsSync(`sources/${code}/${name}`) ? read(`sources/${code}/${name}`) : undefined)
  for (const f of [...bandFaults(data, source('amg-tables.json')), ...courseFaults(data, source('regimens.json')), ...lengthFaults(data), ...wordFaults(data), ...ageRowFaults(data), ...roundingFaults(data)]) fault(code, f)
  // and no word on what the guideline does not say without a search of the whole of it
  const statements = statementsOf(data, forms(code))
  for (const f of absenceFaults(statements, source('absences.json'), data.disease)) fault(code, f)
  const owed = data.disease.code === 'ALL' ? statements.filter((s) => LEUKEMIA_OWED.includes(s.says)).length : 0
  if (owed) console.log(`${code}: ${owed} statements on what the guideline does not say are still owed a search (guards.mjs, LEUKEMIA_OWED)`)
  for (const p of data.plans.values()) {
    const texts = ageTexts(p)
    for (const [n] of p.courses.entries()) texts.all.push(...ageTexts(p, data.courses.get(p.courses[n]), n).all)
    for (const t of new Set([...texts.rows.flat(), ...texts.all])) {
      const { unread } = readAges(t)
      if (unread.length) fault(code, `${p.id}: an age that the pages cannot ask about (engine/ages.js): "${t.slice(0, 120)}"`)
    }
  }
  // 5. Codes that others rely on never disappear (R6): ids.json is the record of them, and tools/rules.py guards it
  const now = [...data.plans.keys(), ...data.courses.keys()].sort()
  const path = `${dir}/ids.json`
  const kept = existsSync(path) ? read(path).ids.map((x) => x.id) : []
  if (process.argv.includes('--record-ids')) writeFileSync(path, `${JSON.stringify({ comment: 'Plan and course codes that have been given out. Never remove one. New ones: node scripts/check-content.mjs --record-ids', ids: [...new Set([...kept, ...now])].sort().map((id) => ({ id })) }, null, 1)}\n`)
  else {
    for (const id of kept) if (!now.includes(id)) fault(code, `${id} was given out and is gone (R6)`)
    const fresh = now.filter((id) => !kept.includes(id))
    if (fresh.length) fault(code, `${fresh.length} codes are not in ids.json, e.g. ${fresh[0]}: run with --record-ids`)
  }
  console.log(`${code}: ${data.branches.length} branches, ${data.plans.size} plans, ${data.courses.size} courses, ${[...data.courses.values()].reduce((n, c) => n + c.rows.length, 0)} rows`)
}
console.log(faults.length ? `${faults.length} faults\n- ${faults.slice(0, 40).join('\n- ')}` : 'No faults')
process.exitCode = faults.length ? 1 : 0
