// What the stand-in frame knows about the diseases of this project.
import { DISEASES } from '../disease/index.js'

export { DISEASES }
export const isDisease = (slug) => DISEASES.some((d) => d.slug === slug)
export const diseaseName = (slug) => DISEASES.find((d) => d.slug === slug)?.name || String(slug || '').replace(/-/g, ' ')
export const updatedDate = (slug) => { const g = DISEASES.find((d) => d.slug === slug)?.guideline; return g ? g.date.split(',')[0] : '' }

// The live "Select a Disease" menu. Only diseases built in this project are links here.
export const MENU = [
  [{ title: 'Leukemia', icon: 'fa-tint', items: ['Acute Lymphoblastic Leukemia', 'Acute Myelocytic Leukemia', 'Acute Promyelocytic Leukemia'] },
    { title: 'Lymphoma', icon: 'fa-disease', items: ['Anaplastic Large Cell Lymphoma', 'Acute Lymphoblastic Lymphoma', 'Burkitt Lymphoma', 'Diffuse Large B-Cell Lymphoma', 'Hodgkin Lymphoma'] }],
  [{ title: 'Solid Tumor', icon: 'fa-bacterium', items: ['Ewing Sarcoma', 'Germ Cell Tumor', 'Hepatoblastoma', 'Neuroblastoma', 'Nasopharyngeal Carcinoma', 'Osteosarcoma', 'Retinoblastoma Bilateral', 'Retinoblastoma Unilateral', 'Rhabdomyosarcoma', 'Wilms Tumor'] }],
  [{ title: 'CNS Tumor', icon: 'fa-brain', items: ['Diffuse Pontine Glioma', 'Ependymoma', 'Glioblastoma Multiforme', 'High-Grade Glioma', 'Low-Grade Glioma', 'Medulloblastoma', 'Primary CNS Germ Cell Tumor'] },
    { title: 'Miscellaneous Tumor', icon: 'fa-virus', items: ['Langerhans Cell Histiocytosis'] }]
].map((column) => column.map((g) => ({ ...g, items: g.items.map((name) => ({ name, slug: DISEASES.find((d) => d.name === name)?.slug || null })) })))
