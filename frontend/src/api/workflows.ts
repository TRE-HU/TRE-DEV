import type { Field, Readiness, Request } from './types'
import type { Provenance } from './audit'

export type UploadInput = {
  file: File; title: string; description?: string; sourceInstitution?: string
  schema?: 'generic' | 'kisumu'; synthetic?: boolean
}
export type StructuralReport = {
  headers: string[]; rowCount: number; columnCount: number
  required: string[]; missing: string[]; malformedCount?: number
  missingValues: Record<string, number>; warnings: string[]; errors: string[]
}
export type Intake = {
  datasetId: string; filename: string; status: Readiness; issues: string[]
  title?: string; description?: string; sourceInstitution?: string
  objectId?: string; analysisObjectId?: string; checkReport?: StructuralReport
  localTerms: { term: string; definition: string; acceptedTranslation?: string; translationStatus?: string }[]
  fields?: Field[]
  provenance?: Provenance
  prepared?: boolean
}
export type Review = Request & {
  datasetTitle: string; requesterName: string; projectTitle: string
  requesterInstitution?: string; requesterVerification?: string
}

export interface WorkflowApi {
  upload(input: UploadInput, signal?: AbortSignal): Promise<Intake>
  preliminaryCheck?(input: UploadInput): Promise<StructuralReport>
  datasets(signal?: AbortSignal): Promise<Intake[]>
  intake(id: string, signal?: AbortSignal): Promise<Intake>
  saveTerm(id: string, term: string, definition: string): Promise<Intake>
  prepare(id: string): Promise<Intake>
  process?(id: string): Promise<Intake>
  reviewQueue(signal?: AbortSignal): Promise<Review[]>
  review(id: string, signal?: AbortSignal): Promise<Review>
  decide(id: string, decision: 'Approved' | 'Denied', reason?: string, downloadAllowed?: boolean): Promise<Review>
}
