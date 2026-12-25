/* The documents of every disease in content/, one folder for each. Loaded only when a page of that disease opens. */
const settings = import.meta.glob('../../content/*/disease.json', { eager: true, import: 'default' })
const documents = import.meta.glob(['../../content/*/*.json', '!../../content/*/disease.json', '!../../content/*/ids.json'], { import: 'default' })

export const DISEASES = Object.values(settings)

export async function loadDocuments(code) {
  const mine = Object.entries(documents).filter(([path]) => path.includes(`/content/${code}/`))
  return Object.fromEntries(await Promise.all(mine.map(async ([path, load]) => [path.split('/').pop().replace('.json', ''), await load()])))
}
