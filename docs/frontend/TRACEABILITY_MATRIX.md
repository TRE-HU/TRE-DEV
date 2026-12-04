# Requirements traceability and acceptance coverage

## Phase 16 backend alignment

| Original responsibility | Production adapter path | Evidence and dependency |
|---|---|---|
| UC-1/2 and PP-2, TRE-02/03/04/15, S-03/S-04 | Actual multipart upload, server structural check, object provenance | Built app tests assert selected bytes and server errors. Audit receipt depends on service contract. |
| UC-3/4/5 and PP-5, TRE-05/06/07 | Local-term POST and separate prepare/process actions | FastAPI source confirms routes and A6 state vocabulary. |
| UC-6/7 and PP-4, TRE-09/10/11/18 | Project creation, DAR submit, custodian review, authenticated notices | Built app asserts scoped request paths, review body and separate export grant. Assigned custodian scope must be enforced by backend. |
| UC-8/9, TRE-12/13a/19 | Offset preview, dynamic dictionary, complete-view bar/line series | Built app verifies typed projection, authority and chart result. Distinct scope-safe dictionary route and reusable view pagination remain dependencies. |
| UC-10, TRE-14, S-12/S-12e | Direct authorized attachment | Built app verifies 403 produces no attachment and no receipt is inferred. |
| TRE-01 and scoped activity extensions | Session identity and logout, optional institutional entry; typed scoped audit proposals | Browser OIDC entry/callback, onboarding and scoped audit/receipt services remain pending. |

[Operation status](BACKEND_HANDOFF.md) · [Readiness and verification](PRODUCTION_READINESS.md)

## Phase 15 connected workflow

| Persona and pain | Use case / backlog | Screen and implementation | Acceptance evidence |
|---|---|---|---|
| Kamau, PP-2 | UC-1/2, TRE-02/03/04/15 | S-03/S-03e/S-04/S-04e, `UploadDataset`, `IntakePage`, typed multipart | Native chooser, different file reports, corrected upload with distinct object, explicit conflict and backend-shaped receipt |
| Kamau, PP-3/5 | UC-3/4/5, TRE-05/06/07 | S-05/S-06, dictionary and preparation | Required definition, blocked failed check, simulated Processing and AnalysisReady or ProcessFailed |
| Kang, PP-4 | UC-6, TRE-09/10 | Standalone discovery, S-07, S-08/S-08e | Discovery with no project, empty project, metadata without rows, submitted request |
| Okoro, PP-4 | UC-7, TRE-11/18 | S-09/S-09b/S-09e, queue and activity | Exact assigned request, distinct decisions, denial reason, scoped notifications and repeat-decision guard |
| Kang, PP-1/4 | UC-8/9/10, TRE-12/13a/14/19 | S-10/11/12, view, chart, download | Actual uploaded synthetic source, two project scopes, full filtered count beyond first page, download history and denied download coverage |

Standalone discovery, inline project creation and contribution filters are Phase 15 extensions informed by the user matrix. [Functional UX review](FUNCTIONAL_UX_REVIEW.md)

## Scoped audit and provenance

| ID | Source | Scope | Implementation and evidence |
|---|---|---|---|
| R28 | TRE-03 / PP-2 / UC-1; A3/A4/A6; TRE-04 and TRE-05/06/07 context | Coordinator S-03–S-06, with proposed read-only dataset tab | Intake receipt/provenance and activity; synthetic state ordering and intercepted-HTTP receipt/error cases in `audit.spec.ts`. |
| R29 | TRE-10/11 / PP-4 / UC-6/7; A5/A7 | Researcher S-08 and scoped custodian S-09b/S-09e | Submission and decision information, actor and reason; simulated approval and denial coverage in `researcher.spec.ts` and `audit.spec.ts`. |
| R30 | TRE-12/14 / PP-1/4 / UC-8/10; A3/A4 and charter pp. 15–16 | Researcher S-10/S-12; proposed personal and download history | Scoped activity, receipt presence/absence, and source-backed verification only. Browser and bundle safeguards; backend audit evidence pending. |
| R31 | TRE-20 / PP-4; charter pp. 4–5 | Later audit-log viewer | Shared table reusable. System-wide viewer and expanded permissions deferred. |

