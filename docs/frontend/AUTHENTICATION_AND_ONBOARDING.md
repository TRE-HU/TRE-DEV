# Authentication and onboarding

## Original MVP

The Assignment 2 charter TRE-01, prototype S-01/S-01b/S-01c and MVP B1 specify institutional OIDC and role-aware workspaces. The three canonical session roles are Researcher, Coordinator and Custodian. Project ownership and dataset approval remain separate. Phase 13 also implements the original S-03–S-06 coordinator and S-09/S-09b/S-09e custodian dataset screens through typed adapters.

The browser delegates credential entry and recovery to the institutional provider. The sign-in page explains that route. A direct recovery URL requires configured IdP ownership and settings. The application collects no password, password reset secret or identity document.

## Proposed account lifecycle

This is separate from the A6 dataset state machine.

```mermaid
stateDiagram-v2
    [*] --> PendingEmail: application accepted
    PendingEmail --> PendingEmail: resend or invalid link
    PendingEmail --> PendingInstitutionalReview: backend verifies email
    PendingInstitutionalReview --> Approved: staff approval and role assignment
    PendingInstitutionalReview --> Rejected: staff decision with reason
    Approved --> Suspended: backend restricts account
```

1. At `/account/request`, choose a requested role, enter minimum institutional details, provide affiliation or invitation and review the acknowledgement.
2. Submission returns an opaque application reference. At `/account/applications/:applicationId`, view email/institution status and approved role if present, request resend or refresh.
3. The provider or backend sends a verification link. `/account/verify?token=…` reads it into memory, strips it from the address and POSTs it after explicit confirmation. The app sets a no-referrer meta policy. The backend must validate expiry, binding and single use.
4. An approved applicant signs in through institutional OIDC. `/me` supplies the assigned platform role. A backend-declared pending, rejected, suspended or unknown account status blocks the workspace. For compatibility the existing proposed `/me` response with a verified role and no status remains supported. The backend must return blocked status or deny the session for every ineligible account.
5. `/account/profile` displays identity, organization, role and verification. Only department and professional position are editable. Platform role comes from the session and cannot be edited through the profile.

## Local simulation

Run `npm run dev:demo`. Registration accepts invented details with an `@example.test` address, custodian invitation `TRE-DEMO-INVITE` and simulated email code `TRE-DEMO-VERIFY`. Demo review can produce approval or rejection only after verification. Demo activation uses the mock-assigned role and an isolated researcher project list. Applicant data and approved applicant sessions are in memory and reset on reload. Legacy pre-seeded demo persona selection still persists for the current tab. No actual messages or audits are generated.

Production builds use the same-origin HTTP adapter and exclude simulated accounts, fixtures and review controls. Unknown or absent APIs surface explicit errors. See the [account verification policy](ACCOUNT_VERIFICATION_POLICY.md) and [API contract](API_CONTRACT.md).
