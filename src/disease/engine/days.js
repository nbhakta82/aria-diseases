/* The calendar of a course. */
export function parseDays(text) {
  const words = String(text || '').trim()
  if (!/^\d+(\s*-\s*\d+)?(\s*,\s*\d+(\s*-\s*\d+)?)*$/.test(words)) return []
  return words.split(',').flatMap((part) => {
    const [a, b] = part.split('-').map((x) => parseInt(x, 10))
    return b >= a ? Array.from({ length: b - a + 1 }, (_, i) => a + i) : [a]
  })
}

/** -> { days: [first..last], lines: [{ row, on: Set, words }] }. To the end of the course, not only to its last drug. A drug that is not given
 * in this plan has no line. Lines without numbered days keep their words. */
export function calendarOf(course, length = parseInt(course.length, 10)) {
  const lines = course.rows.filter((r) => r.drug !== 'crt' && !r.omit).map((row) => {
    const on = new Set(/ or /.test(row.days) ? [] : row.dayList?.length ? row.dayList : parseDays(row.days)) // "0 or 1" is a choice, not a day
    return { row, on, words: on.size ? '' : row.days }
  })
  const all = lines.flatMap((l) => [...l.on])
  if (!all.length) return { days: [], lines }
  const first = Math.min(1, ...all)
  const last = Math.max(length || 0, ...all)
  return { days: Array.from({ length: last - first + 1 }, (_, i) => first + i), lines }
}
// a line