## Phase 13 coverage additions

| ID | Requirement | Scope and source | Implementation | Verification |
|---|---|---|---|---|
| R24 | Institutional sign-in, restricted and suspended session presentation, recovery delegation | TRE-01, Charter p. 9, MVP p. 13, Prototype pp. 2–4; status extension is Phase 13 | `app.tsx`, `api/http.ts` | `onboarding.spec.ts`, `http-adapter.spec.ts`; live IdP pending |
| R25 | Role-specific account application, affiliation, invitation and acknowledgement | Phase 13 §§4–5, proposed | `accounts.tsx`, `account-validation.ts` | Researcher, clinical coordinator and invite/rejection tests; policy and API pending |
| R26 | Email verification, resend and institutional status, requested vs assigned role | Phase 13 §§6–7, proposed | `accounts.tsx`, `api/accounts.ts`, `api/mock-accounts.ts` | Pending, invalid, successful verification, simulated approval/rejection, suspended and protected-route tests |
| R27 | Profile limited edits; no account-admin role; demo exclusion | Phase 13 §§8–10, 12–14, proposed | `accounts.tsx`, `api/index.ts` | Profile and production bundle checks; identity contract and admin policy pending |
| R19/R20 update | Coordinator S-03–S-06 and custodian S-09/S-09b/S-09e | Existing MVP, Charter pp. 8–16, Prototype pp. 2–4 | `workflow-pages.tsx`, typed workflow adapters | Synthetic intake, local terms, preparation and dataset denial tests; live storage, preparation, review scope and audit pending |

Page numbers are PDF pages. **Charter** is Assignment 2 Charter and Sprint Plans. **MVP** is TRE-MVP. **Prototype** is Prototype Flow and Traceability. **Design** is the Frontend Design and Implementation Plan. **AGENTS** cites local instruction sections. See the [role matrix](ROLE_PERMISSION_MATRIX.md) for ownership and the [QA report](QA_TEST_RESULTS.md) for evidence. A dash means the source assigns no applicable ID.

