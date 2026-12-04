import type { ApplicationInput } from './api/accounts.ts'

export function validateApplication(input: ApplicationInput, step: number) {
  const errors: Partial<Record<keyof ApplicationInput, string>> = {}
  if (step === 1) {
    const required = {
      fullName: 'Enter your full name.', organization: 'Enter your institution or organization.',
      department: 'Enter your department.', position: 'Enter your position.', country: 'Enter your country.',
    } as const
    for (const [field, message] of Object.entries(required)) {
      if (!input[field as keyof typeof required].trim()) errors[field as keyof typeof required] = message
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(input.email.trim())) errors.email = 'Enter a valid institutional email address.'
    if (input.requestedRole === 'Researcher') {
      if (!input.interests?.trim()) errors.interests = 'Describe your research interests.'
      if (input.orcid?.trim() && !/^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$/.test(input.orcid.trim())) {
        errors.orcid = 'Use the ORCID format 0000-0000-0000-0000.'
      }
    }
  }
  if (step === 2) {
    if (!input.affiliation.trim()) errors.affiliation = 'Describe your institutional affiliation.'
    if (input.requestedRole === 'Custodian' && !input.invitation?.trim()) errors.invitation = 'An authorized invitation is required.'
  }
  if (step === 3 && !input.consent) errors.consent = 'Acknowledge the review requirements before submitting.'
  return errors
}
