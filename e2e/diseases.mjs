// Every disease after leukemia, in a browser: each kind of page at 7 widths, accessibility (WCAG 2.2 AA), and on paper.
// npm run build && node e2e/diseases.mjs
import { readdirSync, readFileSync } from 'node:fs'
import { chromium } from 'playwright'
import { readDisease } from '../src/disease/engine/documents.js'
import { reporter, serve } from './server.mjs'

const read = (f) => JSON.parse(readFileSync(f, 'utf8'))
const axe = readFileSync('node_modules/axe-core/axe.min.js', 'utf8')
const { ok, end } = reporter()
const site = await serve({ csp: false })
const browser = await chromium.launch()
const page = await (await browser.newContext({ reducedMotion: 'reduce' })).newPage()
const errors = []
page.on('pageerror', (e) => errors.push(e.message))
for (const code of readdirSync('content').filter((c) => c !== 'ALL')) {
  const disease = read(`content/${code}/disease.json`)
  const data = readDisease(disease, Object.fromEntries(readdirSync(`content/${code}`).filter((f) => f.startsWith(`${code}_`)).map((f) => [f.replace('.json', ''), read(`content/${code}/${f}`)])))
  const plans = [...data.plans.values()]
  // One plan of each make-up of cards, one course of each kind, and every tree
  const kinds = new Map(plans.map((p) => [p.cards.map((c) => c.title).join('|'), p]))
  const courses = new Map(plans.flatMap((p) => p.courses.map((id, n) => [id, `treatment-plan/${p.id}/${n + 1}`])))
  const alternative = plans.find((p) => p.alternatives.length)
  const details = new Map([...kinds.values()].flatMap((p) => p.cards.filter((c) => c.viewDetails === 'Y').map((c) => [c.title, `treatment-plan/${p.id}?details=${c.code}`])))
  const paths = [
    ...disease.strata.flatMap((s) => disease.subtypes.filter((b) => b.strata.includes(s)).map((b) => `treatment-plan?stratum=${s}&backbone=${b.code}`)),
    ...[...kinds.values()].map((p) => `treatment-plan/${p.id}`), ...courses.values(), ...details.values(),
    ...(alternative ? [`treatment-plan/${alternative.id}?regimen=${encodeURIComponent(alternative.alternatives[0])}`] : []),
    'pre-evaluations', ...(data.risk?.sections || []).map((s) => `staging-risk?section=${s.id}`), 'surgery-details', 'radiotherapy-details'
  ]
  const wide = [], faults = [], cut = [], empty = []
  for (const path of paths) {
    await page.setViewportSize({ width: 1366, height: 900 })
    await page.goto(`${site.url}#/${disease.slug}/${path}`)
    await page.locator('.ag-dis h2').first().waitFor({ timeout: 15000 }).catch(() => empty.push(path))
    // An accordion opens one part at a time: each part is looked at
    const folds = page.locator('.s-fold button[aria-expanded]')
    for (let k = 0; k < Math.max(1, await folds.count()); k++) {
      if (await folds.count() && await folds.nth(k).getAttribute('aria-expanded') === 'false') await folds.nth(k).click()
      for (const width of [320, 390, 576, 768, 992, 1366, 1920]) {
        await page.setViewportSize({ width, height: 900 })
        const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
        if (over > 0) wide.push(`${path} at ${width}: ${over}`)
      }
      await page.setViewportSize({ width: 1366, height: 900 })
      await page.evaluate(axe)
      const result = await page.evaluate(() => window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }))
      for (const v of result.violations) faults.push(`${path}: ${v.id} ${v.nodes[0].target}`)
      // On paper nothing may stick out of the sheet: A4 with its margins is 718 points of the screen wide
      await page.emulateMedia({ media: 'print' })
      await page.setViewportSize({ width: 718, height: 1000 })
      const out = await page.evaluate(() => [...document.querySelectorAll('.ag-dis table, .ag-dis svg')].filter((t) => t.getClientRects().length && t.getBoundingClientRect().right > window.innerWidth + 1).map((t) => `${t.tagName} ${Math.round(t.getBoundingClientRect().right)}`))
      if (out.length) cut.push(`${path}: ${out}`)
      await page.emulateMedia({ media: null })
    }
  }
  ok(`${code}: ${paths.length} pages open`, !empty.length, empty.join('; '))
  ok(`${code}: no page is wider than the screen, 320 to 1920 pixels`, !wide.length, wide.slice(0, 10).join('; '))
  ok(`${code}: no accessibility faults`, !faults.length, faults.slice(0, 10).join('; '))
  ok(`${code}: on paper no table or tree is cut off`, !cut.length, cut.slice(0, 10).join('; '))
}
ok('no page errors', !errors.length, errors[0])
await browser.close()
site.close()
end()
