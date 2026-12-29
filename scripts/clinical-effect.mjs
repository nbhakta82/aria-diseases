// What would change for patients? Compares every plan of every disease in the approved version with this version, and says each difference in words.
//   npm run clinical:effect                      compare with origin/main
//   npm run clinical:effect -- --base v0.1.0     compare with another version
//   ... --require-words                          fail if there is a difference and no save explains it (used on GitHub, RULES.md R10),
//                                                or if the comparison could not be made, whatever was said
// Each version is worked out with its own calculator (src/disease/engine/), so that a change of the calculator alone shows too.
// Doses: two children (8 years, 26 kg; 16 years, 78 kg) and, in courses for infants, two infants (7 months, 7.5 kg; 2 months, 5 kg).
// NOT covered: ages and sizes between and beyond these (a maximum, rounding or age step that none of them reaches does not show),
// the calculation written under a dose, and the age questions of the page (a dose is listed also where the page would ask or refuse first).
import { execFileSync } from 'node:child_process'
import { appendFileSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { doseFor, readPatient } from '../src/disease/engine/dose.js'
import { readDisease } from '../src/disease/engine/documents.js'

const ENGINE = 'src/disease/engine'
const git = (...a) => execFileSync('git', a, { encoding: 'utf8', maxBuffer: 1e9, stdio: ['ignore', 'pipe', 'pipe'] })
const why = (e) => String(e?.stderr || e?.message || e).trim().split('\n')[0]

export const today = { doseFor, readPatient, readDisease }
export const now = { list: (dir) => readdirSync(dir), read: (f) => JSON.parse(readFileSync(f, 'utf8')) }
export const at = (ref) => ({ list: (dir) => git('ls-tree', '--name-only', ref, `${dir}/`).split('\n').filter(Boolean).map((f) => f.split('/').pop()), read: (f) => JSON.parse(git('show', `${ref}:${f}`)) })

/** The calculator of another version -> { doseFor, readPatient, readDisease }, or { failed: reason }. Never throws. */
export async function loadEngine(ref) {
  let temp
  try {
    const files = git('ls-tree', '-r', '--name-only', '-z', ref, '--', `${ENGINE}/`).split('\0').filter(Boolean)
    if (!files.length) throw new Error(`no files in ${ENGINE}/`)
    temp = mkdtempSync(join(tmpdir(), 'aria-effect-'))
    writeFileSync(join(temp, 'package.json'), '{ "type": "module" }')
    // The same folders as in the project: an import from outside the engine then finds nothing
    for (const f of files) {
      mkdirSync(dirname(join(temp, f)), { recursive: true })
      writeFileSync(join(temp, f), git('show', `${ref}:${f}`))
    }
    const load = (f) => import(/* @vite-ignore */ pathToFileURL(join(temp, ENGINE, f)).href)
    const [dose, documents] = [await load('dose.js'), await load('documents.js')]
    const engine = { doseFor: dose.doseFor, readPatient: dose.readPatient, readDisease: documents.readDisease }
    if (Object.values(engine).some((f) => typeof f !== 'function')) throw new Error('doseFor, readPatient or readDisease is missing')
    return { ...engine, temp }
  } catch (e) {
    return { failed: temp ? why(e).replaceAll(`${realpathSync(temp)}/`, '').replaceAll(`${temp}/`, '') : why(e), temp }
  } finally {
    if (temp) rmSync(temp, { recursive: true, force: true }) // what was imported stays in memory
  }
}

// The large adolescent reaches maximum doses (vincristine 2 mg: acceptance test 5 in docs/TESTING.md), which the 8-year-old does not
const CHILDREN = [['8 years, 26 kg', { height: 128, weight: 26, years: 8 }], ['16 years, 78 kg', { height: 175, weight: 78, years: 16 }]]
const INFANTS = [['7 months, 7.5 kg', { height: 66, weight: 7.5, years: 0, months: 7 }], ['2 months, 5 kg', { height: 57, weight: 5, years: 0, months: 2 }]]

/** plan -> { what: words }: everything a clinician reads on the pages of the plan, with the doses of the test children or infants. */
export function outcome(version, code, engine = today) {
  const names = version.list(`content/${code}`).filter((f) => f.startsWith(`${code}_`) && f.endsWith('.json'))
  const disease = version.read(`content/${code}/disease.json`)
  const data = engine.readDisease(disease, Object.fromEntries(names.map((f) => [f.replace('.json', ''), version.read(`content/${code}/${f}`)])))
  const out = new Map()
  for (const p of data.plans.values()) {
    const facts = new Map([['Who gets this plan', p.branches.map((b) => [b.stratum, b.subtype, b.riskGroup, b.ageGroup, b.downSyndrome === 'Yes' ? 'Down syndrome' : '', b.blinatumomab, b.nelarabine, b.ageAtDiagnosis].filter(Boolean).join(', ')).join(' / ')]])
    for (const c of p.cards) facts.set(`Card: ${c.title}${c.code.startsWith('E') ? ` ${c.code}` : ''}`, `${c.cardDescription || ''}${(c.transferTo || []).join(', ')} ${JSON.stringify(data.detail(p, c)?.cardViewSection || '').replace(/[{}[\]"]/g, ' ').replace(/\s+/g, ' ').slice(0, 1500)}`)
    p.courses.forEach((id, n) => {
      const c = data.courses.get(id)
      const label = `${c.name}${p.courses.slice(0, n).filter((x) => x === id).length ? ` (again, course ${n + 1})` : ''}`
      const patients = (c.infant ? INFANTS : CHILDREN).map(([name, typed]) => [name, engine.readPatient(typed).patient])
      const seen = {}
      for (const r of c.rows) {
        const key = `${label}: ${r.drugName}`
        seen[key] = (seen[key] || 0) + 1
        const doses = patients.map(([name, patient]) => {
          const dose = engine.doseFor(r, { infant: Boolean(c.infant), patient, disease })
          return `${name}: ${[dose.start && `start ${dose.start.if} ${dose.start.text}`, dose.text || dose.none || `needs ${dose.needs?.join(' and ')}`].filter(Boolean).join(', ')}`
        })
        facts.set(seen[key] > 1 ? `${key} (${seen[key]})` : key, [r.drugdose, r.route, r.frequency, `days ${r.days}`, r.total, ...(r.instructions || []), r.max && `maximum ${r.max.amount} ${r.max.unit}`, ...doses, ...(r.when || []).map((w) => `only if ${w}`), r.limit, r.omitIf && `omit if ${r.omitIf}`, r.omit].filter(Boolean).join('; '))
      }
      facts.set(`${label}: start`, p.courseFacts[n].criteria)
      facts.set(`${label}: notes of the guideline`, p.courseFacts[n].footnoteTexts.join(' | '))
      facts.set(`${label}: under review`, p.courseFacts[n].reviewNotes.map((x) => x.note).join(' | '))
      facts.set(`${label}: instructions`, (c.notes || []).map((x) => `${x.when.join(' ')} ${x.text}`.trim()).join(' | '))
    })
    facts.set('Order of courses', p.courses.map((id) => data.courses.get(id).name).join(', '))
    out.set(p.id, facts)
  }
  // The pages that are not about one plan: any sentence that came or went
  const sentences = new Set()
  const walk = (x) => { if (typeof x === 'string') { if (x.length > 12) sentences.add(x) } else if (x && typeof x === 'object') Object.values(x).forEach(walk) }
  for (const d of [data.risk, data.radiotherapy, data.surgery, data.preEvaluations, disease]) walk(d)
  return { plans: out, sentences }
}

/** The approved side of one disease, with its own calculator. Where that fails: today's, with the reason; where both fail: lost. */
export function approved(version, code, engine) {
  let reason = engine.failed
  if (!reason) try { return { outcome: outcome(version, code, engine) } } catch (e) { reason = why(e) }
  try { return { outcome: outcome(version, code), reason } } catch (e) { return { reason, lost: why(e) } }
}

/** Adds what differs between the approved outcome (a) and this one (b) of a disease to groups and texts. */
export function compare(a, b, groups = new Map(), texts = []) {
  let touched = 0, added = 0
  for (const id of a.plans.keys()) if (!b.plans.has(id)) groups.set(`Plan\n${id}\nremoved`, [id])
  for (const [id, facts] of b.plans) {
    const old = a.plans.get(id)
    if (!old) { added++; continue }
    let any = false
    for (const key of new Set([...old.keys(), ...facts.keys()])) {
      const [was, is] = [old.get(key) ?? 'not in the plan', facts.get(key) ?? 'not in the plan']
      if (was === is) continue
      any = true
      const g = `${key}\n${was.replace(/\n/g, ' ')}\n${is.replace(/\n/g, ' ')}`
      groups.set(g, [...(groups.get(g) || []), id])
    }
    if (any) touched++
  }
  for (const s of a.sentences) if (!b.sentences.has(s)) texts.push(`- **Gone:** ${s.slice(0, 300)}`)
  for (const s of b.sentences) if (!a.sentences.has(s)) texts.push(`- **New:** ${s.slice(0, 300)}`)
  return { groups, texts, touched, added }
}

/** The exit code. fallback, notCompared: diseases whose comparison is incomplete, which no words can make up for. */
export function exitCode({ listed = 0, fallback = 0, notCompared = 0, words = 0 }, requireWords) {
  return requireWords && (fallback || notCompared || (listed && !words)) ? 1 : 0
}

async function report() {
  const arg = (name, fallback) => { const i = process.argv.indexOf(name); return i > 0 ? process.argv[i + 1] : fallback }
  const base = arg('--base', 'origin/main')
  const from = git('merge-base', base, 'HEAD').trim()
  const then = at(from)
  const engine = await loadEngine(from)
  const groups = new Map()
  let total = 0, touched = 0, added = 0
  const texts = [], unsure = [], fallback = []
  for (const code of now.list('content')) {
    const b = outcome(now, code)
    total += b.plans.size
    if (!then.list('content').includes(code)) { added += b.plans.size; continue }
    const a = approved(then, code, engine)
    if (a.lost) { unsure.push(`**${code} was not compared: the approved version's calculator could not be run (${a.reason}), and today's could not work out the approved documents (${a.lost}).**`); continue }
    if (a.reason) fallback.push({ code, reason: a.reason })
    const found = compare(a.outcome, b, groups, texts)
    touched += found.touched
    added += found.added
  }
  const notCompared = unsure.length
  if (fallback.length) unsure.unshift(`**The approved version's calculator could not be run for ${fallback.map((f) => f.code).join(', ')} (${fallback[0].reason}), so both versions were worked out with today's calculator: a change of the calculator alone would not show here.**`)
  const lines = ['## What changes for patients', '', `${total} treatment plans, compared with ${base}. ${touched ? `**${touched} plans are different.**` : unsure.length ? 'No difference is listed.' : 'No plan is different.'}${added ? ` ${added} are new.` : ''}`, '']
  if (unsure.length) lines.push(...unsure, '', '**The comparison of the calculators could not be made. Repair `scripts/clinical-effect.mjs` (or the cause named above) in the same change, so that both versions can be worked out; words alone do not pass this.**', '')
  if (groups.size) {
    // The two texts from where they begin to differ, so that a change in a long card can be seen
    const apart = (x, y) => { let i = 0; while (i < x.length && x[i] === y[i]) i++; const s = Math.max(0, i - 70); return [x, y].map((t) => `${s ? '... ' : ''}${t.slice(s, s + 260)}`.replace(/\|/g, '/')) }
    lines.push('| What | Before | After | Plans | For example |', '|---|---|---|---|---|')
    const sorted = [...groups].sort((x, y) => y[1].length - x[1].length)
    for (const [g, who] of sorted.slice(0, 80)) { const [key, was, is] = g.split('\n'); lines.push(`| ${key} | ${apart(was, is).join(' | ')} | ${who.length} | ${who[0]} |`) }
    if (sorted.length > 80) lines.push('', `And ${sorted.length - 80} more kinds of difference.`)
  }
  if (texts.length) lines.push('', `**Sentences on the other pages:** ${texts.length} came or went`, ...texts.slice(0, 40))
  const said = [...git('log', '--no-merges', '--format=%B', `${from}..HEAD`).matchAll(/^Effect: (.+)$/gm)].map((m) => m[1]).filter((w) => w.split(/\s+/).length >= 4)
  if (said.length) lines.push('', '**In the words of the people who made the change:**', ...said.map((w) => `- ${w}`))
  // What could not be worked out may have changed
  if ((groups.size || texts.length || unsure.length) && !said.length) {
    lines.push('', '**Nobody has said in words what this changes for patients (RULES.md, R10).** Save again with: `python3 tools/work.py save "what you changed" --effect "what changes, for whom, and why"`')
  }
  process.exitCode = exitCode({ listed: groups.size + texts.length, fallback: fallback.length, notCompared, words: said.length }, process.argv.includes('--require-words'))
  console.log(lines.join('\n'))
  if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `${lines.join('\n')}\n`)
}

// Only when this file is run, not when a test imports it
if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) await report()
