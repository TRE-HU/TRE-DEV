import { invalidResponse } from './client'
import { record } from './decoders'
import type { Answer, AnswerTranslation } from './answers'
import { ApiError, type Access, type Dataset, type DiscoveryDataset, type Field, type Project, type Readiness, type Request, type User } from './types'
import type { Intake, Review } from './workflows'

export function object(value: unknown) {
  if (!record(value)) throw invalidResponse()
  return value
}
export function items<T>(value: unknown, decode: (item: unknown) => T): T[] {
  if (!Array.isArray(value)) throw invalidResponse()
  return value.map(decode)
}
export function string(value: unknown): string {
  if (typeof value !== 'string') throw invalidResponse()
  return value
}
export function optionalString(value: unknown) { return value == null ? undefined : string(value) }
export function boolean(value: unknown): boolean {
  if (typeof value !== 'boolean') throw invalidResponse()
  return value
}
export function finite(value: unknown): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) throw invalidResponse()
  return value
}
export function count(value: unknown) {
  const result = finite(value)
  if (!Number.isSafeInteger(result) || result < 0) throw invalidResponse()
  return result
}
function choice<T extends string>(value: unknown, values: readonly T[]): T {
  const result = values.find(item => item === value)
  if (result === undefined) throw invalidResponse()
  return result
}
function readiness(value: unknown): Readiness {
  return choice(value, ['Uploaded', 'Checked', 'CheckFailed', 'Processing', 'AnalysisReady', 'ProcessFailed'])
}
export function session(value: unknown): User {
  const item = object(value)
  const role = choice(item.role, ['researcher', 'coordinator', 'custodian', 'admin'])
  const roles = { researcher: 'Researcher', coordinator: 'Coordinator', custodian: 'Custodian' } as const
  if (role === 'admin') {
    // The team has no administrator workspace in this frontend.
    throw new ApiError(403, 'This account has no supported TRE workspace.')
  }
  return { userId: string(item.user_id), displayName: string(item.name), role: roles[role] }
}
export function project(value: unknown): Project {
  const item = object(value)
  return { projectId: string(item.project_id), title: string(item.title), description: string(item.description),
    ownerId: string(item.owner_id), createdAt: string(item.created_at) }
}
export function disclosure(value: unknown): Omit<Dataset, 'accessStatus'> {
  const item = object(value)
  const extension = string(item.file_name).match(/\.([a-z0-9]{1,8})$/i)?.[1]
  return { datasetId: string(item.dataset_id), title: string(item.title), description: string(item.description),
    sourceInstitution: optionalString(item.site), readiness: readiness(item.status), createdAt: string(item.created_at),
    fileType: extension?.toUpperCase() }
}
export function discoveryDetail(value: unknown): DiscoveryDataset {
  const item = object(value)
  const base = disclosure(item)
  const dictionary = Array.isArray(item.fields)
    ? items(item.fields, dictionaryField).filter(field => !field.isIdentifier)
    : undefined
  const localTerms = Array.isArray(item.local_terms)
    ? items(item.local_terms, entry => {
      const term = object(entry)
      return { term: string(term.term), definition: string(term.definition) }
    })
    : undefined
  return { ...base, dictionary, localTerms }
}
export function accessRequest(value: unknown): Request {
  const item = object(value)
  const status: Access = choice(item.status, ['Submitted', 'InReview', 'Approved', 'Denied', 'Revoked'])
  return { requestId: string(item.request_id), projectId: string(item.project_id), datasetId: string(item.dataset_id),
    requesterId: string(item.requester_id), purpose: string(item.purpose), benefit: string(item.benefit), status,
    visibleReason: optionalString(item.decision_reason), decidedAt: optionalString(item.decided_at),
    decidedBy: optionalString(item.reviewed_by), decisionAuditReference: optionalString(item.decision_audit_reference),
    submittedAt: string(item.created_at), downloadAllowed: boolean(item.download_allowed),
    downloadRequested: item.download_requested == null ? undefined : boolean(item.download_requested),
    approvedUntil: optionalString(item.approved_until), accessExpired: item.access_expired == null ? undefined : boolean(item.access_expired) }
}
export function accessRequestReview(value: unknown, datasetTitle?: string, projectTitle?: string): Review {
  const item = object(value)
  const req = accessRequest(item)
  return {
    ...req,
    datasetTitle: optionalString(item.dataset_title) ?? datasetTitle ?? req.datasetId,
    projectTitle: optionalString(item.project_title) ?? projectTitle ?? req.projectId,
    requesterName: optionalString(item.requester_name) ?? req.requesterId ?? 'Requester unavailable',
    requesterInstitution: optionalString(item.requester_institution),
  }
}
export function dictionaryField(value: unknown): Field {
  const item = object(value)
  const allowed = string(item.allowed_values).split(',').map(part => part.trim()).filter(Boolean)
  const enumerated = allowed.length > 1 && !allowed.some(part => /\.\.|[<>]/.test(part))
  const type = string(item.data_type).toLowerCase()
  const dataType = ['integer', 'float', 'number', 'numeric', 'decimal'].includes(type) ? 'number'
    : type === 'date' || type === 'boolean' ? type : type === 'category' || enumerated ? 'category' : 'text'
  return { fieldId: string(item.field_name), label: string(item.label), dataType,
    allowedValues: dataType === 'category' && enumerated ? allowed : undefined,
    description: optionalString(item.notes), isIdentifier: boolean(item.is_identifier),
    acceptedTranslation: boolean(item.translation_accepted) ? optionalString(item.accepted_translation) : undefined,
    sourceLabel: optionalString(item.source_label), suggestedTranslation: optionalString(item.suggested_translation),
    translationAccepted: boolean(item.translation_accepted),
    filterable: boolean(item.cohort_filter_enabled) && dataType !== 'text' }
}
export function answerTranslation(value: unknown): AnswerTranslation {
  const item = object(value)
  const columns = Object.fromEntries(Object.entries(object(item.columns)).map(([name, total]) => [name, count(total)]))
  const suggestion = item.suggestion == null ? undefined : choice(item.suggestion, ['Yes', 'No', 'Unknown'] as const)
  const suggestedBy = item.suggested_by == null ? undefined : choice(item.suggested_by, ['built-in dictionary', 'online translator'] as const)
  const answer: Answer | undefined = item.answer == null ? undefined : choice(item.answer, ['Yes', 'No', 'Unknown', 'Keep'] as const)
  return {
    value: string(item.value),
    columns,
    total: count(item.total),
    language: optionalString(item.language),
    suggestion,
    suggestedBy,
    onlineText: optionalString(item.online_text),
    answer,
    decidedBy: optionalString(item.decided_by),
  }
}
export function coordinatorDataset(value: unknown, detail = true): Intake {
  const item = object(value)
  const dataset = disclosure(item)
  const report = detail ? object(item.check_report) : undefined
  const checkReport = report && 'row_count' in report ? {
    headers: items(report.headers, string), rowCount: count(report.row_count), columnCount: count(report.column_count),
    required: [], missing: [], missingValues: Object.fromEntries(Object.entries(object(report.missing_value_counts)).map(([name, total]) => [name, count(total)])),
    errors: items(report.blocking_errors, string), warnings: items(report.warnings, string),
  } : undefined
  const checksum = optionalString(item.origin_sha256) ?? ''
  const originObjectId = optionalString(item.origin_object_id)
  return { datasetId: dataset.datasetId, title: dataset.title, description: dataset.description, sourceInstitution: dataset.sourceInstitution,
    filename: string(item.file_name), status: dataset.readiness, objectId: originObjectId || undefined,
    analysisObjectId: optionalString(item.analysis_object_id), prepared: boolean(item.is_prepared),
    issues: checkReport?.errors ?? [], checkReport,
    fields: detail ? items(item.fields, dictionaryField) : undefined,
    localTerms: detail ? items(item.local_terms, value => {
      const term = object(value)
      return { term: string(term.term), definition: string(term.definition) }
    }) : [],
    provenance: { uploadedAt: dataset.createdAt, checksum: /^[\da-f]{64}$/i.test(checksum) ? { algorithm: 'SHA-256', value: checksum } : undefined },
    detectedTerms: report && Array.isArray(report.detected_site_terms) ? items(report.detected_site_terms, string) : undefined,
    answerTranslations: detail && Array.isArray(item.answer_translations) ? items(item.answer_translations, answerTranslation) : undefined,
  }
}
