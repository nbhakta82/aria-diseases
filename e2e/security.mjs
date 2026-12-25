// Evidence for SECURITY.md: network traffic, browser storage, Content Security Policy, hostile links, accessibility, and every page at 7 widths.
// npm run build && npm run e2e:security
import { createRequire } from 'node:module'
import { readFileSync } from 'node:fs'
import { chromium } from 'playwright'
import { PAGES } from './pages.mjs'
import { reporter, serve } from './server.mjs'

const axe = readFileSync(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf8')
const { ok, end } = reporter()
const site = await serve()
const browser = await chromium.launch()
const context = await browser.newContext()
await context.addInitScript(() => {
  window.__csp = []
  document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(`${e.violatedDirective} ${e.blockedURI} line ${e.lineNumber}`))
})
const outside = new Set(), errors = []
context.on('request', (r) => { if (!r.url().startsWith(site.url) && !/^(data|blob|about):/.test(r.url())) outside.add(r.url()) })
const open = async (path) => {
  const page = await context.newPage()
  page.on('pageerror', (e) => errors.push(`${path.slice(0, 60)}: ${e.message}`))
  await page.goto(site.url + path)
  await page.locator('h1').first().waitFor()
  await page.waitForTimeout(500)
  return page
}
const policy = new Set()
for (const [name, path] of Object.entries(PAGES)) {
  const page = await open(path)
  for (const v of await page.evaluate(() => window.__csp)) policy.add(`${name}: ${v}`)
  await page.evaluate(axe)
  const found = await page.evaluate(async () => (await window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] })).violations.flatMap((v) => v.nodes.map((n) => `${v.id} ${n.target}`)))
  ok(`accessibility: ${name}`, !found.length, found.slice(0, 5).join('; '))
  const wide = []
  for (const width of [320, 390, 576, 768, 992, 1280, 1920]) {
    await page.setViewportSize({ width, height: 900 })
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
    if (extra > 0) wide.push(`${width}: +${extra}`)
  }
  ok(`no sideways scrolling at 7 widths: ${name}`, !wide.length, wide.join(', '))
  await page.close()
}
{
  const page = await open(PAGES.course)
  await page.getByLabel('Height (cm)').fill('110'); await page.getByLabel('Weight (kg)').fill('20'); await page.getByLabel('Years').fill('5')
  const kept = await page.evaluate(async () => [localStorage.length, sessionStorage.length, document.cookie.length, (await indexedDB.databases()).length, location.href.includes('110')])
  ok('height, weight and age are kept nowhere, also not in the address', kept.every((n) => !n), String(kept))
  await page.close()
}
ok('no violation of the Content Security Policy', policy.size === 0, [...policy].join('\n'))
ok('no request to any other server', outside.size === 0, [...outside].join('\n'))
const ALL = '#/acute-lymphoblastic-leukemia/treatment-plan'
for (const [name, path] of Object.entries({
  'HTML in the plan ID': `${ALL}/${encodeURIComponent('<img src=x onerror=window.__ran=1>')}`, 'HTML in a choice': `${ALL}?stratum=${encodeURIComponent('<svg onload=window.__ran=1>')}&backbone=__proto__&ageGroup=constructor`,
  'a course that does not exist': `${ALL}/ALL-A-COG-B1/99`, 'a very long ID': `${ALL}/${'A'.repeat(20000)}`, 'a section that does not exist': '#/acute-lymphoblastic-leukemia/staging-risk?section=__proto__',
  'a disease that does not exist': '#/no-such-disease/treatment-plan', 'a question that does not exist': '#/review?q=999'
})) {
  const page = await open(path)
  ok(`hostile link does no harm: ${name}`, !(await page.evaluate(() => window.__ran === 1 || ({}).polluted)))
  await page.close()
}
ok('no page errors', errors.length === 0, errors.join('\n'))
await browser.close(); site.close(); end()
