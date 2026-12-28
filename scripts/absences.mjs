// The statements of one disease on what its guideline does not say, as JSON: node scripts/absences.mjs <CODE>
// pipeline/absences.py runs this and searches the whole guideline for each.
import { forms, statementsOf, topicsOf } from './guards.mjs'
import { load } from './load.mjs'

const code = process.argv[2]
if (!code) throw new Error('Which disease? node scripts/absences.mjs <CODE>')
console.log(JSON.stringify(statementsOf(load(code), forms(code)).map((s) => ({ ...s, topics: topicsOf(s.says) }))))
