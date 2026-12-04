# Proposed account verification policy

Registration, institutional verification, profile editing and staff account authorization extend the original OIDC MVP. This draft requires product, identity and backend approval before live use.

| Requested role | Information collected | Proposed verification | What opens the workspace |
|---|---|---|---|
| Researcher | Full name, institutional email, institution, department, position, country, research interests and affiliation; ORCID optional | Verify institutional email and confirm affiliation with an authorized reviewer | Backend-approved account and assigned Researcher role |
| Clinical coordinator | Full name, institutional email, clinical organization, department, job title, country and professional affiliation; sponsor invitation if required | Confirm clinical organization and sponsor under the institution's policy; the draft UI accepts an optional invitation | Backend-approved account and assigned Coordinator role |
| Data custodian | Institutional identity, organization, department, title, country, affiliation and authorized invitation | Verify invitation authenticity, purpose, expiry, scope and sponsor authority; require institutional review | Backend-approved account and assigned Custodian role |

The frontend never interprets a requested role, invitation response, email verification or project ownership as an authorization grant. Only the backend session establishes the assigned role. Email verification and institutional review are distinct. Approved membership is not dataset access. No new PI or account-admin platform role is assumed.

## Account review administration

B1 and the charter define the custodian's project-scoped **dataset** decision. They do not assign system-wide account approval authority to any of the three roles or describe how the IdP assigns privileges. Phase 13 therefore leaves production account administration as a proposed separate workflow. The applicant demo outcome selector is a local simulation and does not expose an administrator queue.

If approved, an authorization contract must define the account reviewer group, institutional scope, applicant fields, audit/event handling and role assignment responsibility. A minimal queue could show pending applications, verification evidence and requested role, and let a designated reviewer approve or reject with a required rejection reason. Record who decided, when and under which institution. Define whether an IdP-managed group or TRE backend mapping is the source of truth.

## Data and dependency decisions

Use institutional affiliation as evidence for review without collecting government ID, patient data, passwords or document scans. Confirm privacy/consent wording, retention, accessibility, rejection support and applicant-status ownership scoping before production. Email delivery, token validation, invite consumption, expiry and rate limiting are server duties. Preserve production OIDC and independent API authorization even if a caller bypasses the UI. Confirm who handles escalations and supported recovery links before publishing support controls.
