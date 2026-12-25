/* Links from a plan or a course to other parts of ARIA, by drug and phase. The list is in disease.json. */
export function relatedTo(disease, courses) {
  const given = courses.filter(Boolean)
  const { drugs = {}, phases = {}, always = [] } = disease.related || {}
  const links = [
    ...given.flatMap((c) => phases[c.phase?.replace(/ \(IA\)$/, '')] || []),
    ...given.flatMap((c) => c.rows.flatMap((r) => (drugs[r.drug] || []).filter((l) => !l.phase || l.phase === c.phase))),
    ...(given.length ? always : [])
  ]
  return links.filter((l, n) => links.findIndex((x) => x.item === l.item) === n)
}
