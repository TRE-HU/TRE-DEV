import type { Field, Readiness, Request } from './types'
import type { Provenance } from './audit'
import type { AnswerTranslation } from './answers'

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
  answerTranslations?: AnswerTranslation[]
  // Site terms the server's check detected (for example LDL, LTFU); asked about when not yet documented.
  detectedTerms?: string[]
}
export type FieldChange = { label?: string; acceptedTranslation?: string; translationAccepted?: boolean; isIdentifier?: boolean; reason?: string }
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
  // Optional upload options. Screens show an option only when the adapter provides it.
  importTerms?(id: string, file: File): Promise<Intake>
  saveAnswers?(id: string, answers: AnswerTranslation[]): Promise<Intake>
  translateAnswer?(id: string, value: string, language: string): Promise<string>
  prepare(id: string): Promise<Intake>
  // Field translations and identifier marks on S-06 (PATCH /datasets/{id}/dictionary/{field}).
  updateField?(id: string, field: string, change: FieldChange): Promise<Intake>
  process?(id: string): Promise<Intake>
  reviewQueue(signal?: AbortSignal): Promise<Review[]>
  review(id: string, signal?: AbortSignal): Promise<Review>
  decide(id: string, decision: 'Approved' | 'Denied', reason?: string, downloadAllowed?: boolean, approvedUntil?: string): Promise<Review>
}
