# Role and permission matrix

## Phase 16 verified adapter scope

The normal browser session presents only assigned researcher, coordinator or custodian roles from FastAPI `/auth/me`. Contributor ownership and dataset grant checks in frontend navigation are usability controls. The source-confirmed backend currently returns a custodian role-wide DAR list and broad dataset metadata. Assigned review portfolios, coordinator ownership enforcement, project-scoped analysis dictionaries and narrowly scoped audit reads remain staging dependencies. The frontend does not call the role-wide audit ledger or administrator/token endpoints. [Backend handoff](BACKEND_HANDOFF.md)

## Phase 15 workflow boundaries

| Role | Visibility and controls | Gate |
|---|---|---|
| Coordinator | Own contributed dataset list, CSV upload, check report, local terms, preparation, authorized dictionary and dataset activity | Assigned role plus backend contribution scope. Only checked datasets with resolved required terms can be prepared. |
| Researcher | Platform discovery and permitted metadata before project creation. Own or authorized project relationships, requests, analysis and activity | Discovery eligibility is separate from project access. Each analysis or download request requires the exact approved project/dataset grant and AnalysisReady. |
| Custodian | Assigned pending, approved and denied requests, detail, decision and request history | Assigned review scope. Require a reason for denial and reject repeat decisions. No raw data access. |

Demo role switching and clean reset are local development controls. Authentication and account review still determine the assigned production role. TRE-20 remains deferred.

Phase 13 replaced the Phase 11 route reservations with coordinator intake and custodian dataset review interfaces. Coordinator navigation adds **Upload**, and custodian navigation adds **Review Queue**. The flows run against local simulation and provisional HTTP contracts. Every role can view the session-bound profile. Account requests express a proposed role. Only an approved session supplies an assigned platform role. Custodian dataset decisions remain separate from the proposed account review staff functions. See the [verification policy](ACCOUNT_VERIFICATION_POLICY.md).

## Confirmed MVP roles

The A1 context and A5 domain model, Assignment 2 Charter and Sprint Plans, and Prototype Flow and Traceability identify three platform roles. The User Group List and User Matrix describes audiences such as academia, industry, health programs and platform support. Those categories inform product design. The persona worksheet gives those audiences research and governance context. The three modeled roles govern this frontend.

| Platform role | Pages and navigation in this frontend | Confirmed MVP actions and project scope | Backend authorization required | Traceability and ownership | Status |
|---|---|---|---|---|---|
| Researcher (Dr. Ezer Kang) | Shared sign-in and Home, Projects, Datasets, Access Requests, Explore and Charts. Dataset details, dictionary, request and governed download open in project context. | Create and own a project, open authorized projects, read allowed metadata, submit purpose and benefit and inspect request status. Explore, chart and request governed download for a specific approved project and dataset. | Verify session and role, project relationship, approved access for the user/project/dataset, readiness, safe field projection and download eligibility. Enforce audit requirements server-side. | S-01b / TRE-01, S-07 / TRE-09, S-08/S-08e / UC-6 / TRE-10, S-10/S-10e / UC-8 / TRE-12/19, S-11 / UC-9 / TRE-13a, S-12/S-12e / UC-10 / TRE-14. Manushi owns Explore/chart UI, Playwright, acceptance and sprint-review QA. The design draft proposes governed-download integration for Manushi and lists project/request ownership as shared and subject to confirmation. | Implemented in demo; live API/staging pending. |
| Clinical coordinator (Dr. Amina Kamau) | Shared sign-in and Coordinator Home. Upload navigation and four guarded screens for upload, check, local terms and prepare. | Submit study data, see checks, document local terms and access permitted preparation status. The documented coordinator workflow concerns the datasets the coordinator is authorized to contribute or manage. | Verify coordinator identity and dataset scope, validate upload and shape, enforce write-once storage, audit original upload, check required term definitions and protect raw data. | S-01 / TRE-01, S-03 / UC-1 / TRE-02/03/15, S-04 / UC-2 / TRE-04, S-05 / UC-3 / TRE-05, S-06 / UC-4/5 / TRE-06/07 with TRE-08 translation dependency. Anu explicitly owns S-03 upload UI in the charter and leads coordinator/light frontend work. Adeoluwa owns process/access APIs and audit models. Jibek owns storage and de-identification worker. Phase 13 assigns the frontend to Manushi and data-related work to Anu. | Implemented through a local simulation and provisional HTTP adapter. Live API and staging pending. |
| Data custodian (Daniel Okoro) | Shared sign-in and Custodian Home. Review Queue navigation and guarded review queue and detail screens. S-09e is a validation state of the review form. | See requests within assigned scope, review requester/project/dataset/purpose/benefit and approve or deny. A denial requires a reason. Decision audit and researcher notification are server-side responsibilities. | Verify custodian role and review scope, enforce allowed transitions and denial reason, record decision and dispatch notification asynchronously. | S-01c / TRE-01, S-09/S-09b/S-09e / UC-7 / TRE-11 and TRE-18 notification. Adeoluwa owns access APIs and audit models. Phase 13 assigns the custodian frontend to Manushi. | Implemented through a local simulation and provisional HTTP adapter. Live API and staging pending. |

## Project relationships and data access

- Platform role comes from the authenticated session. Project owner or PI describes a relationship to an individual project. A5 models project ownership. The UI shows “Project owner” only when the server reports an `ownerId` matching the session user ID. It does not infer ownership from being able to open a project.
- The backend controls which projects and datasets a researcher may see. Membership, if supported, is a project relationship. The current project-list response provides visibility without assigning a membership label. The available requirements do not define membership-management screens or a membership hierarchy.
- Ownership does not unlock restricted data. Access remains user-, project- and dataset-scoped. An approved dataset in one project can still be pending in another project owned by the same researcher. Analysis requires `AnalysisReady`, and exports also require an affirmative server eligibility decision at release.
- The route guard, navigation and hidden actions only shape what appears in the frontend. Demo checks exercise local presentation. Live authorization needs staging API verification.

## Scoped activity

Scoped activity visibility uses the same approved roles. Coordinators can view activity and provenance for an authorized dataset. Researchers can view their own request/decision and download history plus authorized provenance. Custodians can view submission and decision history for a request in their assigned review scope. Receipt verification depends on server authorization. See [audit and provenance](AUDIT_AND_PROVENANCE.md).

## Future or outside this release

TRE-13b scatter/pie, TRE-20 audit-log viewer, multi-dataset joins, saved chart dashboards, platform administration and project member management have no Phase 11 routes or actions. Any new global role or project membership capability needs an agreed product requirement, API contract and ownership.
