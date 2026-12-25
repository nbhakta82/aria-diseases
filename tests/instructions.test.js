import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { describe, expect, test } from 'vitest'
import form from '../src/host/review-form.json'

/* The documents repeat names and numbers from the code. This finds the ones that are out of date. */
const read = (f) => readFileSync(f, 'utf8')
const DOCS = ['README.md', 'RULES.md', 'SECURITY.md', 'CHANGELOG.md', 'THIRD-PARTY-NOTICES.md', 'AGENTS.md', ...readdirSync('docs').filter((f) => f.endsWith('.md')).map((f) => join('docs', f))]
const pkg = JSON.parse(read('package.json'))

describe('the instructions match the code', () => {
  test('links, headings, files and commands exist', () => {
    const anchors = (text) => [...text.matchAll(/^#+ (.+)$/gm)].map((m) => m[1].toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, '').trim().replace(/\s/g, '-'))
    const wrong = []
    for (const doc of DOCS) {
      const text = read(doc)
      for (const [, target] of text.matchAll(/\]\((?!https?:|mailto:)([^)\s]+)\)/g)) {
        const [file, anchor] = target.split('#')
        const path = file ? join(dirname(doc), file) : doc
        if (!existsSync(path)) wrong.push(`${doc}: ${target}`)
        else if (anchor && !anchors(read(path)).includes(anchor)) wrong.push(`${doc}: no heading ${target}`)
      }
      for (const [, script] of text.matchAll(/npm run ([\w:-]+)/g)) if (!pkg.scripts[script]) wrong.push(`${doc}: npm run ${script}`)
      for (const [, path] of text.matchAll(/`((?:src|tests|tests_tools|e2e|scripts|tools|docs|pipeline|sources|\.github)\/[\w./-]+\.\w+)`/g)) if (!existsSync(path)) wrong.push(`${doc}: ${path}`)
      for (const [, path] of text.matchAll(/`(\w+\.py)`/g)) if (!existsSync(`pipeline/${path}`) && !existsSync(`tools/${path}`)) wrong.push(`${doc}: ${path}`)
    }
    expect(wrong).toEqual([])
  })
  test('versions and numbers are right', () => {
    const notices = read('THIRD-PARTY-NOTICES.md')
    for (const [name, version] of Object.entries(pkg.dependencies)) expect(notices, name).toContain(`| ${version} |`)
    expect(read('docs/ADD-A-DISEASE.md')).toContain(`${form.items.length} questions`)
    expect(read('docs/TESTING.md')).toContain(`${JSON.parse(read('sources/ALL/second-reading.json')).plans.length} plans`)
    expect(read('CHANGELOG.md')).toContain(`## ${pkg.version}`)
    const cycles = JSON.parse(read('content/ALL/ALL_CHEMOTHERAPY_CYCLES.json')).all_chemo_cycles_val[0]
    const plans = Object.keys(JSON.parse(read('content/ALL/ALL_TREATMENT_BUNDLE_CARDS.json')).all_treatment_bundle_cards_val[0].planCourses)
    expect(read('docs/HANDOFF.md')).toContain(`${plans.length} plans, ${Object.keys(cycles.courses).length} courses`)
    expect(read('docs/HANDOFF.md')).toContain(`${form.items.length} questions`)
    for (const doc of ['docs/HANDOFF.md', 'docs/SPECIFICATION.md', 'SECURITY.md']) expect(read(doc), doc).toMatch(new RegExp(`(version|prototype) ${pkg.version}`, 'i'))
  })
  test('the specification names every route and every setting', () => {
    const spec = read('docs/SPECIFICATION.md')
    for (const [, path, name] of read('src/disease/index.js').matchAll(/page\('([^']+)', '([^']+)'/g)) { expect(spec).toContain(`/:cancer/${path}`); expect(spec).toContain(`\`${name}\``) }
    for (const key of Object.keys(JSON.parse(read('content/ALL/disease.json')))) expect(spec, key).toContain(`\`${key}\``)
  })
  test('every disease has been compared with ARIA, page by page', () => {
    for (const code of readdirSync('content')) {
      const file = `docs/aria-comparison/${code}.md`
      expect(existsSync(file), `${file} is missing: see docs/COMPARE-WITH-ARIA.md`).toBe(true)
      const record = read(file)
      const compared = record.match(/^- Compared with: ([^(\n]+)/m)?.[1] || ''
      // ARIA's public style sheet alone is the fallback when nobody can sign in
      if (!compared.startsWith('public style sheet only')) expect(compared.split(',').filter((d) => d.trim()).length, `${file}: three diseases of ARIA, separated by commas`).toBeGreaterThanOrEqual(3)
      for (const line of ['Builder\'s comparison', 'Independent check', 'Final check']) expect(record, file).toMatch(new RegExp(`^- ${line}: \\S`, 'm'))
    }
  })
  test('every option of the module is explained to the developers', () => {
    const used = new Set([...read('src/disease/index.js').matchAll(/^ \* (\w+)(?:\(|\s{2,})/gm)].map((m) => m[1]))
    for (const option of ['load', 'stratum', 'onDisease', 'links', 'review']) { expect(read('docs/INTEGRATION.md'), option).toContain(option); expect(used.has(option), option).toBe(true) }
  })
  test('every document that ARIA must load is listed for the developers', () => {
    for (const f of readdirSync('content/ALL').filter((n) => n.startsWith('ALL_'))) expect(read('docs/INTEGRATION.md'), f).toContain(f.replace('.json', ''))
  })
})
