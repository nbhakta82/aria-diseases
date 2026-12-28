// Every question form of the project: review-form.json is the first disease's, review-form-<CODE>.json that of another
import { formsFrom } from './several.js'

export const FORMS = formsFrom(import.meta.glob('./review-form*.json', { eager: true, import: 'default' }))
