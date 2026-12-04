type Check = (value: unknown) => boolean
const text: Check = value => typeof value === 'string'
const id: Check = value => typeof value === 'string' && value.trim().length > 0
const flag: Check = value => typeof value === 'boolean'
const number: Check = value => typeof value === 'number' && Number.isFinite(value)
const count: Check = value => typeof value === 'number' && Number.isSafeInteger(value) && value >= 0
const positive: Check = value => typeof value === 'number' && Number.isSafeInteger(value) && value > 0
const timestamp: Check = value => typeof value === 'string' && Number.isFinite(Date.parse(value))
const oneOf = (...values: string[]): Check => value => typeof value === 'string' && values.includes(value)
const optional = (check: Check): Check => value => value === undefined || check(value)
const array = (check: Check): Check => value => Array.isArray(value) && value.every(check)
export function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}
const shape = (fields: Record<string, Check>): Check => value =>
  record(value) && Object.entries(fields).every(([key, check]) => check(value[key]))
const strings = array(text)
const role = oneOf('Researcher', 'Coordinator', 'Custodian')
const restricted = oneOf('PendingEmail', 'PendingInstitutionalReview', 'Rejected', 'Suspended')
const access = oneOf('Not requested', 'Submitted', 'InReview', 'Approved', 'Denied')
const readiness = oneOf('Uploaded', 'Checked', 'CheckFailed', 'Processing', 'AnalysisReady', 'ProcessFailed')
const reference: Check = value => typeof value === 'string' && /^[^\s\u0000-\u001f\u007f]{1,256}$/u.test(value)
export const validReference = (value: unknown): value is string => reference(value)
const evidence = shape({ version: optional(text), uploadedAt: optional(timestamp), uploadReceipt: optional(reference),
  validationReceipt: optional(reference), preparationReceipt: optional(reference), originalStored: optional(flag),
  checksum: optional(shape({ algorithm: id, value: id })) })
const term = shape({ term: text, definition: text, acceptedTranslation: optional(text), translationStatus: optional(text) })
const field = shape({ fieldId: id, label: text, dataType: oneOf('number', 'category', 'date', 'boolean', 'text'),
  description: optional(text), acceptedTranslation: optional(text), allowedValues: optional(strings), isIdentifier: optional(flag),
  missingValueHandling: optional(text), localTerminology: optional(text), translationStatus: optional(text),
  filterable: optional(flag), chartable: optional(flag) })
const dataset = { datasetId: id, title: text, description: text, readiness, sourceInstitution: optional(text), fileType: optional(text),
  createdAt: optional(timestamp), version: optional(text), contributor: optional(text), restrictions: optional(text),
  localTerms: optional(array(term)), provenance: optional(evidence) }
const request = { requestId: id, projectId: id, datasetId: id, purpose: text, benefit: text, status: access,
  submittedAt: optional(timestamp), decidedAt: optional(timestamp), visibleReason: optional(text),
  decidedBy: optional(text), decisionAuditReference: optional(reference) }
const structuralReport = shape({ headers: strings, rowCount: count, columnCount: count, required: strings, missing: strings,
  malformedCount: count, missingValues: value => record(value) && Object.values(value).every(count), warnings: strings, errors: strings })
const optionalText = optional(text)
export const pageOf = (items: Check) => shape({ items: array(items), total: count, page: positive, pageSize: positive })

export const checks = {
  session: (value: unknown) => shape({ userId: id, displayName: text })(value) && record(value) &&
    (restricted(value.accountStatus) ? optionalText(value.applicationId) && optionalText(value.reason)
      : (value.accountStatus === undefined || value.accountStatus === 'Approved') && role(value.role)),
  application: shape({ applicationId: id, requestedRole: role, assignedRole: optional(role),
    status: value => value === 'Approved' || restricted(value), emailVerified: flag, institutionVerified: flag, reason: optionalText }),
  profile: shape({ fullName: text, email: text, organization: text, department: text, position: text,
    assignedRole: role, emailVerified: flag, institutionVerified: flag }),
  invitation: shape({ eligible: flag }),
  project: shape({ projectId: id, title: text, createdAt: timestamp, description: optionalText, ownerId: optional(id) }),
  dataset: shape({ ...dataset, accessStatus: access }),
  discovery: shape({ ...dataset, dictionary: optional(array(field)) }),
  discoveryPage: valueWithFacets(),
  dictionary: shape({ fields: array(field) }),
  request: shape(request),
  review: shape({ ...request, datasetTitle: text, requesterName: text, projectTitle: text,
    requesterInstitution: optionalText, requesterVerification: optionalText }),
  intake: shape({ datasetId: id, filename: text, status: readiness, issues: strings, localTerms: array(term),
    title: optionalText, description: optionalText, sourceInstitution: optionalText, objectId: optional(id),
    analysisObjectId: optional(id), checkReport: optional(structuralReport), fields: optional(array(field)), provenance: optional(evidence) }),
  notice: shape({ id, message: text, createdAt: timestamp }),
  view: shape({ viewId: id, projectId: id, datasetId: id, selectedColumns: array(id),
    filters: array(shape({ fieldId: id, min: optional(value => number(value) || text(value)),
      max: optional(value => number(value) || text(value)), value: optionalText })) }),
  // The grid normalizes sparse cells using its authorized dictionary.
  row: record,
  chart: shape({ viewId: id, matchedCount: count, series: array(shape({ name: text, points: array(shape({ x: text, y: number })) })) }),
  eligibility: shape({ eligible: flag, accessStatus: access, reasonCode: optionalText }),
  activity: shape({ id, at: timestamp, action: text, resource: text, actor: optionalText, role: optional(role),
    outcome: optionalText, previousState: optionalText, newState: optionalText, auditReference: optional(reference),
    simulated: optional(value => value === false) }),
  receipt: shape({ reference, status: oneOf('Confirmed', 'Unverified'), at: optional(timestamp) }),
}

function valueWithFacets(): Check {
  return shape({ facets: optional(shape({ institutions: optional(strings), fileTypes: optional(strings), readiness: optional(array(readiness)) })) })
}
