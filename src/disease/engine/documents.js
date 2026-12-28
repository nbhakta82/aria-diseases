/* Reads the documents of a disease in ARIA's own format. Works with and without the added fields, so it also reads the live diseases. */
const body = (doc) => (doc ? Object.values(doc).find(Array.isArray)?.[0] : null)
const list = (text) => { try { return JSON.parse(text || '[]').map((x) => String(x).trim()).filter(Boolean) } catch { return [] } }
const trim = (x) => String(x ?? '').trim()

/** [{ sub, rows }]: some diseases have the list at the top, others one list for each subtype. */
function groups(doc, key) {
  const d = body(doc)
  if (!d) return []
  return d.diseaseSubCodes ? d.diseaseSubCodes.map((s) => ({ sub: trim(s.diseaseSubCode), rows: s[key] || [] })) : [{ sub: 'NA', rows: d[key] || [] }]
}

export function readDisease(disease, docs) {
  const code = disease.code
  const doc = (name) => docs[`${code}_${name}`]
  const toBranches = (key) => groups(doc('TREATMENT_STRATUM'), key).flatMap(({ sub, rows }) => rows.map((r) => ({ ...r, backbone: sub, plan: trim(r.bundle), stratumCode: trim(r.stratum).slice(-1) })))
  const branches = toBranches('stratumTable')
  const retiredBranches = toBranches('retiredTable') // of plans that are no longer to be used: not in the tree
  const retiredPlans = body(doc('TREATMENT_BUNDLE_CARDS'))?.retiredPlans || {}
  const plans = new Map()
  for (const { sub, rows } of groups(doc('TREATMENT_BUNDLE_CARDS'), 'treatmentBundleCards')) {
    for (const r of rows) {
      const id = trim(r.bundle)
      const plan = plans.get(id) || { id, backbones: [], cards: [] }
      if (!plan.backbones.includes(sub)) plan.backbones.push(sub)
      if (plan.backbones[0] === sub) plan.cards.push({ ...r, code: trim(r.card), title: trim(r.cardType), courses: list(r.chemoCycles) })
      plans.set(id, plan)
    }
  }
  const planCourses = body(doc('TREATMENT_BUNDLE_CARDS'))?.planCourses || {}
  const planReviews = body(doc('TREATMENT_BUNDLE_CARDS'))?.planReviews || []
  for (const plan of plans.values()) {
    plan.reviewNotes = planReviews.filter((r) => r.plans.includes(plan.id))
    plan.retired = retiredPlans[plan.id] || null
    plan.branches = (plan.retired ? retiredBranches : branches).filter((b) => b.plan === plan.id && !b.pointer)
    plan.stratum = plan.branches[0]?.stratumCode
    plan.courses = plan.cards.flatMap((c) => c.courses)
    // Regimens are choices: a course is followed only by a course of the same regimen. Plans without regimens are one sequence
    plan.regimens = plan.cards.flatMap((c) => c.courses.map(() => c.regimen || ''))
    plan.alternatives = [...new Set(plan.cards.filter((c) => c.regimen && /^Altern/.test(c.title)).map((c) => c.regimen))]
    plan.ageLimits = plan.branches[0]?.ageLimits || null
    plan.guidelinePage = plan.cards[0]?.guidelinePage
  }
  const cyclesBody = body(doc('CHEMOTHERAPY_CYCLES'))
  const courses = new Map()
  for (const { sub, rows } of groups(doc('CHEMOTHERAPY_CYCLES'), 'chemoCycles')) {
    for (const r of rows) {
      const id = trim(r.cycle)
      const course = courses.get(id) || { id, name: r.cycleName || id, rows: [], backbones: [], ...(cyclesBody.courses?.[id] || {}) }
      // A list of courses can serve several backbones at once: "COG, BFM"
      for (const b of sub.split(',').map(trim)) if (b !== 'NA' && !course.backbones.includes(b)) course.backbones.push(b)
      course.rows.push(r)
      courses.set(id, course)
    }
  }
  for (const course of courses.values()) {
    course.criteria = course.rows.find((r) => r.criteriatoStart)?.criteriatoStart || ''
    course.length = course.rows.find((r) => r.cycleLength)?.cycleLength || ''
    course.evaluations = course.rows.map((r) => r.RecommendedEvaluation).filter(Boolean)
    course.comments = course.notes ? [] : course.rows.map((r) => r.additionalComment).filter(Boolean)
  }
  // When a course starts depends on the plan, and many plans share a course: these facts come from the plan where the document has them
  for (const plan of plans.values()) {
    const notes = (list) => (list || []).map((id) => ({ id, ...cyclesBody?.reviewPoints?.[id] }))
    plan.courseFacts = plan.courses.map((id, n) => {
      const own = planCourses[plan.id]?.[n]
      const course = courses.get(id)
      if (!own || own.id !== id) return { label: '', criteria: course?.criteria || '', footnoteTexts: [], reviewNotes: [], phaseDays: null }
      return { label: own.label || '', criteria: own.criteria || '', phaseDays: own.phaseDays || null, open: Boolean(own.open), ageCap: own.ageCap || null, notFor: own.notFor || null, mayBeSkipped: Boolean(own.mayBeSkipped), reviewNotes: notes(own.reviews), footnoteTexts: (own.footnotes || []).map((f) => cyclesBody.footnotes?.[f]).filter(Boolean) }
    })
  }
  const details = groups(doc('TREATMENT_CARDS_DETAIL'), 'cardViewDetails').flatMap(({ sub, rows }) => rows.map((r) => ({ ...r, sub, plans: trim(r.bundle).split(',').map(trim), code: trim(r.card) })))

  return {
    disease, branches, plans, courses,
    reviewLine: disease.reviewed ? '' : 'Not yet reviewed by a clinician on this page.',
    strata: [...new Set(branches.map((b) => b.stratumCode))],
    findPlan: (text) => plans.get(trim(text).toUpperCase()) || null,
    detail: (plan, card) => details.find((d) => d.code === card.code && d.plans.includes(plan.id)) || null,
    preEvaluations: body(doc('PREEVALUATIONS')),
    radiotherapy: body(doc('RADIOTHERAPY')),
    surgery: body(doc('DISEASE_SURGERY')),
    popups: body(doc('TREATMENT_POPUPS'))?.popupsData || [],
    resources: groups(doc('DISEASE_STRATA_RESOURCE_MAP'), 'stratumTable'),
    risk: docs[`${code}_RISK`] || null
  }
}

/** The plans for the same patient on another backbone: everything about the patient is equal, only the risk names differ. */
export function otherBackbone(data, plan) {
  const own = plan.branches[0]
  if (!own?.downSyndrome) return []
  const same = ['stratumCode', 'ageGroup', 'downSyndrome', 'subtype', 'blinatumomab']
  const found = data.branches.filter((b) => !b.pointer && !plan.backbones.includes(b.backbone) && b.plan !== plan.id && same.every((k) => b[k] === own[k]))
  return found.filter((b, i) => found.findIndex((x) => x.plan === b.plan) === i)
}
