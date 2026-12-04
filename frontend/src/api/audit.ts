import type { Page, Role } from './types'

export type Provenance = {
  version?: string; uploadedAt?: string; uploadReceipt?: string
  validationReceipt?: string; preparationReceipt?: string
  originalStored?: boolean; checksum?: { algorithm: string; value: string }
}
export type ActivityScope =
  | { kind: 'dataset'; id: string }
  | { kind: 'request'; id: string }
  | { kind: 'project'; id: string }
  | { kind: 'personal' }
  | { kind: 'downloads' }
export type ActivityQuery = { page: number; pageSize: number; search: string; action: string }
export type ActivityEvent = {
  id: string; at: string; action: string; resource: string
  actor?: string; role?: Role; outcome?: string; previousState?: string; newState?: string
  auditReference?: string; simulated?: boolean
}
export type Receipt = { reference: string; status: 'Confirmed' | 'Unverified'; at?: string }
export interface AuditApi {
  list(scope: ActivityScope, query: ActivityQuery, signal?: AbortSignal): Promise<Page<ActivityEvent>>
  verify(reference: string): Promise<Receipt>
}
