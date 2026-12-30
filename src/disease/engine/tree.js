/*
 * The decision tree, drawn from the rows of *_TREATMENT_STRATUM with the measures of ARIA's own trees (read from
 * ARIA 6.3.0): 1097 units wide, rounded boxes 42 high, 1 px lines that divide halfway between two columns, a grey band
 * of titles and the legend of the survival groups. The page and the SVG files of content/ are this same drawing.
 */
const WIDTH = 1097
const ROW = 54
const BOX = 42
const PLAN = 142
const ROOT = 112
const FIRST = 100 // height of the first row
const EDGE = 9
const CHAR = 8.8 // about the width of one letter of the 15 unit bold type

export const TCS = { G: ['Good', '#6a9c46'], F: ['Favorable', '#e6b026'], M: ['Moderate', '#d26e37'], P: ['Poor', '#c10f3a'] }
const NONE = ['Not assigned', '#e5e5e5']
const LINE = '#939598'
const FONT = "'StJudeSans-Bold', 'St Jude Sans', 'Open Sans', sans-serif"

/** Long words of a box go on two or three lines. */
export function wrap(text, most = 11) {
  const lines = ['']
  for (const word of String(text).split(' ')) {
    const last = lines.at(-1)
    if (last && `${last} ${word}`.length > most) lines.push(word)
    else lines[lines.length - 1] = last ? `${last} ${word}` : word
  }
  return lines
}

// A word that turns a finding round; pipeline/cycle_build.py has the same list
const NEGATION = /\b(no|not|non|without|none|neither|nor|never|absent|absence|cannot)\b|\bnon-?[a-z]|\bun-?(?:favou?rable|differentiated|resect|amplif)|\bincomplete/i
export const negates = (text) => NEGATION.test(String(text || ''))

/** The words of a column for a row. A shortened label (`words` of the column, or a marker whose full words stand in `histology`)
 * that carries or drops a negation could be read the wrong way round: then the guideline's own words stand. */
export function labelOf(column, row) {
  const value = String(row[column.field] || '')
  if (!value) return ''
  const full = String((column.field === 'marker' && row.histology) || value)
  const label = column.words?.[value] || value
  return label.length < full.length && (negates(label) || negates(full)) ? full : label
}

/** columns: [{ field, label, words, wide }]. wide: letters in a line of a box, 11 if not given. A column nobody uses is left out; an empty value lets the line run through. */
/** One tree for the rows, or, when the disease asks for it (tree.byTable), one tree for each table of the guideline: two tables of patients have columns of their own and do not fit one drawing. */
export function treeParts(rows, tree) {
  if (!tree.byTable) return [rows]
  const tables = [...new Set(rows.map((r) => r.table))]
  return tables.length > 1 ? tables.map((t) => rows.filter((r) => r.table === t)) : [rows]
}

/** The tree of one part: the diagnosis box says what the guideline's table is for, where the disease has a word for each table (tree.rootByTable) */
export function treeFor(part, tree) {
  return { ...tree, root: tree.rootByTable?.[part[0]?.table] || tree.root }
}

