# Researcher API contract

## Verified implementation

Phase 16 discovered FastAPI on `origin/jibek-backend-api` at `576c7fe`. The default frontend adapter maps that branch's registered routes and snake-case schemas. The checked-out branch's root image still serves the static Hello World site. See the [operation inventory and verification status](BACKEND_HANDOFF.md) and the [deployment handoff](DEPLOYMENT_HANDOFF.md).

The sections below preserve the proposed camel-case integration profile. It is selectable explicitly using `VITE_TRE_API_CONTRACT=provisional`. There is no automatic retry against the other profile. Operations absent in the FastAPI profile show their unavailable state. GitHub Actions AWS OIDC is unrelated to user sessions.

## Proposed interface for backend review

Every route below is proposed and unimplemented. Paths are illustrative under `/api/v1`. Prefer same-origin HTTPS and an OIDC-backed session if accepted by the backend team. Use opaque IDs, ISO dates and UTC timestamps. Send JSON for requests and responses except redirects and file content. Server identity determines the user and role. For authenticated operations below, apply 401 for an absent or expired session, 403 or concealed 404 for denied access according to the agreed disclosure policy, and a sanitized 5xx for operational failure. Suggested error shape is `{ code, message, fieldErrors?, requestId? }`. Mutations require an agreed CSRF strategy if authenticated by cookies.

| Capability and proposed request | Success response | Server authorization | Operation-specific failures |
|---|---|---|---|
| Sign-in `GET /auth/login`, optional allowlisted return path | 302 to IdP, with callback establishing session and redirecting to TRE | Pre-session entry; backend verifies OIDC callback | 400 invalid return path or callback, 503 provider unavailable |
| Sign-out `POST /auth/logout` | 204; clears session | Current session | 403 CSRF failure |
| Identity `GET /me` | `{ userId, displayName, role }` | Current session | 401 expired session |
| Projects `GET /projects` with search, sort and page; `POST /projects` with `{ title, description? }` | Page of `{ projectId, title, description?, createdAt, ownerId? }`, or 201 with a new project with no associations, requests, grants or views | Researcher with project membership or ownership according to policy | 422 invalid title or query, 409 conflict where supported |
| Associated datasets `GET /projects/{p}/datasets` with page | Page of authorized `DatasetSummary` records for existing project relationships, including pending, denied and approved statuses | Researcher with access to that project; evaluate each association independently | 422 invalid query, 404 project unavailable |
| Metadata `GET /projects/{p}/datasets/{d}` | Summary plus optional attribution, restrictions, versions and permitted local terms | Project and dataset metadata visibility policy, including pre-approval field restrictions | 404 dataset unavailable |
| Dictionary `GET /projects/{p}/datasets/{d}/dictionary` | `{ fields, localTerms? }` with typed and permitted metadata | Apply dictionary visibility and analysis-field authorization | 404 unavailable dictionary; 409 if readiness required |
| Requests `GET /projects/{p}/access-requests` with optional dataset/status filters and page; `POST` with `{ datasetId, purpose, benefit }` | Page of request records, or 201 with `{ requestId, projectId, datasetId, status, decidedAt?, visibleReason? }` | Researcher permitted to see the project, catalogue entry and their request status | 422 missing or blank fields, 409 duplicate or disallowed transition |
| Decision `POST /access-requests/{id}/decision` with `{ decision, reason? }` | Updated request status and decision timestamp | Assigned or authorized custodian only; researcher workflow consumes request status | 422 missing denial reason, 409 already decided |
| AnalysisView `POST /projects/{p}/datasets/{d}/analysis-views` with `{ selectedColumns, filters }`; `GET .../analysis-views/{v}` | Created or existing `{ viewId, projectId, datasetId, selectedColumns, filters, version? }` | Approved researcher/project/dataset access and AnalysisReady on every read or mutation | 409 dataset unready or view stale, 422 disallowed field or filter |
| Explore `GET .../analysis-views/{v}/rows?page=1&pageSize=50&sort=...` | `{ viewId, fields, items, page, pageSize, total }`; rows contain allowed projected values | Same view gate as above; only prepared analysis data | 409 stale view, 422 invalid sort/page, 200 with empty items when zero matches |
| Chart `POST .../analysis-views/{v}/chart-data` with `{ type, title, xField, yField?, aggregation, groupField?, dateBucket? }` | `{ viewId, matchedCount, series }`, evaluated across the complete filtered view | Same view gate and field validation, independent of table pagination | 409 stale view, 422 unsupported chart configuration |
| Download eligibility `GET /projects/{p}/datasets/{d}/download-eligibility` | `{ eligible, reasonCode?, accessStatus }` for a visible scoped dataset | Project and metadata visibility; server computes eligibility | 404 unavailable dataset |
| Governed download `POST /projects/{p}/datasets/{d}/downloads`, optional agreed idempotency key | Authorized analysis attachment with Content-Type and Content-Disposition; optional opaque audit receipt confirmed by server | Revalidate approved project-scoped access, readiness and download policy at execution; audit before releasing successful file per agreed audit semantics | 403 with no attachment on denial, 409 unready, 5xx if file or mandatory audit cannot be provided |
| Notifications `GET /notifications` with page | Page of current-user notifications with `id, type, createdAt, readAt?, projectId?` | Current user's notifications only | 422 invalid pagination |
| Audit verification `GET /audit-receipts/{receipt}` if exposed | Scoped receipt status, action and timestamp | Authorized verifier per backend policy; researcher sees only explicitly approved confirmation | 403/404 unavailable receipt |