| Req. | Requirement and source | Persona | PP | UC | TRE | Screen | Implementation file(s) under frontend/src | QA case / test status | Classification and remaining dependency |
|---|---|---|---|---|---|---|---|---|---|
| R01 | Session gate, direct URLs, logout, expiry and recovery. Charter p. 9, MVP pp. 4, 13, Design pp. 2, 4, 6 | All | PP-4 | — | 01 | S-01/b/c | app.tsx, api/http.ts | QA-01/18/21 (Pass) | Implemented using simulated backend behavior; real IdP and session required. |
| R02 | Role-specific navigation, identity, restriction and guarded role homes. Charter pp. 6, 9, Prototype pp. 2–4, Design p. 2, User Matrix pp. 1–2 | All | PP-4 | — | 01 | S-01/b/c | app.tsx, roles.ts | QA-01/16/21 (Pass) | Implemented and frontend-tested; confirm live role claims. |
| R03 | Demo-only selector, separated adapters, absent API failure, production exclusions. AGENTS §§15–17, Design pp. 6–7 | All | PP-4/5 | — | 01 | S-01/b/c | api/index.ts, api/mock.ts, api/http.ts | QA-18/23 (Pass) | Implemented and frontend-tested; environment routing still needs staging. |
| R04 | View/create project, required name, ownership and project context. Charter p. 14, MVP p. 9, Prototype p. 3, Design p. 3 | Kang | PP-4 | UC-6 | 09 | S-07 | catalogue.tsx, app.tsx | QA-02/17 (Pass) | Implemented using simulated backend behavior; confirm ownerId and visibility. |
| R05 | Catalogue search, sorting, status filter, counts and permission-aware row actions. AGENTS §§10–11, Design pp. 2–3 | Kang | PP-1/4 | UC-5/6 | 07/09/10 context | — | catalogue.tsx, ui.tsx | QA-03/15 (Pass) | Implemented and frontend-tested; multi-page production catalogue semantics pending. |
| R06 | Metadata, source/attribution, restrictions and version where returned, safe field dictionary and accepted translations. MVP pp. 2–3, Charter pp. 14–16, AGENTS §11, Design pp. 3–4 | Kang/Kamau | PP-1/3 | UC-5 | 07/08 | S-06 input; no distinct researcher ID | catalogue.tsx, api/http.ts | QA-03/20 (Pass) | Implemented using simulated backend behavior; live metadata and allowed fields unverified. |
| R07 | Require purpose and benefit and associate request with project/dataset. Charter p. 14, Prototype p. 3, Design p. 3 | Kang | PP-4 | UC-6 | 10 | S-08/S-08e | catalogue.tsx, api/mock.ts | QA-04 (Pass) | Implemented using simulated backend behavior; server validation pending. |
| R08 | Submitted/pending, approved/denied, visible reason, decision notification. Charter pp. 14–16, Prototype pp. 3–4, Design pp. 2–3 | Kang/Okoro | PP-4 | UC-6/7 | 10/11/18 | S-08/S-09b | catalogue.tsx, app.tsx, api/mock.ts | QA-05 (Pass) | Implemented using simulated backend behavior; live decision and async notification pending. |
| R09 | Scope approval to researcher/project/dataset and analysis-ready state; owner cannot bypass. MVP pp. 6–10, Charter pp. 15–16, Design pp. 2, 4 | Kang | PP-1/4/5 | UC-8 | 12 | S-10 | explore.tsx, api/mock.ts | QA-06/17 (Pass) | Implemented using simulated backend behavior; direct API enforcement blocked. |
| R10 | Read-only table, dynamic columns, selection/deselection, dictionary, safe fields and missing values. MVP pp. 5–8, Charter pp. 15–16, Design p. 4, AGENTS §12 | Kang | PP-1/5 | UC-8 | 12 | S-10 | explore.tsx, api/analysis.ts, api/http.ts | QA-07/20 (Pass) | Implemented and frontend-tested; server safe projection still needs acceptance. |
| R11 | Numeric, categorical and date filters, simultaneous filters, active filters, counts and pagination bounds. Design p. 4, MVP pp. 6–8, AGENTS §12 | Kang | PP-1 | UC-8 | 12 | S-10 | explore.tsx, ui.tsx, api/analysis.ts | QA-07/08 (Pass) | Implemented using simulated backend behavior; live operators, null policy and paging pending. |
| R12 | Loading, empty, clear, retry and authorization error presentation. Charter p. 16, Prototype pp. 3–4, Design pp. 4, 7 | Kang | PP-1 | UC-8 | 12/19 | S-10/S-10e | explore.tsx, ui.tsx, app.tsx | QA-08/09 (Pass) | Implemented and frontend-tested; agree live error envelope. |
| R13 | AnalysisView persisted through pagination and passed to chart. MVP pp. 6–9, Charter p. 16, Design pp. 4–5 | Kang | PP-1 | UC-8/9 | 12/13a | S-10/S-11 | explore.tsx, charts.tsx | QA-07/10/11 (Pass) | Implemented using simulated backend behavior; real IDs and view lifecycle pending. |
| R14 | Bar and chronological line values, full filtered aggregation, axis type validation, empty results, filter refresh and column synchronization. Charter pp. 15–16, Design pp. 5, 7, AGENTS §13 | Kang | PP-1 | UC-9 | 13a | S-11 | charts.tsx, explore.tsx, api/analysis.ts | QA-10/11 (Pass) | Implemented and frontend-tested against fixture-derived totals; live aggregation, dates and grouping still need integration. |
| R15 | Eligibility and scoped denial, no file for pending/denied/403, clear success/failure and simulation description. Charter pp. 15–16, Prototype pp. 3–4, Design p. 5 | Kang/Okoro | PP-4/5 | UC-10 | 14 | S-12/S-12e | download.tsx, api/mock.ts | QA-12 (Pass) | Implemented using simulated backend behavior; live policy still pending. |
| R16 | Download only from authorized service response, never direct browser CSV export, show confirmed audit only with evidence. MVP p. 13, Charter pp. 15–16, Design pp. 5–7 | Kang/Okoro | PP-4/5 | UC-10 | 14 | S-12/S-12e | api/http.ts, download.tsx | QA-19/23; live QA-13 blocked (Pass) | Implemented and frontend-tested with intercepted HTTP; server decision and audit remain blocked. |
| R17 | Keyboard, visible focus, labels, contextual menus, scroll and chart resizing. AGENTS §§17–18, Design pp. 4–7, Phase 12 brief §7 | Kang | PP-1 | UC-8/9 | 12/13a/19 | S-07–S-12 | app.tsx, catalogue.tsx, explore.tsx, styles.css | QA-01/10/14/21/22 (Pass) | Implemented and frontend-tested for tested interactions. Broader assistive-technology coverage remains outside this pass. |
| R18 | Desktop reference fidelity, readable tables, links and browser errors, narrow workspace. AGENTS §§7, 18, Design pp. 2–5, Phase 12 brief §7 | Kang | PP-1 | UC-8/9 | 12/13a | S-07–S-12 | styles.css, app.tsx | QA-01/03/15/22 (Pass) | Implemented and frontend-tested at the listed widths; scope follows the reference workflows. |
| R19 | Coordinator vault upload, check, local terms and prepare. MVP pp. 2–7, 10–13, Charter pp. 8–14, Prototype pp. 2–3 | Kamau | PP-2/3/5 | UC-1–5 | 02–08/15 | S-03–S-06 + edge states | roles.ts, app.tsx (route reservations) | Phase 13 onboarding suite; QA-24 live evidence blocked | Frontend implemented using simulated backend behavior; live data, checks and preparation pending. |
| R20 | Custodian scoped queue, approve/deny form and required denial reason. Charter pp. 13–16, Prototype pp. 3–4, Design p. 2 | Okoro | PP-4 | UC-7 | 11/18 | S-09/S-09b/S-09e | roles.ts, app.tsx (route reservations) | Phase 13 onboarding suite; QA-24 live evidence blocked | Frontend implemented using simulated backend behavior; real review scope and audits pending. |
| R21 | Backend identity, role/scope, protection of original/identifier fields, decisions, download and real audit. MVP pp. 6, 10–14, Charter pp. 9, 14–16 | All | PP-2/4/5 | UC-1/4/7/8/10 | 01/03/06/11/12/14/18 | S-01/S-06/S-09b/S-10/S-12 | HTTP adapter integration surface | QA-13/24/25 blocked | Blocked by backend integration; require deployed services and independent audit evidence. |
| R22 | Real staging walkthrough, CI and PO acceptance. Charter pp. 7–10, 14–16, Design pp. 7–8 | All | PP-1–5 | UC-1–10 | 16/17 and core | S-01–S-12 | — | QA-26 blocked | Blocked by backend integration and staging/PO access. |
| R23 | Scatter/pie and later audit viewer, joins, saved dashboards, autoscaling. Charter pp. 4–5, 15, Design pp. 1, 5 | Kang/Okoro | PP-1/4 | UC-9 | 13b/20–23 | S-11 stretch | — | Out of scope | Outside my assigned scope for this acceptance pass. |

The Persona Worksheet pp. 1–5 and Business Model Canvas p. 1 inform user goals and attribution. The modeling assignment pp. 1–6 governs modeling deliverables. These sources do not add distinct researcher actions beyond the committed workflow. Supplementary lecture decks, separate reflection and clickable prototype HTML remain unavailable. No mandatory in-scope browser workflow was omitted from the acceptance inventory. Source documents and third-party screenshots remain local.
