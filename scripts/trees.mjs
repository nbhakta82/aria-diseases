// Writes each decision tree as an SVG file of its own, built as ARIA's trees are: every plan box is a group with the plan
// ID, and the word "TCS" carries data-modal. The same drawing as on the page. node scripts/trees.mjs
import { mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { readDisease } from '../src/disease/engine/documents.js'
import { drawTree, layoutTree, rowsOf, treeFor, treeParts } from '../src/disease/engine/tree.js'

const read = (f) => JSON.parse(readFileSync(f, 'utf8'))
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
const write = (n) => (typeof n === 'object' ? `<${n.tag}${Object.entries(n.attrs).map(([k, v]) => ` ${k}="${esc(v)}"`).join('')}>${n.children.map(write).join('')}</${n.tag}>` : esc(n))

/** { file name: SVG } for every stratum, backbone and choice made before the tree. */
export function treeFiles(code) {
  const dir = `content/${code}`
  const disease = read(`${dir}/disease.json`)
  const data = readDisease(disease, Object.fromEntries(readdirSync(dir).filter((f) => f.startsWith(`${code}_`)).map((f) => [f.replace('.json', ''), read(`${dir}/${f}`)])))
  const choices = disease.filters.reduce((all, f) => all.flatMap((c) => f.options.map((o, n) => ({ values: { ...c.values, [f.field]: o.value }, names: n ? [...c.names, o.value.toLowerCase()] : c.names }))), [{ values: {}, names: [] }])
  const files = {}
  for (const stratum of disease.strata) {
    for (const backbone of disease.subtypes.filter((s) => s.strata.includes(stratum))) {
      for (const { values, names } of choices) {
        const rows = rowsOf(data, stratum, backbone.code, values)
        if (!rows.length) continue
        const parts = treeParts(rows, disease.tree)
        for (const part of parts) {
          const drawing = drawTree(layoutTree(part, disease.tree.columns, { root: treeFor(part, disease.tree).root }), {
            label: `${disease.name}: decision tree, Stratum ${stratum}${disease.subtypes.length > 1 ? `, ${backbone.name} backbone` : ''}${parts.length > 1 ? `, guideline table ${part[0].table}` : ''}`,
            plan: (row) => ({ tag: 'g', attrs: { id: row.plan, 'data-name': row.plan, style: 'cursor:pointer' } }),
            define: { 'data-modal': `${code}-tcs-modal`, style: 'cursor:pointer' }
          })
          files[`${[code, stratum, backbone.code, ...names, ...(parts.length > 1 ? [`table${part[0].table}`] : [])].join('-')}.svg`] = `${write(drawing)}\n`
        }
      }
    }
  }
  return files
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  for (const code of readdirSync('content')) {
    const dir = `content/${code}/trees`
    rmSync(dir, { recursive: true, force: true })
    mkdirSync(dir)
    const files = treeFiles(code)
    for (const [name, svg] of Object.entries(files)) writeFileSync(`${dir}/${name}`, svg)
    console.log(`${code}: ${Object.keys(files).length} trees -> ${dir}/`)
  }
}