`DatasetSummary` proposes `datasetId, title, readiness, accessStatus` plus available `description, sourceInstitution, fileType, createdAt`. Dictionary fields propose `fieldId, label, dataType, allowedValues?, description?, acceptedTranslation?, nullable?`. A page has `items, page, pageSize, total` with stable sorting. Status values and IDs need agreement. Preserve the A6 readiness states and keep access status separate.

Typed filters should reference backend-provided field IDs and operator/value pairs. Agree on inclusive/exclusive numeric bounds, category membership, date boundaries, null handling and filter combination. One proposed model creates a new view per filter/column change and keeps pagination outside the view definition. Confirm persistence, versioning, expiration, rate limits, row identity, and exploration audit/notification timing with backend owners. Declare chart aggregation and date bucketing semantics, including nulls and ordering, before fixtures are finalized. Audit linkage and download retries need server-side semantics for failed transfers and duplicate attempts.

## Frontend integration

Use a typed adapter and separate dev/test implementation. Preserve session and project context on requests, discard old responses on context switches and clear protected state on sign-out or denial. Display only returned, authorized fields. The server is responsible for enforcing project membership, approval, analysis readiness, safe field projection and audit. Explore, chart and download share the authorized analysis source. Real downloads go through the governed endpoint and UI audit confirmation requires explicit server evidence. Mock fixtures establish UI behavior only.

The checked-in HTTP adapter follows this draft's `/api/v1` paths provisionally, including the POST governed download. The frontend design discussion draft suggests unversioned paths, a combined view/page response and a GET download. Confirm the actual interface with Adeoluwa before staging integration. The adapter currently reads dictionary fields from `{ fields }`, expects paged collection responses, reads `message` on notifications and accepts an optional `X-Audit-Receipt` response header. Live authentication, CSRF, route registration, error envelopes and credentials are pending backend agreement. The demo adapter is loaded only in Vite's development server with explicit demo mode and excluded from production bundles.

## Phase 15 proposed transport and data model

The entries below extend the draft. The browser exercises these shapes against the demo and intercepted responses. No live endpoints have been confirmed.

