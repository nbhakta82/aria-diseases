/* The documents of a disease, read from content/<CODE>/ of the folder the command runs in. */
import { readdirSync, readFileSync } from 'node:fs'
import { readDisease } from '../src/disease/engine/documents.js'

export const read = (path) => JSON.parse(readFileSync(path, 'utf8'))
export function load(code) {
  const dir = `content/${code}`
  const docs = Object.fromEntries(readdirSync(dir).filter((f) => f.endsWith('.json') && f !== 'disease.json' && f !== 'ids.json').map((f) => [f.replace('.json', ''), read(`${dir}/${f}`)]))
  return readDisease(read(`${dir}/disease.json`), docs)
}
