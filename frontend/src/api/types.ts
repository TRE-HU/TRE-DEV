import type { AccountApi, AccountStatus } from './accounts'
import type { WorkflowApi } from './workflows'
import type { AuditApi, Provenance } from './audit'

export type Access = 'Not requested' | 'Submitted' | 'InReview' | 'Approved' | 'Denied' | 'Revoked'
export type Readiness = 'Uploaded' | 'Checked' | 'CheckFailed' | 'Processing' | 'AnalysisReady' | 'ProcessFailed'
export type Role = 'Researcher' | 'Coordinator' | 'Custodian'
export type User = { userId: string; displayName: string; role: Role }
export type Session = User & { accountStatus?: 'Approved' } | {
  userId: string; displayName: string; accountStatus: Exclude<AccountStatus, 'Approved'>
  applicationId?: string; reason?: string
}
export type Project = { projectId: string; title: string; description?: string; createdAt: string; ownerId?: string }
export type Dataset = {
  datasetId: string; title: string; description: string; sourceInstitution?: string; fileType?: string
  createdAt?: string; readiness: Readiness; accessStatus: Access; version?: string
  contributor?: string; restrictions?: string; localTerms?: { term: string; definition: string }[]
  provenance?: Provenance
}
export type Field = {
  fieldId: string; label: string; dataType: 'number' | 'category' | 'date' | 'boolean' | 'text'
  description?: string; acceptedTranslation?: string; allowedValues?: string[]; isIdentifier?: boolean
  missingValueHandling?: string; localTerminology?: string; translationStatus?: string
  sourceLabel?: string; suggestedTranslation?: string; translationAccepted?: boolean
  filterable?: boolean; chartable?: boolean
}
export type DiscoveryDataset = Omit<Dataset, 'accessStatus'> & { dictionary?: Field[] }
export type DiscoveryQuery = { page: number; pageSize: number; q: string; sourceInstitution: string; fileType: string; readiness: string; sort: 'title' | '-createdAt' }
export type DiscoveryPage = Page<DiscoveryDataset> & { facets?: { institutions?: string[]; fileTypes?: string[]; readiness?: Readiness[] } }
export type Cell = string | number | boolean | null
export type Row = Record<string, Cell>
export type Filter = { fieldId: string; min?: number | string; max?: number | string; value?: string }
export type ViewInput = { selectedColumns: string[]; filters: Filter[] }
export type View = ViewInput & { viewId: string; projectId: string; datasetId: string; preview?: Page<Row> }
export type Page<T> = { items: T[]; total: number; page: number; pageSize: number; suppressed?: boolean }
export type ChartInput = {
  type: 'Bar' | 'Line' | 'Scatter' | 'Pie'; title: string; xField: string; yField?: string; groupField?: string
  aggregation: 'count' | 'sum' | 'mean'
}
export type Series = { name: string; points: { x: string; y: number }[] }
export type Chart = { viewId: string; matchedCount: number; series: Series[] }
export type Request = {
  requestId: string; projectId: string; datasetId: string; purpose: string; benefit: string
  status: Access; visibleReason?: string; decidedAt?: string
  submittedAt?: string; decidedBy?: string; decisionAuditReference?: string
  downloadAllowed?: boolean
  requesterId?: string
  downloadRequested?: boolean; approvedUntil?: string; accessExpired?: boolean
}
export type Notice = { id: string; message: string; createdAt: string }
export type Eligibility = { eligible: boolean; reasonCode?: string; accessStatus: Access }
export type Download = { blob?: Blob; filename?: string; auditReceipt?: string; simulated?: boolean; simulatedRowCount?: number }
export class ApiError extends Error {
  readonly status: number
  readonly code?: string
  readonly fields?: Record<string, string>

  constructor(status: number, message: string, code?: string, fields?: Record<string, string>) {
    super(message)
    this.status = status
    this.code = code
    this.fields = fields
  }
}
export type ExportRequest = {
  exportId: string; projectId: string; datasetId: string; viewId?: string; requestedBy: string; justification: string
  format: string; status: string; reviewedBy?: string; reason?: string; decidedAt?: string; downloadCount: number; createdAt: string
}
export type ExportPreview = {
  exportId: string; projectId: string; datasetId: string; format: string; columns: string[]; totalRows: number
  minCohortSize: number; belowMinCohort: boolean; rowsShown: number; rows: Record<string, string>[]
}
export type DataUseTerms = { required: boolean; version: string; terms: string; accepted: boolean; acceptedAt?: string }
export interface TreApi {
  readonly demo: boolean
  readonly capabilities?: { chartGrouping: boolean; directDownloadGate: boolean }
  accounts: AccountApi
  workflows: WorkflowApi
  audit: AuditApi
  signIn(): Promise<void>
  signInDemo?(role: Role): Promise<void>
  // Outbound airlock (UC-10): researcher export requests and custodian review (real server only).
  airlock?: {
    list(query: { projectId?: string; status?: string }, signal?: AbortSignal): Promise<ExportRequest[]>
    create(project: string, dataset: string, justification: string): Promise<ExportRequest>
    preview(exportId: string, signal?: AbortSignal): Promise<ExportPreview>
    review(exportId: string, decision: 'approve' | 'reject' | 'revoke', reason?: string): Promise<ExportRequest>
    download(exportId: string, signal?: AbortSignal): Promise<Download>
  }
  // Data-use agreement shown before a researcher first opens a dataset (optional: real server only).
  dataUse?: {
    get(project: string, dataset: string, signal?: AbortSignal): Promise<DataUseTerms>
    accept(project: string, dataset: string, version: string): Promise<DataUseTerms>
  }
  resetDemo?(): void
  signOut(): Promise<void>
  me(signal?: AbortSignal): Promise<Session>
  projects(signal?: AbortSignal): Promise<Project[]>
  createProject(title: string, description?: string): Promise<Project>
  discover?(): Promise<DiscoveryDataset[]>
  discoverPage?(query: DiscoveryQuery, signal?: AbortSignal): Promise<DiscoveryPage>
  discoveryMetadata(dataset: string, signal?: AbortSignal): Promise<DiscoveryDataset>
  datasets(project: string, signal?: AbortSignal): Promise<Dataset[]>
  metadata(project: string, dataset: string, signal?: AbortSignal): Promise<Dataset>
  dictionary(project: string, dataset: string, signal?: AbortSignal): Promise<Field[]>
  requests(project: string, signal?: AbortSignal): Promise<Request[]>
  requestAccess(project: string, dataset: string, purpose: string, benefit: string): Promise<Request>
  notifications(signal?: AbortSignal): Promise<Notice[]>
  createView(project: string, dataset: string, input: ViewInput, signal?: AbortSignal): Promise<View>
  preview?(project: string, dataset: string, input: ViewInput, page: number, size: number, signal?: AbortSignal): Promise<View>
  rows(view: View, page: number, pageSize: number, signal?: AbortSignal): Promise<Page<Row>>
  chart(view: View, input: ChartInput, signal?: AbortSignal): Promise<Chart>
  eligibility(project: string, dataset: string, signal?: AbortSignal): Promise<Eligibility>
  download(project: string, dataset: string, signal?: AbortSignal): Promise<Download>
}
