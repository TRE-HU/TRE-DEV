import type { Role } from './types'

export type AccountStatus = 'PendingEmail' | 'PendingInstitutionalReview' | 'Approved' | 'Rejected' | 'Suspended'
export type ApplicationInput = {
  requestedRole: Role; fullName: string; email: string; organization: string; department: string
  position: string; country: string; affiliation: string; interests?: string; orcid?: string
  invitation?: string; consent: boolean
}
export type Application = {
  applicationId: string; requestedRole: Role; assignedRole?: Role; status: AccountStatus
  emailVerified: boolean; institutionVerified: boolean; reason?: string
}
export type Profile = {
  fullName: string; email: string; organization: string; department: string; position: string
  assignedRole: Role; emailVerified: boolean; institutionVerified: boolean
}
export type ProfileChanges = Pick<Profile, 'department' | 'position'>

export interface AccountApi {
  apply(input: ApplicationInput): Promise<Application>
  status(id: string, signal?: AbortSignal): Promise<Application>
  resend(id: string): Promise<void>
  verify(token: string, id?: string): Promise<Application>
  profile(signal?: AbortSignal): Promise<Profile>
  updateProfile(changes: ProfileChanges): Promise<Profile>
  resolveInvitation(code: string): Promise<{ eligible: boolean }>
  reviewDemo?(id: string, outcome: 'Approved' | 'Rejected'): Promise<Application>
  activateDemo?(id: string): Promise<void>
}
