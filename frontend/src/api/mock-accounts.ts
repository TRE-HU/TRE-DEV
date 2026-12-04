import type { AccountApi, Application, ApplicationInput, Profile } from './accounts'
import { ApiError, type User } from './types'
import { validateApplication } from '../account-validation'

export function createMockAccounts(getUser: () => User | undefined, activate: (user: User) => void): AccountApi {
  const entries = new Map<string, { input: ApplicationInput; application: Application }>()
  const profiles = new Map<string, Profile>()
  let sequence = 0
  const find = (id: string) => {
    const entry = entries.get(id)
    if (!entry) throw new ApiError(404, 'This application is unavailable. Start a new demo request.')
    return entry
  }
  const currentProfile = () => {
    const user = getUser()
    if (!user) throw new ApiError(401, 'Sign in to open your profile.')
    return { user, profile: profiles.get(user.userId) ?? {
      fullName: user.displayName, email: user.userId + '@example.test', organization: 'Synthetic demonstration institution',
      department: '', position: '', assignedRole: user.role, emailVerified: true, institutionVerified: true,
    } }
  }
  const eligibleInvitation = (code: string) => code.trim() === 'TRE-DEMO-INVITE'
  return {
    async apply(input) {
      if ([1, 2, 3].some(step => Object.keys(validateApplication(input, step)).length)) throw new ApiError(422, 'Complete the required application fields.')
      if (!input.email.toLowerCase().endsWith('@example.test')) throw new ApiError(422, 'Use a synthetic @example.test email in demo mode.')
      if (input.requestedRole === 'Custodian' && !eligibleInvitation(input.invitation ?? '')) throw new ApiError(422, 'This demo invitation is unavailable.')
      const application: Application = {
        applicationId: 'demo-application-' + ++sequence, requestedRole: input.requestedRole,
        status: 'PendingEmail', emailVerified: false, institutionVerified: false,
      }
      const { invitation: _invitation, ...record } = input
      void _invitation
      entries.set(application.applicationId, { input: record, application })
      return application
    },
    async status(id) { return { ...find(id).application } },
    async resend(id) {
      if (find(id).application.status !== 'PendingEmail') throw new ApiError(409, 'Email verification is already complete.')
    },
    async verify(token, id) {
      if (token !== 'TRE-DEMO-VERIFY' || !id) throw new ApiError(410, 'This verification link or code is invalid or expired.')
      const entry = find(id)
      if (entry.application.status === 'PendingEmail') {
        entry.application = { ...entry.application, status: 'PendingInstitutionalReview', emailVerified: true }
      }
      return entry.application
    },
    async resolveInvitation(code) { return { eligible: eligibleInvitation(code) } },
    async reviewDemo(id, outcome) {
      const entry = find(id)
      if (entry.application.status !== 'PendingInstitutionalReview') throw new ApiError(409, 'Verify the demo email before reviewing the application.')
      entry.application = {
        ...entry.application, status: outcome, institutionVerified: outcome === 'Approved',
        assignedRole: outcome === 'Approved' ? entry.input.requestedRole : undefined,
        reason: outcome === 'Rejected' ? 'The simulated reviewer could not confirm institutional affiliation.' : undefined,
      }
      return entry.application
    },
    async activateDemo(id) {
      const { application, input } = find(id)
      if (application.status !== 'Approved' || !application.assignedRole) throw new ApiError(403, 'This account is awaiting approval.')
      const user = { userId: 'demo-onboarded-' + id, role: application.assignedRole, displayName: input.fullName }
      profiles.set(user.userId, {
        fullName: input.fullName, email: input.email, organization: input.organization, department: input.department,
        position: input.position, assignedRole: user.role, emailVerified: true, institutionVerified: true,
      })
      activate(user)
    },
    async profile() { return { ...currentProfile().profile } },
    async updateProfile(changes) {
      const { user, profile } = currentProfile()
      const updated = { ...profile, department: changes.department.trim(), position: changes.position.trim() }
      profiles.set(user.userId, updated)
      return updated
    },
  }
}
