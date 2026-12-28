/* The kinds of page a disease has. Each is built, or sources/<CODE>/pages.json says in notBuilt why not (scripts/check-content.mjs). */
import { radiotherapyPages, preEvaluationPages, surgeryPages } from './blocks.js'

export const PAGE_KINDS = {
  trees: 'Decision trees',
  tableView: 'Table view',
  planSummaries: 'Plan summaries',
  courseOrders: 'Course orders',
  preEvaluations: 'Pre-evaluations',
  background: 'Background information: definition, age range, criteria for using',
  stagingRisk: 'Staging/Risk',
  surgery: 'Surgery',
  radiotherapy: 'Radiotherapy',
  supportiveCare: 'Supportive care'
}

const BACKGROUND = /background|criteria/i

export function builtPages(data) {
  const pre = preEvaluationPages(data.preEvaluations).filter((p) => p.parts.some((x) => x.blocks.length))
  const tree = data.branches.length > 0
  return {
    trees: tree,
    tableView: tree,
    planSummaries: data.plans.size > 0 && [...data.plans.values()].every((p) => p.cards.length),
    courseOrders: data.courses.size > 0,
    preEvaluations: pre.some((p) => !BACKGROUND.test(p.title)),
    background: pre.some((p) => BACKGROUND.test(p.title)),
    stagingRisk: Boolean(data.risk?.sections?.length),
    surgery: surgeryPages(data.surgery).length > 0,
    radiotherapy: radiotherapyPages(data.radiotherapy).length > 0,
    supportiveCare: false // the module has no such page
  }
}

/** reasons: { kind: why it is not built }, from sources/<CODE>/pages.json */
export function pageFaults(data, reasons = {}) {
  const built = builtPages(data)
  const faults = Object.keys(reasons).filter((k) => !PAGE_KINDS[k]).map((k) => `notBuilt names a kind of page that does not exist: ${k}`)
  for (const [kind, name] of Object.entries(PAGE_KINDS)) {
    const why = String(reasons[kind] || '').trim()
    if (!built[kind] && !why) faults.push(`no page "${name}": build it, or write why not in sources/${data.disease.code}/pages.json, notBuilt.${kind}`)
    if (built[kind] && why) faults.push(`page "${name}" is built, but notBuilt.${kind} says it is not`)
  }
  return faults
}
