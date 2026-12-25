import { readFileSync, readdirSync } from 'node:fs'
import Ajv from 'ajv/dist/2020'
import { describe, expect, test } from 'vitest'

/* The format that developers rely on (docs/SPECIFICATION.md). A field that nobody has explained fails. */
const read = (f) => JSON.parse(readFileSync(f, 'utf8'))
const schema = read('schemas/treatment-documents.schema.json')
const ajv = new Ajv({ allErrors: true, allowUnionTypes: true })
ajv.addSchema(schema, 'documents')
const KINDS = [['CHEMOTHERAPY_CYCLES', 'chemoCycles', 'chemoCycle'], ['TREATMENT_BUNDLE_CARDS', 'treatmentBundleCards', 'card'], ['TREATMENT_STRATUM', 'stratumTable', 'stratumRow']]

describe.each(readdirSync('content'))('the documents of %s', (code) => {
  test.each(KINDS)('%s has the published format', (name, list, definition) => {
    const validate = ajv.getSchema(`documents#/$defs/${definition}`)
    const document = Object.values(read(`content/${code}/${code}_${name}.json`)).find(Array.isArray)[0]
    const rows = document.diseaseSubCodes.flatMap((s) => s[list])
    expect(rows.length).toBeGreaterThan(0)
    const wrong = rows.flatMap((r) => (validate(r) ? [] : validate.errors.map((e) => `${r.bundle || r.cycle} ${r.drug || ''} ${e.instancePath} ${e.message} ${JSON.stringify(e.params)}`)))
    expect([...new Set(wrong)].slice(0, 15)).toEqual([])
  })
})
