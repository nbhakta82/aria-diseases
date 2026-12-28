// The home page and the question forms follow what the project holds: nothing here names a disease but the first one
const FIRST = 'ALL'

/** The cards of the home page for every disease after the first: what its documents and question form offer. */
export function moreGroups(diseases, forms) {
  return diseases.filter((d) => d.code !== FIRST).map((d) => {
    const at = `/${d.slug}`
    return {
      title: d.name,
      choices: [
        { to: `${at}/treatment-plan`, icon: 'fa-prescription-bottle-alt', title: 'Treatment', text: 'Choose hospital resources, follow the decision tree, and open a plan.' },
        { to: `${at}/pre-evaluations`, icon: 'fa-stethoscope', title: 'Pre-evaluations', text: 'Background information and recommended tests.' },
        { to: `${at}/staging-risk`, icon: 'fa-exclamation-triangle', title: 'Staging/Risk', text: 'The risk tables of the guideline.' },
        ...(forms[d.code] ? [{ to: `/review/${d.code}`, icon: 'fa-check-double', title: 'Questions for experts', text: 'Points where the guideline contradicts itself or leaves something open.' }] : [])
      ]
    }
  })
}

/** { './review-form.json': form, './review-form-XY.json': form } -> { ALL: form, XY: form } */
export const formsFrom = (files) => Object.fromEntries(Object.entries(files).map(([path, form]) => [path.match(/review-form(?:-(\w+))?\.json$/)?.[1] || FIRST, form]))