export function layoutTree(rows, columns, { root = '' } = {}) {
  const used = columns.filter((c) => rows.some((r) => r[c.field]))
  const cut = (c, row) => wrap(labelOf(c, row), c.wide)
  const widths = used.map((c) => Math.max(70, Math.round(Math.max(...rows.flatMap((r) => (r[c.field] ? cut(c, r).map((l) => l.length) : [0]))) * CHAR) + 24))
  // A column is at least as wide as its title; the box stands in its middle
  const slots = used.map((c, i) => Math.max(widths[i], Math.round(c.label.length * 7.8)))
  const rootRight = root ? EDGE + ROOT : EDGE
  const planLeft = WIDTH - EDGE - PLAN
  const gap = (planLeft - rootRight - slots.reduce((a, b) => a + b, 0)) / (used.length + 1)
  const left = widths.map((w, i) => rootRight + gap * (i + 1) + slots.slice(0, i).reduce((a, b) => a + b, 0) + (slots[i] - w) / 2)
  // Lines divide halfway between the boxes of two columns, as in ARIA. The first one divides on a line through the middle of the diagnosis box
  const fork = (level) => ((level ? left[level - 1] + widths[level - 1] : rootRight) + (level < used.length ? left[level] : planLeft)) / 2
  const same = (level, i, j) => labelOf(used[level], rows[i]).toLowerCase() === labelOf(used[level], rows[j]).toLowerCase()
  const groups = (from, to, level) => {
    const parts = []
    for (let i = from; i < to;) {
      let j = i + 1
      while (j < to && same(level, j, i)) j++
      parts.push([i, j])
      i = j
    }
    return parts
  }
  // A box of more than three lines needs room: the rows it stands beside grow
  const tall = (lines) => (lines > 3 ? lines * 13 + 10 : BOX)
  const heights = rows.map(() => ROW)
  const spread = (from, to, level) => {
    if (level === used.length) return
    for (const [a, b] of groups(from, to, level)) {
      spread(a, b, level + 1)
      if (!rows[a][used[level].field]) continue
      const more = tall(cut(used[level], rows[a]).length) + (ROW - BOX) - heights.slice(a, b).reduce((x, y) => x + y, 0)
      if (more > 0) for (let i = a; i < b; i++) heights[i] += more / (b - a)
    }
  }
  spread(0, rows.length, 0)
  const top = heights.map((_, i) => FIRST - ROW / 2 + heights.slice(0, i).reduce((a, b) => a + b, 0))
  const y = heights.map((h, i) => top[i] + h / 2)
  const nodes = [], lines = []
  const round = (v) => Math.round(v * 2) / 2
  const line = (x1, y1, x2, y2) => lines.push([[round(x1), round(y1)], [round(x2), round(y2)]])

  /** Draws the branches of rows[from..to) from this column on, and returns the height at which they are entered. */
  function branch(from, to, level, startX) {
    if (level === used.length) {
      const middle = (y[from] + y[to - 1]) / 2
      if (to - from > 1) {
        const joint = fork(level)
        line(startX, middle, joint, middle)
        line(joint, y[from], joint, y[to - 1])
        for (let i = from; i < to; i++) line(joint, y[i], planLeft, y[i])
      } else line(startX, middle, planLeft, middle)
      return middle
    }
    const { field } = used[level]
    const parts = groups(from, to, level)
    // Nothing to choose in this column: the line runs straight through it
    if (parts.length === 1 && !rows[from][field]) return branch(from, to, level + 1, startX)
    const spine = root && level === 0
    const joint = spine ? EDGE + ROOT / 2 : fork(level)
    const entry = parts.map(([a, b]) => {
      const text = rows[a][field] || ''
      if (!text) return { h: branch(a, b, level + 1, joint), x: joint }
      let h = branch(a, b, level + 1, left[level] + widths[level])
      const label = cut(used[level], rows[a])
      const high = tall(label.length)
      if (high > BOX) h = Math.min(Math.max(h, top[a] + (ROW - BOX) / 2 + high / 2), top[b - 1] + heights[b - 1] - (ROW - BOX) / 2 - high / 2)
      nodes.push({ x: round(left[level]), y: round(h - high / 2), w: widths[level], h: high, lines: label })
      return { h, x: left[level] }
    })
    const middle = (entry[0].h + entry.at(-1).h) / 2
    if (entry.length === 1) line(startX, middle, entry[0].x, middle)
    else {
      if (!spine) line(startX, middle, joint, middle)
      line(joint, entry[0].h, joint, entry.at(-1).h)
      for (const e of entry) if (e.x > joint) line(joint, e.h, e.x, e.h)
    }
    return middle
  }
  const middle = rows.length ? branch(0, rows.length, 0, rootRight) : 0 // the box of the diagnosis stands in the middle of its branches
  if (root && rows.length) nodes.unshift({ x: EDGE, y: round(middle - 29), w: ROOT, h: 58, lines: wrap(root, 10), root: true })
  const bottom = (y.at(-1) ?? FIRST - ROW) + BOX / 2
  return {
    width: WIDTH, height: bottom + 62, legend: bottom + 14, nodes, lines,
    heads: [...used.map((c, i) => ({ x: round(left[i] + widths[i] / 2), text: c.label })), { x: WIDTH - EDGE - PLAN / 2, text: 'Treatment Plan' }],
    plans: rows.map((r, i) => ({ x: planLeft, y: y[i] - BOX / 2, w: PLAN, h: BOX, row: r }))
  }
}

