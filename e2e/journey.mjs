/* The way a clinician goes, in Playwright's own hidden browser. node e2e/journey.mjs [chromium|webkit|firefox] [--pictures FOLDER] */
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import * as browsers from 'playwright'
import { preview } from 'vite'

const name = ['chromium', 'webkit', 'firefox'].find((b) => process.argv.includes(b)) || 'chromium'
const folder = process.argv.includes('--pictures') ? process.argv[process.argv.indexOf('--pictures') + 1] : null
const server = await preview({ preview: { port: 4179, strictPort: false }, logLevel: 'error' })
const site = server.resolvedUrls.local[0]
const browser = await browsers[name].launch()
const axe = readFileSync(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf8')
const wrong = []
const check = (ok, what) => { if (!ok) wrong.push(what); console.log(`${ok ? 'ok ' : 'NOT'} ${what}`) }
const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage()
page.on('pageerror', (e) => wrong.push(`error on the page: ${e.message}`))
page.on('console', (m) => { if (m.type() === 'error') wrong.push(`console: ${m.text()}`) })
const outside = new Set()
page.on('request', (r) => { if (!r.url().startsWith(site) && !r.url().startsWith('data:')) outside.add(new URL(r.url()).host) })
const go = async (path) => { await page.goto(`${site}#${path}`); await page.waitForLoadState('networkidle') }
const picture = async (label) => { if (folder) await page.screenshot({ path: `${folder}/${label}.jpg`, type: 'jpeg', quality: 70, fullPage: false }) }
const ALL = '/acute-lymphoblastic-leukemia'

async function inspect(label) {
  await page.addScriptTag({ content: axe })
  const found = await page.evaluate(async () => (await window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21aa'] })).violations.map((v) => `${v.id}: ${v.nodes.length} x ${v.nodes[0].target} ${v.nodes[0].failureSummary?.split('\n')[1] || ''}`))
  check(!found.length, `${label}: no accessibility faults ${found.join(' | ').slice(0, 600)}`)
}

await go('/'); check(await page.getByRole('heading', { level: 1 }).innerText() !== '', 'the first page opens'); await inspect('first page')
await go(`${ALL}/treatment-plan`)
await page.locator('a.plan').first().waitFor()
check(await page.getByRole('heading', { name: /Resource-Defined Stratum A/i }).count() === 1, 'opens at Stratum A without a hospital')
check(await page.getByLabel('Group', { exact: true }).isDisabled(), 'only COG in Stratum A'); await picture('tree-a')
await page.getByLabel('Stratum', { exact: true }).selectOption('D'); await page.getByLabel('Group', { exact: true }).selectOption('BFM')
check(await page.locator('a.plan').count() === 16, `BFM in Stratum D shows 15 plans and a pointer: ${await page.locator('a.plan').count()}`); await picture('tree-d-bfm'); await inspect('decision tree')
check(await page.locator('a.plan text').first().evaluate((e) => getComputedStyle(e).textDecorationLine === 'none'), 'the plan boxes of the tree are not underlined')
await page.locator('.define').click(); check(await page.locator('dialog[open]').getByText('Favorable').count() > 0, '"TCS" of the legend explains the survival groups'); await page.keyboard.press('Escape')
await page.getByRole('button', { name: 'Table View' }).click(); check(await page.locator('table tbody tr').count() === 16, 'the table has the same rows'); await inspect('table view')
await page.keyboard.press('Escape'); check(await page.locator('dialog[open]').count() === 0 && await page.evaluate(() => /Table View/.test(document.activeElement.innerText)), 'Escape closes the window, and the focus is back on its button')
await page.getByPlaceholder('Enter Plan ID').fill('all-e-cog-i1'); await page.getByRole('button', { name: 'Search' }).click()
check(await page.getByText('Treatment Summary: ALL-E-COG-I1').count() > 0, 'a Stratum E plan is found by its ID (ARIA 6.3.0 stops here)')
await go(`${ALL}/treatment-plan/ALL-D-BFM-B2`); await picture('summary'); await inspect('plan')
check(await page.locator('a.course').count() === 14, `BFM high risk: 14 courses with three Protocol III: ${await page.locator('a.course').count()}`)
check(await page.getByRole('link', { name: 'ALL-D-COG-B2', exact: true }).count() > 0, 'the transfer to COG is a link')
await page.getByRole('link', { name: /View details/ }).first().click(); await page.locator('.chips').waitFor()
check(await page.locator('.chips .chip').count() === 3 && await page.locator('a.course').count() === 0, '"View details" opens on its own, with its own step, as in ARIA'); await picture('details'); await inspect('details')
await page.locator('.chips').getByRole('link', { name: /Treatment Summary/ }).click(); check(await page.locator('a.course').count() === 14, 'the step leads back to the summary')
await go(`${ALL}/treatment-plan/ALL-E-BFM-T2?details=R21`); check(await page.getByText('Expert decision.').count() > 0, '"View details" keeps the plan\'s note')
await go(`${ALL}/treatment-plan/ALL-D-BFM-IT1/1`); check(await page.getByText('Not to be used.').count() > 0 && await page.locator('table.doses, table.calendar').count() === 0, 'a plan that is not to be used says so and gives no doses'); await picture('retired'); await inspect('retired plan')
await go(`${ALL}/treatment-plan/ALL-D-BFM-B2`)
await page.locator('a.course').first().click()
await page.getByLabel('Height (cm)').fill('110'); await page.getByLabel('Weight (kg)').fill('20'); await page.getByLabel('Years').fill('5')
check(await page.getByText('0.78 m²').count() > 0, 'BSA by Mosteller'); check(await page.getByText('1.17 mg').count() > 0, 'vincristine 1.5 mg/m² at 0.78 m² is 1.17 mg'); await picture('course'); await inspect('course')
await page.getByRole('link', { name: /^Next/ }).click(); check(await page.getByLabel('Height (cm)').inputValue() === '110', 'the measurements stay for the next course')
await go(`${ALL}/treatment-plan/ALL-D-BFM-B1/1`); check(await page.getByLabel('Height (cm)').inputValue() === '', 'another plan starts without the measurements of the last patient')
await go(`${ALL}/treatment-plan/ALL-D-BFM-B2/11`); check(await page.getByText('Under review.').count() > 0, 'an open point is shown'); await picture('open-point')
await go(`${ALL}/treatment-plan/ALL-D-COG-T1/2`); check(await page.getByText('Nelarabine not available.').count() > 0 && await page.getByText('Not given: nelarabine is not available').count() > 0, 'nelarabine is crossed out, and the days are flagged'); await picture('nelarabine')
await go(`${ALL}/treatment-plan/ALL-A-COG-IB`); check(await page.getByText(/recommends palliative treatment/).count() > 0, 'infants in stratum A: palliative treatment is named first'); await picture('infant'); await inspect('infant plan')
await go(`${ALL}/treatment-plan/ALL-C-COG-B2/2`); check(await page.getByText('Omit if:').count() > 0, 'an omission stands beside the drug'); await picture('omit')
await go(`${ALL}/treatment-plan/NOT-A-PLAN`); check(await page.getByRole('alert').count() > 0, 'an unknown plan says so')
for (const [path, label] of [['pre-evaluations', 'pre-evaluations'], ['staging-risk?section=cog-b', 'risk'], ['surgery-details?section=1', 'surgery'], ['radiotherapy-details?section=2', 'radiotherapy']]) { await go(`${ALL}/${path}`); await page.locator('.ag-dis .s-card, .ag-dis .s-fold-body:visible').first().waitFor({ timeout: 5000 }).catch(() => {}); check(await page.locator('.ag-dis .s-card, .ag-dis .s-fold-body:visible').count() > 0, `${label} has content`); check(!/&[gl]t;/.test(await page.locator('.ag-dis').innerText()), `${label}: no signs of the computer in the text`); await picture(label); await inspect(label) }
await go(`${ALL}/pre-evaluations`); await page.locator('.s-tabs a').nth(1).click(); check(await page.locator('.s-tabs a').nth(1).getAttribute('aria-current') === 'true', 'the tabs of the pre-evaluations change')
await go(`${ALL}/pre-evaluations?section=1.5&tab=1.5`); check(await page.locator('.ag-dis .s-card').count() > 0, 'a mistyped address still shows the page')
await go(`${ALL}/treatment-plan`); await page.getByRole('button', { name: 'Table View' }).click(); await page.locator('dialog[open]').getByRole('link').first().click(); await page.locator('.chips').getByRole('link', { name: 'Treatment Plan' }).click(); await page.locator('a.plan').first().waitFor(); check(await page.locator('dialog[open]').count() === 0, 'the table window stays closed after going to a plan and back')
await go(`${ALL}/radiotherapy-details`); await page.locator('.s-fold button').nth(2).click(); check(await page.locator('.s-fold-body:visible').count() === 1, 'the accordion opens one part'); check(await page.locator('.disease-steps').count() === 0, 'radiotherapy stands without the five steps, as in ARIA')
await go(`${ALL}/treatment-plan`); await page.getByRole('button', { name: 'Stratum-Resource Definition' }).click(); check(await page.getByText('Advanced (intensive) supportive care').isVisible(), 'the resources of each stratum can be read'); await picture('strata'); await inspect('strata'); await page.getByRole('button', { name: 'OK' }).click()
await go('/review?q=30'); await page.waitForTimeout(500); check(await page.getByRole('heading', { name: /listed again/ }).first().isVisible(), 'the note leads to its question'); await go('/review?q=26'); await page.waitForTimeout(700); check(await page.locator('#q-infant-no-dose').evaluate((e) => Math.abs(e.getBoundingClientRect().top) < 300), 'an answered question asked for is on the screen'); await go('/review?q=30'); await page.waitForTimeout(700); await picture('review'); await inspect('questions')
// On paper nothing can be scrolled: every column of a treatment order must be on the sheet, with the warning
await page.setViewportSize({ width: 700, height: 1000 })
await go(`${ALL}/treatment-plan/ALL-A-COG-T1/4`)
for (const [label, value] of [['Height (cm)', '120'], ['Weight (kg)', '30'], ['Years', '5']]) await page.getByLabel(label, { exact: true }).fill(value)
await page.emulateMedia({ media: 'print' })
const cut = await page.evaluate(() => [...document.querySelectorAll('.doses th, .doses td, .calendar th, .calendar td')].filter((c) => c.getBoundingClientRect().right > 701 || c.scrollWidth > c.clientWidth + 1).map((c) => c.innerText))
check(!cut.length, `paper: every column of the order and the calendar is on the sheet ${cut.slice(0, 5).join(' | ')}`)
const paper = await page.locator('body').innerText()
check(['Not for clinical use', 'Height 120 cm', 'Start: 25-50 mg once daily', '75 mg once daily'].every((x) => paper.includes(x)), 'paper: warning, measurements, start and goal of mercaptopurine')
await picture('paper')
await page.emulateMedia({ media: 'screen' })
await page.setViewportSize({ width: 390, height: 844 })
for (const path of [`${ALL}/treatment-plan`, `${ALL}/treatment-plan/ALL-C-COG-B2`, `${ALL}/treatment-plan/ALL-C-COG-B2/1`, `${ALL}/staging-risk`, '/review']) { await go(path); const wide = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth); check(wide <= 0, `phone: ${path} is not wider than the screen (${wide})`); await picture(`phone${path.replace(/\W+/g, '-')}`) }
check(![...outside].some((h) => !['api.github.com'].includes(h)), `nothing is sent elsewhere: ${[...outside]}`)
await browser.close(); await server.close()
console.log(wrong.length ? `\n${wrong.length} faults\n- ${[...new Set(wrong)].join('\n- ')}` : '\nAll steps passed')
process.exit(wrong.length ? 1 : 0)
