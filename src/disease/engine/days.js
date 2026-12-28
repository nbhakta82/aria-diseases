/* The calendar of a course. */
export function parseDays(text) {
  const words = String(text || '').trim()
  if (!/^\d+(\s*-\s*\d+)?(\s*,\s*\d+(\s*-\s*\d+)?)*$/.test(words)) return []
  return words.split(',').flatMap((part) => {
    const [a, b] = part.split('-').map((x) => parseInt(x, 10))
    return b >= a ? Array.from({ length: b - a + 1 }, (_, i) => a + i) : [a]
  })
}

const WORDS = ['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve']

const COUNT = `(${['two', 'three', 'four', 'five', 'six'].join('|')}|[2-9])`
const count = (word) => WORDS.indexOf(word.toLowerCase()) + 1 || Number(word)
// The ways an order says how often in a day, and the number each stands for
const IN_A_DAY = [
  [/\b(?:twice|two times|2 times|2 ×)\s+(?:a |per |each |every )?(?:day|daily)\b|\bb\.?i\.?d\b/gi, () => 2],
  [/\bthrice daily\b|\bt\.i\.d\b|\btid\b/gi, () => 3],
  [/\bq\.i\.d\b|\bqid\b/gi, () => 4],
  [new RegExp(`\\b${COUNT}\\s+times\\s+(?:a |per |each |every )?(?:day|daily)\\b`, 'gi'), (m) => count(m[1])],
  [/\bevery\s+(4|6|8|12)\s+(?:hours|hrs|h)\b/gi, (m) => 24 / Number(m[1])],
  [new RegExp(`\\b${COUNT}\\s+(?:equal(?:ly)?\\s+)?(?:divided\\s+)?(?:daily\\s+)?doses\\s+(?:a|per|each|every)\\s+day\\b|\\b(?:divided\\s+(?:in|into)|in)\\s+${COUNT}\\s+(?:equal\\s+)?(?:daily\\s+|divided\\s+)doses\\b|\\bdivided\\s+(?:in|into)\\s+${COUNT}\\s+(?:equal\\s+)?doses\\b`, 'gi'), (m) => count(m[1] || m[2] || m[3])]
]

/** How many times a day a drug is given, for the calendar, which marks a day only once. -> words, or '' for once or less often.
 * `perDay`: what the calculated dose says, where the number depends on the dose (`divideAbove`). */
export function timesADay(row, perDay = null) {
  const say = (n) => (n > 1 ? `${n} times a day` : '')
  if (row.divideAbove) return perDay ? say(perDay) : `2 times a day if the day's dose is over ${row.divideAbove} ${row.dose?.unit || ''}`.trim()
  if (row.divide) return say(row.divide)
  const frequency = String(row.frequency || '')
  if (frequency) {
    if (/x 2$|^twice daily$/.test(frequency)) return say(2)
    const hours = frequency.match(/^every (\d+) hours$/)
    return hours ? say(Math.floor(24 / Number(hours[1]))) : ''
  }
  const text = [row.drugdose, ...(row.instructions || []), row.guidelineText].filter(Boolean).join(' ')
  const found = new Set(IN_A_DAY.flatMap(([pattern, read]) => [...text.matchAll(pattern)].map(read)).filter((n) => n > 1))
  return found.size > 1 ? 'more than once a day: see the dosage' : say([...found][0])
}

/** The number of doses that the order states for a drug, in words ("at least 6 doses"), or ''. */
export function statedDoses(row) {
  const text = [row.drugdose, ...(row.instructions || []), row.total, row.guidelineText].filter(Boolean).join(' ')
  const found = text.match(new RegExp(`(?:(a minimum of|minimum of|at least|up to|a maximum of|maximum of|at most)\\s+)?\\b(\\d+|${WORDS.join('|')})\\s+(?:total\\s+|more\\s+)?doses\\b`, 'i'))
  if (!found) return ''
  const limit = !found[1] ? '' : /min|least/i.test(found[1]) ? 'at least ' : 'at most '
  const number = WORDS.indexOf(found[2].toLowerCase()) + 1 || Number(found[2])
  return `${limit}${number} ${number === 1 ? 'dose' : 'doses'}`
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