/** The branches of one tree: a stratum, a backbone and the choices made before the tree. */
export const rowsOf = (data, stratum, backbone, choices = {}) => data.branches.filter((b) => b.stratumCode === stratum && b.backbone === backbone && Object.entries(choices).every(([field, value]) => b[field] === value))

/** One sentence for screen readers and for the table: what leads to this plan. In the guideline's own words where a label was not safe (labelOf). */
export const pathOf = (row, columns) => columns.filter((c) => row[c.field]).map((c) => `${c.label}: ${labelOf(c, row) === (c.words?.[row[c.field]] || String(row[c.field])) ? row[c.field] : labelOf(c, row)}`).join(', ')

const el = (tag, attrs, ...children) => ({ tag, attrs, children: children.flat().filter((c) => c !== null && c !== false && c !== undefined) })
const text = (x, y, content, more = {}) => el('text', { x, y, 'font-family': FONT, 'font-size': 15, 'font-weight': 700, 'text-anchor': 'middle', fill: '#000000', ...more }, content)

/** Lines of a box, centred on its middle. */
function inBox(n) {
  const small = n.lines.length > 2
  const step = small ? 13 : 17
  const first = n.y + n.h / 2 + (small ? 4 : 5) - ((n.lines.length - 1) * step) / 2
  return text(n.x + n.w / 2, first, n.lines.map((l, k) => el('tspan', { x: n.x + n.w / 2, y: first + k * step }, l)), small ? { 'font-size': 12 } : {})
}

/**
 * The drawing as elements: { tag, attrs, children }. `plan(row)` gives the element around a plan box (a link on the page,
 * a group with the plan ID in the files, as ARIA has it), `define` the attributes of the word "TCS", which explains itself.
 */
export function drawTree(layout, { label, plan = (row) => ({ tag: 'g', attrs: { id: row.plan } }), define = null, says = (row) => row.plan }) {
  let at = 52
  // ARIA calls the grey group "Unknown"; for infants the guideline gives no group at all
  const none = [layout.plans.some((p) => !TCS[p.row.TCS]) ? NONE[0] : 'Unknown', NONE[1]]
  const keys = [...Object.values(TCS), none].map(([name, color]) => {
    const x = at
    at += 54 + name.length * 7.5
    return el('g', {}, el('rect', { x, y: layout.legend + 14, width: 19, height: 19, fill: color, stroke: LINE }), text(x + 27, layout.legend + 28, name, { 'font-size': 12, 'text-anchor': 'start' }))
  })
  return el('svg', { xmlns: 'http://www.w3.org/2000/svg', viewBox: `0 0 ${layout.width} ${layout.height}`, role: 'group', 'aria-label': label },
    el('rect', { x: EDGE, y: 11, width: layout.width - 2 * EDGE, height: 45, fill: '#e6e6e6' }),
    layout.heads.map((h) => text(h.x, 39, h.text)),
    layout.lines.map(([[x1, y1], [x2, y2]]) => el('line', { x1, y1, x2, y2, stroke: LINE, 'stroke-width': 1 })),
    layout.nodes.map((n) => el('g', { 'aria-hidden': 'true' }, el('rect', { x: n.x, y: n.y, width: n.w, height: n.h, rx: 10, fill: n.root ? '#f2e0b3' : '#ffffff', stroke: LINE }), inBox(n))),
    layout.plans.map((p) => {
      const around = plan(p.row)
      return el(around.tag, around.attrs, el('title', {}, says(p.row)),
        el('rect', { x: p.x, y: p.y, width: p.w, height: p.h, rx: 10, fill: (TCS[p.row.TCS] || NONE)[1], stroke: p.row.pointer ? '#495057' : LINE, ...(p.row.pointer ? { 'stroke-dasharray': '5 4' } : {}) }),
        text(p.x + p.w / 2, p.y + p.h / 2 + 5, p.row.plan, { fill: TCS[p.row.TCS] ? '#ffffff' : '#000000' }))
    }),
    el('line', { x1: EDGE, y1: layout.legend, x2: layout.width - EDGE, y2: layout.legend, stroke: LINE, 'stroke-width': 1 }),
    text(EDGE + 1, layout.legend + 28, 'TCS:', { 'font-size': 12, 'text-anchor': 'start', ...(define ? { ...define, fill: '#4871b7', 'text-decoration': 'underline' } : {}) }),
    keys)
}
