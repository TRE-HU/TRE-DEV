# TRE-QA handoff

Use `feature/inner-pages-redesign` with original integrated baseline `970269fe69d8a69e3e28f43ba1f4fac9a10b1525`. Phases 18–21 cover all 27 authenticated inventory rows across researcher, coordinator, custodian and shared profile. Phase 22–23 verified the approved work. The current recommendation is frontend delivery to QA. Formal security and staging QA remain open.

## Verification baseline

- 49 full Playwright, 18 visual Playwright, 14 unit tests and one production bundle guard passed. Type-check, lint and build passed. 18 visual instances overlap the full suite.
- Use the existing Playwright test-only Vite configuration, disposable browser contexts and ports 4175–4177. Use installed Chrome or the configured executable. The two contract intercept origins have explicit same-origin settings. The demo origin uses the in-memory adapter. Synthetic CSRF fixture values belong only to Playwright.
- The existing local backend smoke passed with the production SPA, development identities, isolated SQLite and vault, and strict CSRF enabled. It issued a real local authorized CSV and verified the download receipt. [Exact commands and results](FINAL_REGRESSION_REPORT.md)

## Open integration and release questions

| Finding and original trace | Existing behavior and evidence | Severity and release decision | Ownership |
|---|---|---|---|
| PR #13, R19/R21, UC-4/5, TRE-06–08, A6 | Frontend displays identifier classifications and existing prepare/process actions. Isolated normal-path processing passed. The UI provides no audited unmarking flow, explicit required reprocess state after a mark change, or last-good-copy failure indicator. Backend services implement audited unmarking, column dropping and last-good-copy preservation. | High for identifier and data-integrity assurance. Frontend visual delivery can proceed. Require backend behavior verification for formal security QA and production. If release requires coordinators to manage identifier changes through the UI, the missing controls also block that workflow. | Frontend/QA and dataset/backend owners |
| PR #14, R08/R20/R29, UC-6/7, TRE-10/11/18 | List and separate title lookup drive the frontend detail. Queue can fall back to a project ID. The real isolated smoke approved and granted download. Requester download intent has no distinct display, and the adapter does not use single-request retrieval. | Medium for current visual scope. High for release if reviewing requested export intent is a required policy decision. Formal QA must reconcile intended policy and verify role visibility. | Frontend/QA and access governance/backend owners |
| Activity and receipts, R28–R31/R21, QA-13/24/25 | Unit tests cover frontend analysis/role/answer rules. Browser fixtures cover history ordering, filters and scope. One isolated authorized attachment had a confirmed server receipt. Populated stage histories and cross-scope receipt enforcement remain open. | High for security and governance sign-off. Require scoped event/receipt verification and audit integrity evidence before production. | Frontend/QA and audit/governance owners |
| Institutional identity, R01/R02/R24–R27 | Development sign-in and logout passed. Guest visual states and isolated account lifecycle fixtures passed. | High release gate. Confirm institutional OIDC, account and role policy, email delivery, session expiry/logout and CSRF on deployed origins. | Identity/backend and formal QA |
| Frontend accessibility and browser coverage, R17/R18 | Chrome, sampled semantics, contrast, keyboard, desktop split and 320 CSS px reflow passed. | Formal QA should cover assistive technology, actual zoom, browser matrix and touch with the original plan. | Frontend/QA |

## Required staging verification

1. Use authorized role accounts and synthetic data. Verify direct URL and API authorization across coordinator, researcher, unrelated researcher and custodian. Verify institutional session expiry, redirects, logout and account state transitions.
2. Exercise the A6 transitions for Uploaded, Checked, CheckFailed, Processing, AnalysisReady and ProcessFailed, with original retention, overwrite rejection and analysis-copy protection. Verify marked fields stay excluded, audited unmarking and required reprocessing, last-good recovery, and approved translation integrations and privacy.
3. Exercise grant and denial, eligibility per project and researcher, requester intent and custodian decision as separate concepts, notification delivery and decision history. Confirm purpose, reason, actor and timestamp for the appropriate audience.
4. Exercise typed filters, pagination, cohort suppression and full-view chart aggregation. Confirm authorized attachments and denied cases against staging policy. Verify dataset, request, project and personal activity scopes, receipt lookup and release audit requirements.
5. Record formal staging results and product acceptance in the existing process. [Original QA plan](../QA_TEST_PLAN.md) · [Role matrix](../ROLE_PERMISSION_MATRIX.md) · [API contract](../API_CONTRACT.md) · [A6](../../models/A6-state.md) · [Acceptance matrix](FRONTEND_ACCEPTANCE_MATRIX.md) · [Evidence](screenshots/README.md)