| Request | Response and errors | Authorization and lifecycle |
|---|---|---|
| `POST /coordinator/datasets`, multipart with actual `file`, `title`, optional `description`, `sourceInstitution` | `Intake` with `datasetId, objectId, filename, status, issues, localTerms`, optional `fields, checkReport, provenance`. An HTTP 409 with `{code:"ORIGINAL_OBJECT_EXISTS"}` triggers S-03e. Confirm 413, 415 and 422 behavior and server upload limits. | Assigned coordinator. A successful upload creates a new logical dataset or version and original object under the backend's write-once policy. Filename is display metadata and conveys no object identity. |
| `GET /coordinator/datasets?page=1&pageSize=50` and `GET /coordinator/datasets/{id}` | `Page<Intake>` or `Intake`. `checkReport` may contain `headers, rowCount, columnCount, required, missing, malformedCount, missingValues, warnings, errors`. | Owner or explicit scoped contribution permissions. No raw rows in responses. The service checks after upload then returns Checked or CheckFailed. |
| `PUT /coordinator/datasets/{id}/local-terms` with `{term,definition}`; `POST /coordinator/datasets/{id}/prepare` | Updated `Intake` with processing status, issues, optional `analysisObjectId` and evidence. 409 for invalid state, 422 for invalid input. GET the intake to refresh an asynchronous status. | Checked and required definitions present before preparation. A6 moves Checked → Processing → AnalysisReady or ProcessFailed. Prepared analysis object has a separate identity. |
| `GET /catalogue/datasets?page=1&pageSize=50` and `GET /catalogue/datasets/{d}` | `Page<DiscoveryDataset>` or one discovery record with safe dictionary, where supplied. Discovery represents permitted title, description, source, type, dates, readiness, version, approved provenance and metadata. | Eligible researcher without project context. The server decides dataset visibility and approved fields before returning metadata or dictionary. No rows or project grants. |
| `GET /projects/{p}/datasets` and `POST /projects/{p}/access-requests` | Explicit project relationships from the list. Submission binds the shared catalogue `datasetId` to `projectId` and returns Submitted. Accepted request body remains `{datasetId,purpose,benefit}`. | Verify researcher is eligible for both resources. Approve and deny only through the assigned custodian. Prior decisions remain in history. Each view/row/chart/download rechecks the exact grant and readiness. |
| `GET /custodian/access-requests`, `GET /custodian/access-requests/{id}` | Scoped pending and decided records for status and search, with project, dataset, requester, purpose, benefit, optional authorized affiliation and verification. | Return only the assigned review scope. Approve or deny once. Denial requires a nonblank reason. |
| `GET /notifications` and `GET /projects/{p}/activity` | Current-user notifications with `id,message,createdAt`. Project activity uses the existing paged activity contract and accepts `q,action,page,pageSize`. | Backend restricts notices to the recipient and project activity to authorized members and events. |

The current adapter paginates collection fetches and searches/sorts the returned authorized metadata in the browser. Confirm server-side filtering for larger inventories. Optional dictionary metadata includes allowed values, missing-value handling, identifier classification, local terminology, accepted translation and translation status. The identification flags and disclosure controls originate on the server.

Uploads can return `provenance.uploadedAt, version, originalStored, checksum, uploadReceipt, validationReceipt, preparationReceipt` when verified. Decisions can return a scoped audit reference and governed download can return `X-Audit-Receipt`. The browser presents available evidence and uses the separate verification endpoint when requested. It relies on live authorization, immutability and writes of required audit records from the service.

## Role and project integration

- The HTTP adapter supplies the session identity through `GET /me`. The shell recognizes the canonical role strings `Researcher`, `Coordinator` and `Custodian` and stops on unsupported roles. Confirm identity-provider claim mapping with the backend. Institutional sign-in passes no requested role. The development-only demo adapter supplies separate simulated identities.
- Project responses may supply `ownerId` as modeled in A5. The frontend uses it solely for ownership presentation when it equals `/me.userId`. Missing ownership data leaves the label absent. The backend chooses which projects are returned. Ownership, project membership and scoped dataset approval remain separate. Membership management is outside this contract.
- The coordinator screens use the proposed adapter operations below for upload, check report retrieval, local-term edits and preparation status. Confirm IDs, allowed transitions, field visibility and audit responsibility. The existing repository has no verified routes for these operations.
- The custodian review and queue use provisional request detail/list and decision paths. Confirm the assigned-scope policy and that a missing denial reason returns a field validation error with the request unchanged.

See the [role and permission matrix](ROLE_PERMISSION_MATRIX.md) and [frontend collaboration guide](FRONTEND_COLLABORATION_GUIDE.md).

