/* Pre-evaluations, surgery, radiotherapy and card details: ARIA's nested records -> a flat list of paragraphs, lists and tables. */
const real = (title) => { const t = String(title ?? '').trim(); return t && Number.isNaN(Number(t)) ? t : '' } // "1" is ARIA's sign for "no title"
const kind = (x) => String(x ?? '').trim().toLowerCase()
const columns = (r, stem) => Object.keys(r).filter((k) => new RegExp(`^${stem}\\d+$`).test(k)).sort((a, b) => parseInt(a.replace(/\D/g, ''), 10) - parseInt(b.replace(/\D/g, ''), 10)).map((k) => String(r[k] ?? '').trim())

export function tableOf(rows, stem = 'tableCol') {
  const table = { type: 'table', title: real(rows.find((r) => r.tableTitle)?.tableTitle), head: [], rows: [], notes: [] }
  for (const r of rows) {
    const code = kind(r.displayCode), cells = columns(r, stem)
    if (/^table ?header/.test(code) && !table.head.length) table.head = cells
    else if (/footnote/.test(code)) table.notes.push(cells.filter(Boolean).join(' '))
    else if (/sub-?header|merge/.test(code)) table.rows.push({ band: cells.filter(Boolean).join(' ') })
    else table.rows.push({ cells })
  }
  const width = Math.max(table.head.length, ...table.rows.map((r) => r.cells?.length || 0))
  for (const r of table.rows) if (r.cells) while (r.cells.length < width) r.cells.push('')
  return table
}

/** The survival groups with their cut-offs in one line, from the table that explains them. -> { title, text } or null */
export function survivalCutoffs(popup) {
  if (!popup?.RenderDetails) return null
  const table = tableOf(popup.RenderDetails)
  const rows = table.rows.filter((r) => r.cells?.[0] && r.cells.slice(1).some(Boolean))
  return rows.length ? { title: table.head.slice(1).filter(Boolean).join(', ') || popup.tableTitle, text: rows.map((r) => `${r.cells[0]}: ${r.cells.slice(1).filter(Boolean).join(', ')}`).join(' · ') } : null
}

/** items: [{ displayType, description, bulletHierarchy, table }] */
export function blocksOf(items) {
  const out = []
  for (const i of items) {
    const type = kind(i.displayType)
    if (i.header) out.push({ type: 'h', text: i.header })
    if (i.table?.length) { out.push(tableOf(i.table, i.stem)); continue }
    if (!i.description) continue
    if (/^bullet|^orderedlist/.test(type)) {
      const list = /^ordered/.test(type) ? 'ol' : 'ul'
      const last = out.at(-1)
      const item = { text: i.description, level: Number(i.bulletHierarchy) || 1 }
      if (last?.type === list) last.items.push(item)
      else out.push({ type: list, items: [item] })
    } else out.push({ type: /footnote/.test(type) ? 'note' : 'p', text: i.description, attachment: i.attachment })
  }
  return out
}

export function preEvaluationPages(doc) {
  const types = new Map()
  for (const e of doc?.preEvaluation || []) {
    const type = String(e.evaluationType).trim()
    const items = (e.evalSections || []).flatMap((s) => [
      { header: real(s.section) }, ...(s.evalDescriptions || []).flatMap((d) => [{ header: real(d.subSection) }, ...(d.subSectionDetails || []).map((x) => ({ displayType: x.displayType, description: x.Description, bulletHierarchy: x.bulletHierarchy, table: x.tableDetail }))])
    ])
    if (!types.has(type)) types.set(type, [])
    types.get(type).push({ title: real(e.evaluationSubType), blocks: blocksOf(items) })
  }
  return [...types].map(([title, parts]) => ({ title, parts })).sort((a, b) => (b.title === 'Recommended Tests') - (a.title === 'Recommended Tests') || b.title.localeCompare(a.title)) // ARIA's order: Z to A, and the page opens on the tests
}

const inner = (x) => { const d = x.details || x; return Array.isArray(d) ? d : [d] }
export function radiotherapyPages(doc) {
  return (doc?.radioTherapy || []).map((s) => ({
    title: real(s.section) || 'Radiotherapy',
    blocks: blocksOf((s.radioTherapyDetails || []).flatMap((d) => [{ header: real(d.subSection) }, ...(d.subSectionDetails || []).flatMap((x) => [
      ...inner(x).map((y) => ({ displayType: y.displayType, description: y.description, header: real(y.descriptionHeader), bulletHierarchy: y.bulletHierarchy, attachment: y.attachmentPath })), ...(x.tableDetails?.length ? [{ table: x.tableDetails }] : [])])]))
  }))
}
export function surgeryPages(doc) {
  return (doc?.diseaseSurgery || []).map((s) => ({
    title: real(s.section) || 'Surgery',
    blocks: blocksOf((s.diseaseSurgeryDetails || []).flatMap((d) => [{ header: real(d.subSection) }, ...(d.subSectionDetails || []).flatMap((x) => (x.subSectionDisplayDetails || []).flatMap((y) => inner(y).map((z) => ({ displayType: x.displayType, description: z.description, header: real(z.descriptionHeader), bulletHierarchy: z.bulletHierarchy }))))]))
  }))
}
export function detailBlocks(detail) {
  return blocksOf((detail?.cardViewSection || []).flatMap((s) => [{ header: real(s.section) }, ...(s.cardViewSubSection || []).flatMap((d) => [{ header: d.subSection === s.section ? '' : real(d.subSection) }, ...(d.cardViewSubSectionDtl || []).map((x) => ({ ...x, table: x.CardViewExtension, stem: 'col' }))])]))
}
