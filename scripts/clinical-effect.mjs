// What would change for patients? Compares every plan of every disease in the approved version with this version, and says each difference in words.
//   npm run clinical:effect                      compare with origin/main
//   npm run clinical:effect -- --base v0.1.0     compare with another version
//   ... --require-words                          fail if there is a difference and no save explains it (used on GitHub, RULES.md R10)
import { execFileSync } from 'node:child_process'
import { appendFileSync, readdirSync, readFileSync } from 'node:fs'
import { doseFor, readPatient } from '../src/disease/engine/dose.js'
import { readDisease } from '../src/disease/engine/documents.js'

const arg = (name, fallback) => { const i = process.argv.indexOf(name); return i > 0 ? process.argv[i + 1] : fallback }
const base = arg('--base', 'origin/main')
const git = (...a) => execFileSync('git', a, { encoding: 'utf8', maxBuffer: 1e9 })
const from = git('merge-base', base, 'HEAD').trim()
const then = { list: (dir) => git('ls-tree', '--name-only', from, `${dir}/`).split('\n').filter(Boolean).map((f) => f.split('/').pop()), read: (f) => JSON.parse(git('show', `${from}:${f}`)) }
const now = { list: (dir) => readdirSync(dir), read: (f) => JSON.parse(readFileSync(f, 'utf8')) }

/** plan -> { what: words }: everything a clinician reads on the pages of the plan, with the doses of one child or infant. */
function outcome(version, code) {
  const names = version.list(`content/${code}`).filter((f) => f.startsWith(`${code}_`) && f.endsWith('.json'))
  const disease = version.read(`content/${code}/disease.json`)
  const data = readDisease(disease, Object.fromEntries(names.map((f) => [f.replace('.json', ''), version.read(`content/${code}/${f}`)])))
  const out = new Map()
  for (const p of data.plans.values()) {
    const facts = new Map([['Who gets this plan', p.branches.map((b) => [b.stratum, b.subtype, b.riskGroup, b.ageGroup, b.downSyndrome === 'Yes' ? 'Down syndrome' : '', b.blinatumomab, b.nelarabine, b.ageAtDiagnosis].filter(Boolean).join(', ')).join(' / ')]])
    for (const c of p.cards) facts.set(`Card: ${c.title}${c.code.startsWith('E') ? ` ${c.code}` : ''}`, `${c.cardDescription || ''}${(c.transferTo || []).join(', ')} ${JSON.stringify(data.detail(p, c)?.cardViewSection || '').replace(/[{}[\]"]/g, ' ').replace(/\s+/g, ' ').slice(0, 1500)}`)
    p.courses.forEach((id, n) => {
      const c = data.courses.get(id)
      const label = `${c.name}${p.courses.slice(0, n).filter((x) => x === id).length ? ` (again, course ${n + 1})` : ''}`
      const { patient } = readPatient(c.infant ? { height: 66, weight: 7.5, years: 0, months: 7 } : { height: 128, weight: 26, years: 8 })
      const seen = {}
      for (const r of c.rows) {
        const key = `${label}: ${r.drugName}`
        seen[key] = (seen[key] || 0) + 1
        const dose = doseFor(r, { infant: Boolean(c.infant), patient, disease })
        facts.set(seen[key] > 1 ? `${key} (${seen[key]})` : key, [r.drugdose, r.route, r.frequency, `days ${r.days}`, r.total, ...(r.instructions || []), dose.start && `start ${dose.start.if} ${dose.start.text}`, r.max && `maximum ${r.max.amount} ${r.max.unit}`, dose.text, ...(r.when || []).map((w) => `only if ${w}`), r.limit, r.omitIf && `omit if ${r.omitIf}`, r.omit].filter(Boolean).join('; '))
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

const groups = new Map()
let total = 0, touched = 0, added = 0
const texts = []
for (const code of now.list('content')) {
  const b = outcome(now, code)
  total += b.plans.size
  if (!then.list('content').includes(code)) { added += b.plans.size; continue }
  const a = outcome(then, code)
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
}
const lines = ['## What changes for patients', '', `${total} treatment plans, compared with ${base}. ${touched ? `**${touched} plans are different.**` : 'No plan is different.'}${added ? ` ${added} are new.` : ''}`, '']
if (groups.size) {
  // The two texts from where they begin to differ, so that a change in a long card can be seen
  const apart = (x, y) => { let i = 0; while (i < x.length && x[i] === y[i]) i++; const s = Math.max(0, i - 40); return [x, y].map((t) => `${s ? '... ' : ''}${t.slice(s, s + 260)}`.replace(/\|/g, '/')) }
  lines.push('| What | Before | After | Plans | For example |', '|---|---|---|---|---|')
  const sorted = [...groups].sort((x, y) => y[1].length - x[1].length)
  for (const [g, who] of sorted.slice(0, 80)) { const [key, was, is] = g.split('\n'); lines.push(`| ${key} | ${apart(was, is).join(' | ')} | ${who.length} | ${who[0]} |`) }
  if (sorted.length > 80) lines.push('', `And ${sorted.length - 80} more kinds of difference.`)
}
if (texts.length) lines.push('', `**Sentences on the other pages:** ${texts.length} came or went`, ...texts.slice(0, 40))
const said = [...git('log', '--no-merges', '--format=%B', `${from}..HEAD`).matchAll(/^Effect: (.+)$/gm)].map((m) => m[1]).filter((w) => w.split(/\s+/).length >= 4)
if (said.length) lines.push('', '**In the words of the people who made the change:**', ...said.map((w) => `- ${w}`))
if ((groups.size || texts.length) && !said.length) {
  lines.push('', '**Nobody has said in words what this changes for patients (RULES.md, R10).** Save again with: `python3 tools/work.py save "what you changed" --effect "what changes, for whom, and why"`')
  if (process.argv.includes('--require-words')) process.exitCode = 1
}
console.log(lines.join('\n'))
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, `${lines.join('\n')}\n`)