## Phase 13 proposed contracts

All paths below use the provisional `/api/v1` prefix. The source has client calls and simulations. No deployed endpoints or live identity policy have been confirmed.

| Operation | Proposed request and response | Required server checks and errors |
|---|---|---|
| Application | POST `/account-applications` with `ApplicationInput`; returns opaque application ID, requested role, lifecycle and verification fields | Validate and minimize applicant data, rate-limit and safely handle duplicate email. Return 422 field errors and safe service errors. Requested role grants no access. |
| Invitation | POST `/account/invitations/check` with invitation; returns eligibility only | Check authorized issuer, organization, role, expiry and intended applicant. Revalidate at submission and consume server-side according to policy. |
| Status and resend | GET `/account-applications/{id}`; POST its `/resend` | Bind opaque reference to applicant context, expose limited safe status, prevent enumeration and rate-limit resend. |
| Verify email | POST `/account/email-verification` with token; returns application status | Verify opaque token, expiry and applicant binding; enforce replay and attempt protection. Return 410 for expired/invalid link as agreed. |
| Identity and recovery | Institutional GET `/auth/login`; GET `/me`; POST `/auth/logout`. The institutional provider owns recovery. | Confirm OIDC claim mapping, CSRF, redirect validation and account statuses. The session must deny restricted accounts independently. No frontend credential exchange. |
| Profile | GET/PATCH `/account/profile`. PATCH sends department and professional position only. | Session-scoped access, safe profile fields, immutable institutional identity and role. Explicit permission and validation errors. |
| Account review / decision | Proposed admin queue, application detail and approve/reject mutation. Shape and paths unresolved. | Designated institutional authority, mandatory rejection reason, re-check status, audited assignment. No production frontend operation until authorized. |
| Coordinator intake | POST `/coordinator/datasets` multipart file, GET `/{id}` under the same collection, PUT `/{id}/local-terms`, POST `/{id}/prepare`; returns safe check and readiness summary | Scope dataset to coordinator, enforce write-once semantics, shape checks, required local terms, de-identification and audit. No raw rows returned. |
| Custodian dataset decisions | GET `/custodian/access-requests` and `/{id}`; POST existing proposed `/access-requests/{id}/decision` | Authorized institutional review scope, valid transitions and denial reason, independent audit and async notification. |

See [Onboarding](AUTHENTICATION_AND_ONBOARDING.md) and [proposed verification policy](ACCOUNT_VERIFICATION_POLICY.md).

## Proposed scoped activity and provenance

Prefix these paths with `/api/v1`. Each list accepts `page`, `pageSize`, `q` and `action`, and returns `{ items, total, page, pageSize }` sorted newest-first with a stable backend tie-breaker. An activity item supplies an opaque ID, time, action and resource. Actor, role, outcome, previous/new state and audit reference are optional authorized fields.

| Read operation | Authorization and response |
|---|---|
| GET `/coordinator/datasets/{id}/activity` | Coordinator scoped to that dataset. Return permitted upload, validation, local-term and preparation events. |
| GET `/me/activity` | Researcher sees their own events and permitted decisions on their own requests. Derive the subject from session. |
| GET `/custodian/access-requests/{id}/history` | Custodian assigned to the request's review scope. Return authorized submission and decision history. |
| GET `/me/download-history` | Researcher sees their own governed download history across authorized project context. |
| GET `/audit-receipts/{reference}` | Verify only for authorized viewer and resource. Proposed response `{ reference, status: 'Confirmed' or 'Unverified', at? }`. |

Responses may return 401, 403, concealed 404 or sanitized 5xx. Intake and metadata DTOs may carry `provenance` with `version`, `uploadedAt`, `uploadReceipt`, `originalStored` and `checksum: { algorithm, value }` when authorized. Request metadata may carry `submittedAt`, `decidedAt`, `decidedBy` and `decisionAuditReference`. Successful governed download may return the opaque `X-Audit-Receipt` header. Absence leaves confirmation unavailable in the UI. Verify generation, integrity, retention and scope on staging. See [audit and provenance](AUDIT_AND_PROVENANCE.md).
