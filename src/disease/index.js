/*
 * The disease pages as a module for ARIA. It adds routes and changes nothing else.
 *   createDiseasePages({ load, stratum, onDisease, links, review })
 * load(code)      the documents of a disease; default: the files of content/. In ARIA: its document store.
 * stratum(code)   the stratum of the user's hospital ('A'...), or null.
 * onDisease({ code, name, slug })  called when a page opens, so that ARIA's header follows.
 * links           { care(item), library(item), survivorship(slug, plan) } -> an address, or null to leave the link out.
 * review(number)  the address of a question for experts; leave out in production.
 */
import './styles/disease.css'
import { DISEASES, loadDocuments } from './content.js'
import { readDisease } from './engine/documents.js'

export const PAGES = Symbol('aria-disease-pages')
export { DISEASES }

export function createDiseasePages(options = {}) {
  const kept = new Map()
  const load = options.load || loadDocuments
  const bySlug = Object.fromEntries(DISEASES.map((d) => [d.slug, d]))
  const context = {
    options: { stratum: () => null, onDisease: () => {}, links: {}, ...options },
    bySlug,
    read(slug) {
      const disease = bySlug[slug]
      if (!disease) return Promise.reject(new Error(`Unknown disease: ${slug}`))
      if (!kept.has(slug)) kept.set(slug, Promise.resolve().then(() => load(disease.code)).then((docs) => { const read = readDisease(disease, docs); if (!read.plans.size) throw new Error(`No plans in the documents of ${disease.code}`); return read }).catch((e) => { kept.delete(slug); throw e }))
      return kept.get(slug)
    }
  }
  const slugs = Object.keys(bySlug).join('|')
  const page = (path, name, step, view, title) => ({ path: `/:cancer(${slugs})/${path}`, name, component: () => import('./views/DiseasePage.vue'), props: { view }, meta: { host: 'disease', step, title, requiresAuth: true } })
  return {
    context,
    routes: [
      page('treatment-plan/:id?/:course?', 'disease-treatment', 'treatment', 'treatment', 'Treatment'),
      page('pre-evaluations', 'disease-pre-evaluations', 'pre-evaluations', 'pre-evaluations', 'Pre-evaluations'),
      page('staging-risk', 'disease-risk', 'staging-risk', 'risk', 'Staging/Risk'),
      page('surgery-details', 'disease-surgery', 'surgery', 'surgery', 'Surgery'),
      page('radiotherapy-details', 'disease-radiotherapy', 'radiotherapy', 'radiotherapy', 'Radiotherapy')
    ],
    install(app) { app.provide(PAGES, context) }
  }
}
