// Yes/no answer translation (TRE-08) and local definitions files (UC-3).
// Pure functions only: no React and no network, except askMyMemory, which the demo adapter uses.
// In the deployed app the browser never calls the translator itself; the backend does (see fastapi.ts).
// It reads CSV with its own small reader: the production bundle keeps the CSV library for demo mode only.

export type Answer = 'Yes' | 'No' | 'Unknown' | 'Keep'
export type AnswerTranslation = {
  value: string
  columns: Record<string, number>
  total: number
  language?: string
  suggestion?: Exclude<Answer, 'Keep'>
  suggestedBy?: 'built-in dictionary' | 'online translator'
  onlineText?: string
  answer?: Answer
  decidedBy?: string
}

export const languages: [code: string, name: string][] = [
  ['sw', 'Swahili'], ['hi', 'Hindi'], ['am', 'Amharic'], ['fr', 'French'], ['es', 'Spanish'], ['pt', 'Portuguese'],
]
export const languageName = (code?: string) => languages.find(([value]) => value === code)?.[1] ?? (code === 'en' ? 'English' : 'Not sure')

// Built-in dictionary: lower-case word -> English answer and language. Works offline and sends nothing anywhere.
const dictionary: Record<string, [Exclude<Answer, 'Keep'>, string]> = {
  yes: ['Yes', 'en'], y: ['Yes', 'en'], true: ['Yes', 'en'],
  no: ['No', 'en'], n: ['No', 'en'], false: ['No', 'en'],
  "don't know": ['Unknown', 'en'], unknown: ['Unknown', 'en'],
  ndiyo: ['Yes', 'sw'], ndio: ['Yes', 'sw'], la: ['No', 'sw'], hapana: ['No', 'sw'], sijui: ['Unknown', 'sw'],
  'हाँ': ['Yes', 'hi'], 'हां': ['Yes', 'hi'], haan: ['Yes', 'hi'], haa: ['Yes', 'hi'],
  'नहीं': ['No', 'hi'], 'नही': ['No', 'hi'], nahi: ['No', 'hi'], nahin: ['No', 'hi'],
  'पता नहीं': ['Unknown', 'hi'], 'pata nahi': ['Unknown', 'hi'],
  'አዎ': ['Yes', 'am'], awo: ['Yes', 'am'], 'አይ': ['No', 'am'], 'አይደለም': ['No', 'am'], ay: ['No', 'am'], 'አላውቅም': ['Unknown', 'am'],
  oui: ['Yes', 'fr'], non: ['No', 'fr'], 'je ne sais pas': ['Unknown', 'fr'],
  'sí': ['Yes', 'es'], si: ['Yes', 'es'], 'no sé': ['Unknown', 'es'],
  sim: ['Yes', 'pt'], 'não': ['No', 'pt'], nao: ['No', 'pt'], 'não sei': ['Unknown', 'pt'],
}
const missing = new Set(['', 'N/A', 'NA', 'n/a'])

export function lookUp(value: string) {
  const hit = dictionary[value.trim().toLowerCase()]
  return hit ? { answer: hit[0], language: hit[1] } : undefined
}

/** Yes/no columns and every answer in them that is not already exactly "Yes" or "No". */
export function findAnswers(text: string, booleanColumns: string[] = [], identifierColumns: string[] = [], language = 'auto'): AnswerTranslation[] {
  const [heading = [], ...records] = readCsv(text)
  const headers = heading.map(value => value.trim())
  const found = new Map<string, AnswerTranslation>()
  headers.forEach((column, index) => {
    if (identifierColumns.includes(column)) return
    const values = records.map(record => record[index]?.trim() ?? '').filter(value => !missing.has(value))
    const distinct = new Set(values)
    const yesNo = booleanColumns.includes(column)
      || (distinct.size > 0 && distinct.size <= 8 && [...distinct].some(value => lookUp(value) || value === 'Yes' || value === 'No'))
    if (!yesNo) return
    for (const value of values) {
      if (value === 'Yes' || value === 'No') continue
      const item = found.get(value) ?? { value, columns: {}, total: 0 }
      item.columns[column] = (item.columns[column] ?? 0) + 1
      item.total++
      found.set(value, item)
    }
  })
  const answers = [...found.values()].sort((a, b) => b.total - a.total)
  const guessed = language === 'auto' ? guessLanguage(answers.map(item => item.value)) : language
  return answers.map(item => {
    const hit = lookUp(item.value)
    return { ...item, language: hit && hit.language !== 'en' ? hit.language : guessed,
      suggestion: hit?.answer, suggestedBy: hit ? 'built-in dictionary' as const : undefined }
  })
}

