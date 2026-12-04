import type { Intake, Review, WorkflowApi } from './workflows'
import { ApiError, type Field, type Request, type Role, type Row } from './types'
import type { EventDetails } from './mock-audit'
import { inspectSyntheticCsv } from './mock-csv'
import { askMyMemory, parseDefinitions } from './answers'
import Papa from 'papaparse'

export function createMockWorkflows({ waitFor, requests, projectTitle, datasetTitle, decided, activity, publish, requesterName, canReview, processingFails, uploadConflict }: {
  waitFor: (role: Role) => Promise<string>; requests: Request[]; projectTitle: (id: string) => string
  datasetTitle: (id: string) => string; decided: (item: Request, decision: 'Approved' | 'Denied') => { at: string; actor: string }
  activity: (action: string, resource: string, detail: EventDetails) => { at: string }
  publish: (item: Intake, fields: Field[], rows: Row[]) => void
  requesterName: (projectId: string) => string
  canReview: (userId: string, accessRequest: Request) => boolean
  processingFails: boolean
  uploadConflict: boolean
}): WorkflowApi {
  const intakes = new Map<string, { ownerId: string; record: Intake; prepared?: { fields: Field[]; rows: Row[] }; raw?: string[][] }>()
  let count = 0
  async function intake(id: string) {
    const user = await waitFor('Coordinator')
    const item = intakes.get(id)
    if (!item || item.ownerId !== user) throw new ApiError(404, 'This dataset is unavailable.')
    return item.record
  }
  function review(item: Request): Review {
    return { ...item, datasetTitle: datasetTitle(item.datasetId), projectTitle: projectTitle(item.projectId), requesterName: requesterName(item.projectId) }
  }
  function requestIndex(id: string, custodian: string) {
    const index = requests.findIndex(item => item.requestId === id && canReview(custodian, item))
    if (index < 0) throw new ApiError(404, 'This access request is unavailable.')
    return index
  }
  return {
    async preliminaryCheck(input) {
      await waitFor('Coordinator')
      return (await inspectSyntheticCsv(input)).report
    },
    async datasets() {
      const user = await waitFor('Coordinator')
      return structuredClone([...intakes.values()].filter(item => item.ownerId === user).map(item => item.record))
    },
    async upload(input) {
      const ownerId = await waitFor('Coordinator')
      if (uploadConflict) throw new ApiError(409, 'The simulated storage service rejected an overwrite.', 'ORIGINAL_OBJECT_EXISTS')
      const { report, fields, preparedFields, rows, needsLdlDefinition } = await inspectSyntheticCsv(input)
      const valid = !report.errors.length
      const item: Intake = {
        datasetId: 'demo-intake-' + ++count, objectId: 'demo-origin-' + count, filename: input.file.name,
        title: input.title.trim() || input.file.name, sourceInstitution: input.sourceInstitution, description: input.description,
        status: 'Uploaded', issues: report.errors, checkReport: report, fields,
        localTerms: needsLdlDefinition ? [{ term: 'LDL', definition: '' }] : [],
      }
      const raw = Papa.parse<string[]>((await input.file.text()).replace(/^\uFEFF/, ''), { delimiter: ',', skipEmptyLines: true }).data
      intakes.set(item.datasetId, { ownerId, record: item, prepared: valid ? { fields: preparedFields, rows } : undefined, raw })
      const upload = activity('Dataset uploaded', item.filename, { datasetId: item.datasetId, newState: 'Uploaded' })
      item.provenance = { uploadedAt: upload.at, version: '1' }
      item.status = valid ? 'Checked' : 'CheckFailed'
      activity('Dataset validated', item.filename, { datasetId: item.datasetId, previousState: 'Uploaded', newState: item.status })
      return structuredClone(item)
    },
    async intake(id) { return structuredClone(await intake(id)) },
    async saveTerm(id, term, definition) {
      const item = await intake(id)
      if (item.status !== 'Checked' || !term.trim() || !definition.trim()) throw new ApiError(422, 'A checked dataset and term definition are required.')
      const existing = item.localTerms.find(row => row.term === term)
      item.localTerms = [...item.localTerms.filter(row => row.term !== term), { ...existing, term, definition }]
      activity(existing?.definition ? 'Local term updated' : 'Local term documented', item.filename, { datasetId: id })
      return structuredClone(item)
    },
    async importTerms(id, file) {
      const item = await intake(id)
      if (item.status !== 'Checked') throw new ApiError(422, 'Definitions can be added to a checked dataset only.')
      const parsed = parseDefinitions(await file.text())
      if ('error' in parsed) throw new ApiError(422, parsed.error)
      for (const row of parsed.terms) {
        const existing = item.localTerms.find(term => term.term === row.term)
        item.localTerms = [...item.localTerms.filter(term => term.term !== row.term),
          { ...existing, term: row.term, definition: row.definition || existing?.definition || '' }]
      }
      activity('Local terms imported', item.filename, { datasetId: id })
      return structuredClone(item)
    },
    async saveAnswers(id, answers) {
      const item = await intake(id)
      if (item.status !== 'Checked') throw new ApiError(422, 'Translations can be saved for a checked dataset only.')
      const before = new Set((item.answerTranslations ?? []).filter(row => row.answer).map(row => row.value))
      item.answerTranslations = structuredClone(answers)
      if (answers.some(row => row.answer && !before.has(row.value))) activity('Answer translations confirmed', item.filename, { datasetId: id })
      return structuredClone(item)
    },
    async translateAnswer(id, value, language) {
      const item = await intake(id)
      activity('Online translation requested', item.filename, { datasetId: id })
      try { return await askMyMemory(value, language) }
      catch (error) {
        throw new ApiError(503, error instanceof Error && /limit|translate/.test(error.message) ? error.message : 'The online translator could not be reached.')
      }
    },
    async prepare(id) {
      const item = await intake(id)
      if (item.status !== 'Checked' || item.localTerms.some(row => !row.definition.trim())) throw new ApiError(409, 'Resolve required checks and local terms first.')
      const prepared = intakes.get(id)?.prepared
      if (!prepared) throw new ApiError(409, 'A checked synthetic analysis source is required.')
      item.status = 'Processing'
      activity('Dataset processing started', item.filename, { datasetId: id, previousState: 'Checked', newState: 'Processing' })
      const owner = intakes.get(id)?.ownerId
      try {
        if (owner !== await waitFor('Coordinator')) throw new ApiError(403, 'Dataset ownership changed.')
      } catch (error) {
        item.status = 'ProcessFailed'
        item.issues = ['The simulated processing session ended.']
        throw error
      }
      if (processingFails) {
        item.status = 'ProcessFailed'
        item.issues = ['Demo processing failed. Upload a new synthetic file to retry.']
        activity('Dataset preparation failed', item.filename, { datasetId: id, previousState: 'Processing', newState: 'ProcessFailed' })
      } else {
        applyAnswers(intakes.get(id)?.raw, item, prepared.rows)
        item.status = 'AnalysisReady'
        item.analysisObjectId = 'demo-analysis-' + id
        item.fields = prepared.fields
        publish(item, prepared.fields, prepared.rows)
        activity('Dataset prepared', item.filename, { datasetId: id, previousState: 'Processing', newState: 'AnalysisReady' })
      }
      return structuredClone(item)
    },
    async reviewQueue() {
      const custodian = await waitFor('Custodian')
      return requests.filter(item => canReview(custodian, item)).map(review)
    },
    async review(id) { return review(requests[requestIndex(id, await waitFor('Custodian'))]) },
    async decide(id, decision, reason) {
      const index = requestIndex(id, await waitFor('Custodian'))
      const item = requests[index]
      if (!['Submitted', 'InReview'].includes(item.status)) throw new ApiError(409, 'This request was already decided.')
      if (decision === 'Denied' && !reason?.trim()) throw new ApiError(422, 'Enter a denial reason.')
      const { at, actor } = decided(item, decision)
      const updated = { ...item, status: decision, visibleReason: decision === 'Denied' ? reason : undefined, decidedAt: at, decidedBy: actor }
      requests[index] = updated
      return review(updated)
    },
  }
}

// Confirmed translations replace the written answers in yes/no columns of the prepared rows.
function applyAnswers(raw: string[][] | undefined, item: Intake, rows: Row[]) {
  const confirmed = new Map((item.answerTranslations ?? []).filter(row => row.answer && row.answer !== 'Keep').map(row => [row.value, row.answer]))
  if (!raw || !confirmed.size) return
  const [headers = [], ...records] = raw
  const columns = new Set((item.answerTranslations ?? []).flatMap(row => Object.keys(row.columns)))
  records.forEach((record, index) => headers.forEach((header, position) => {
    const answer = confirmed.get(record[position]?.trim() ?? '')
    if (!answer || !columns.has(header.trim()) || !rows[index] || !(header.trim() in rows[index])) return
    rows[index][header.trim()] = answer === 'Yes' ? true : answer === 'No' ? false : null
  }))
}
