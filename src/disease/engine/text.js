/* ARIA's text marks (^sup^, ~sub~, **bold**, *italic*, *[link](CODE)*) as pieces that Vue can show without HTML. */
const MARK = /\*?\[([^\]]*)\]\(([^)]*)\)\*?|\*\*(.+?)\*\*|\^([^^\n]+)\^|~([^~\s]+)~|\*([^*\n]+)\*/g

export function pieces(text) {
  const out = []
  let at = 0
  const source = String(text ?? '')
  // Marks inside bold or italic words ("**5 g/m^2^**") are read too: they keep the outer one in `outer`
  const within = (words, tag) => pieces(words).map((p) => (p.tag || p.link !== undefined ? { ...p, outer: tag } : { ...p, tag }))
  for (const m of source.matchAll(MARK)) {
    if (m.index > at) out.push({ text: source.slice(at, m.index) })
    if (m[2] !== undefined) out.push({ text: m[1] || `(${m[2]}: link on the guideline's page)`, link: m[2] })
    else if (m[3]) out.push(...within(m[3], 'strong'))
    else if (m[4]) out.push({ text: m[4], tag: 'sup' })
    else if (m[5]) out.push({ text: m[5], tag: 'sub' })
    else out.push(...within(m[6], 'em'))
    at = m.index + m[0].length
  }
  if (at < source.length) out.push({ text: source.slice(at) })
  return out
}

/** "mg/m2" typed without marks is shown as mg/m². ARIA writes a leading > as &gt; because it inserts HTML; here it is a plain sign. */
export const units = (text) => String(text ?? '').replace(/&gt;/g, '>').replace(/&lt;/g, '<').replace(/\/m2\b/g, '/m²').replace(/\bm2\b/g, 'm²')
