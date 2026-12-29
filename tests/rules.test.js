import { readdirSync, readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'

/* The parts of RULES.md that can be read from the code. Fixed: see RULES.md, "How to override a rule". */
const look = JSON.parse(readFileSync('.github/aria-look.json', 'utf8'))
const files = (dir) => readdirSync(dir, { recursive: true }).filter((f) => /\.(vue|css|js)$/.test(f)).map((f) => [`${dir}/${f}`, readFileSync(`${dir}/${f}`, 'utf8')])
const mod = files('src/disease')
const code = mod.filter(([f]) => !f.endsWith('.css')).map(([f, text]) => [f, text.replace(/\/\*[\s\S]*?\*\/|^\s*\/\/.*$/gm, '')])
const found = (list, pattern) => list.flatMap(([f, text]) => [...text.matchAll(pattern)].map((m) => `${m[0]} in ${f}`))

describe('fixed rules', () => {
  test('R4: only the colors of the ARIA Guide', () => {
    const long = (c) => (c.length <= 5 ? `#${[...c.slice(1)].map((x) => x + x).join('')}` : c).toLowerCase()
    const allowed = new Set([...look.colors.aria, ...look.colors.shades].map(long))
    const styles = [...mod, ...files('src/host')].filter(([f]) => /\.(vue|css)$/.test(f)).map(([f, text]) => [f, text.replace(/href="[^"]*"|url\([^)]*\)/g, '')])
    expect(found(styles, /#[0-9a-fA-F]{3,8}\b/g).filter((x) => !allowed.has(long(x.split(' in ')[0])))).toEqual([])
    expect(found(mod, /font-family:(?!\s*inherit)[^;}]+/g)).toEqual([])
  })
  test('R7: the module sends nothing, stores nothing and inserts no raw HTML', () => {
    expect(found(code, /\bfetch\(|XMLHttpRequest|sendBeacon|WebSocket|EventSource|\baxios\b/g)).toEqual([])
    expect(found(code, /\blocalStorage\b|\bsessionStorage\b|indexedDB|document\.cookie|\bcaches\./g)).toEqual([])
    expect(found(code, /v-html|innerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function/g)).toEqual([])
  })
  test('the module stays separate from the stand-in site and names no disease', () => {
    expect(found(code, /from ['"][^'"]*\/host\/[^'"]*['"]/g)).toEqual([])
    expect(found(code, /ALL-[A-E]-|ALL_[A-Z]|ALLCNS|lymphoblastic|\b(?:COG|BFM)\b/g)).toEqual([])
  })
  test('R3: nothing is called reviewed without a record', () => {
    // [].every() is true, so the list must also hold at least one review
    const recorded = (d) => !d.reviewed || (Array.isArray(d.reviews) && d.reviews.length > 0 && d.reviews.every((r) => r.by && r.role && r.date && r.kept))
    for (const code of readdirSync('content')) {
      const d = JSON.parse(readFileSync(`content/${code}/disease.json`, 'utf8'))
      expect(recorded(d), `content/${code}/disease.json`).toBe(true)
    }
    const whole = { by: 'Made-up name', role: 'Made-up role', date: '2000-01-01', kept: 'made-up record' }
    expect(recorded({ reviewed: true })).toBe(false)
    expect(recorded({ reviewed: true, reviews: [] })).toBe(false)
    for (const field of Object.keys(whole)) expect(recorded({ reviewed: true, reviews: [whole, { ...whole, [field]: undefined }] })).toBe(false)
    expect(recorded({ reviewed: true, reviews: [whole] })).toBe(true)
    expect(recorded({ reviewed: false })).toBe(true)
  })
})
