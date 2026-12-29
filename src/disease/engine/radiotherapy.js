/* An alternative regimen can plan another radiotherapy than the principal one. Its radiotherapy card must say so. */
const WORDS = /radio[- ]?therapy|irradiat|radiation/i
const SHORT = /\b(RT|CSI|XRT)\b/
const mentions = (text) => WORDS.test(text) || SHORT.test(text)
const isCard = (c) => /radiotherapy|radiation/i.test(c.title)

/** The radiotherapy cards on the screen when a regimen is chosen: its own, if it has one. */
export function radiotherapyShown(plan, card, chosen) {
  return !(isCard(card) && !card.regimen && chosen && plan.cards.some((c) => isCard(c) && c.regimen === chosen))
}

export function radiotherapyGaps(data) {
  const out = []
  for (const plan of data.plans.values()) {
    const cards = plan.cards.filter(isCard)
    const planned = plan.courses.map((id) => data.courses.get(id)).some((c) => /radiotherapy/i.test(c?.phase || '') || c?.rows.some((r) => r.drug === 'crt' && !r.omit))
    if (planned && !cards.length) out.push(`${plan.id}: a course has radiotherapy, but the plan has no radiotherapy card`)
    for (const regimen of plan.alternatives) {
      const words = plan.cards.filter((c) => c.regimen === regimen && c.courses.length).map((c) => `${c.title} ${c.cardDescription}`)
      plan.courses.forEach((id, n) => {
        if (plan.regimens[n] !== regimen) return
        const course = data.courses.get(id)
        words.push(course?.name, course?.phase, plan.courseFacts[n].label, plan.courseFacts[n].criteria, ...(course?.notes || []).map((x) => x.text))
      })
      if (words.some((w) => mentions(String(w || ''))) && !cards.some((c) => c.regimen === regimen || [c.alsoFor].flat().includes(regimen))) out.push(`${plan.id}: ${regimen} speaks of radiotherapy, but no radiotherapy card says what it is for this regimen`)
    }
  }
  return out
}
