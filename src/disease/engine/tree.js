/* The decision tree, drawn from the rows of *_TREATMENT_STRATUM. No picture is drawn by hand. */
const ROW = 50
const BOX = 36

/** columns: [{ field, label, words }]. A column nobody uses is left out; an empty value lets the line run through. */
export function layoutTree(rows, columns, { root = '', width = 860 } = {}) {
  const used = columns.filter((c) => rows.some((r) => r[c.field]))
  const rootWidth = root ? 104 : 0
  const planWidth = 132
  const space = (width - rootWidth - planWidth) / Math.max(used.length, 1)
  const centers = used.map((_, i) => rootWidth + space * (i + 0.5))
  const boxWidth = Math.min(space - 22, 124)
  const y = rows.map((_, i) => 44 + ROW * i + ROW / 2)
  const nodes = [], lines = []

  /** Draws the branches of rows[from..to) from this column on, and returns the height at which they are entered. */
  function branch(from, to, level, startX) {
    if (level === used.length) {
      for (let i = from; i < to; i++) lines.push([[startX, y[i]], [width - planWidth, y[i]]])
      return (y[from] + y[to - 1]) / 2
    }
    const field = used[level].field
    const parts = []
    for (let i = from; i < to;) {
      let j = i + 1
      while (j < to && (rows[j][field] || '') === (rows[i][field] || '')) j++
      parts.push([i, j])
      i = j
    }
    const x = centers[level]
    const entry = parts.map(([a, b]) => {
      const text = rows[a][field] || ''
      const h = branch(a, b, level + 1, text ? x + boxWidth / 2 : x)
      if (text) nodes.push({ x: x - boxWidth / 2, y: h - BOX / 2, w: boxWidth, h: BOX, text: used[level].words?.[text] || text })
      return { h, x: text ? x - boxWidth / 2 : x }
    })
    const joint = x - space / 2
    const middle = (entry[0].h + entry.at(-1).h) / 2
    lines.push([[startX, middle], [joint, middle]])
    if (entry.length > 1) lines.push([[joint, entry[0].h], [joint, entry.at(-1).h]])
    for (const e of entry) lines.push([[joint, e.h], [e.x, e.h]])
    return middle
  }
  const middle = rows.length ? branch(0, rows.length, 0, rootWidth) : 0
  if (root && rows.length) nodes.unshift({ x: 0, y: middle - 26, w: rootWidth, h: 52, text: root, root: true })
  return {
    width, height: 44 + ROW * rows.length + 8, nodes, lines,
    heads: [...used.map((c, i) => ({ x: centers[i], text: c.label })), { x: width - planWidth / 2, text: 'Treatment Plan' }],
    plans: rows.map((r, i) => ({ x: width - planWidth, y: y[i] - BOX / 2, w: planWidth, h: BOX, row: r }))
  }
}

/** One sentence for screen readers and for the table: what leads to this plan. */
export const pathOf = (row, columns) => columns.filter((c) => row[c.field]).map((c) => `${c.label}: ${row[c.field]}`).join(', ')