export function guessLanguage(values: string[]) {
  const votes = new Map<string, number>()
  for (const value of values) {
    const hit = lookUp(value)
    if (hit && hit.language !== 'en') votes.set(hit.language, (votes.get(hit.language) ?? 0) + 1)
  }
  return [...votes].sort((a, b) => b[1] - a[1])[0]?.[0]
}

/** The translator may return web codes such as &#10; (a line break). */
export function decodeCodes(text: string) {
  return text.replace(/&#(\d+);/g, (_, code) => String.fromCharCode(Number(code)))
    .replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&')
    .replace(/\s+/g, ' ').trim()
}

/** Read the translator's English ("Hell yeah.", "No.") as Yes / No / Unknown, or undefined when unclear. */
export function readEnglish(text: string): Exclude<Answer, 'Keep'> | undefined {
  const clean = text.toLowerCase().replace(/[^a-z' ]/g, ' ').replace(/\s+/g, ' ').trim()
  if (!clean) return
  if (/(don't|do not) know|^not sure|^unknown/.test(clean)) return 'Unknown'
  const words = clean.split(' ')
  const has = (list: string[]) => words.some(word => list.includes(word))
  const yes = has(['yes', 'yeah', 'yep', 'yup', 'sure', 'certainly', 'absolutely', 'indeed', 'course'])
  const no = has(['no', 'not', 'never', 'nope'])
  if (yes && !no) return 'Yes'
  if (no && !yes) return 'No'
}

/** Demo only: ask MyMemory (free, no key) to translate one word. The deployed app asks the backend instead. */
export async function askMyMemory(word: string, language: string, signal?: AbortSignal) {
  const url = 'https://api.mymemory.translated.net/get?q=' + encodeURIComponent(word) + '&langpair=' + encodeURIComponent(language) + '|en'
  const response = await fetch(url, { signal })
  const body = await response.json() as { responseStatus?: number | string; quotaFinished?: boolean; responseData?: { translatedText?: string } }
  if (body.quotaFinished) throw new Error('The online translator\'s free daily limit is used up. Choose the answer yourself.')
  if (Number(body.responseStatus) !== 200 || !body.responseData) throw new Error('The online translator could not translate this word.')
  return decodeCodes(body.responseData.translatedText ?? '')
}

/** A definitions file: CSV with "term" and "definition" columns (same format as kisumu_local_terms.csv). */
export function parseDefinitions(text: string): { terms: { term: string; definition: string }[] } | { error: string } {
  const [heading = [], ...records] = readCsv(text)
  const headers = heading.map(value => value.trim().toLowerCase())
  const termAt = headers.indexOf('term')
  const definitionAt = headers.indexOf('definition')
  if (termAt < 0 || definitionAt < 0) return { error: 'A definitions file needs two columns named term and definition.' }
  const terms = records.map(record => ({ term: record[termAt]?.trim() ?? '', definition: record[definitionAt]?.trim() ?? '' }))
    .filter(row => row.term)
  return terms.length ? { terms } : { error: 'The definitions file has no rows.' }
}

export const openAnswers = (items?: AnswerTranslation[]) => (items ?? []).filter(item => !item.answer)

/** A small CSV reader: commas, quoted cells with "" escapes, CRLF or LF line ends; blank lines are skipped. */
export function readCsv(text: string): string[][] {
  const rows: string[][] = []
  let row: string[] = [], cell = '', quoted = false
  const source = text.replace(/^﻿/, '')
  const endRow = () => { row.push(cell); cell = ''; if (row.some(value => value !== '')) rows.push(row); row = [] }
  for (let index = 0; index < source.length; index++) {
    const char = source[index]
    if (quoted) {
      if (char === '"' && source[index + 1] === '"') { cell += '"'; index++ }
      else if (char === '"') quoted = false
      else cell += char
    } else if (char === '"') quoted = true
    else if (char === ',') { row.push(cell); cell = '' }
    else if (char === '\n' || char === '\r') { if (char === '\r' && source[index + 1] === '\n') index++; endRow() }
    else cell += char
  }
  if (cell !== '' || row.length) endRow()
  return rows
}
