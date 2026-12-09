# TRE final local QA report

December 8, 2026 · isolated TRE-DEV/main retest at `e6eb1b183c8422a96e6ead0c12876a31904c4b8c`

**Decision.** Conditional local QA acceptance for submission. The updated revision passed the combined backend suite and its configured coverage gate. The targeted coordinator browser check confirmed yes/no translation persistence and reproduced the required field-translation gap. Formal deployed TRE-QA and production acceptance remain pending.

| Gate | Result |
|---|---|
| Backend regression | **92/92**, **94.27% combined** against the configured **85%**, and **971/1,118 branches (86.85%)**. The earlier 55-, 62-, 82- and 86-test runs remain archived. [Targeted retest evidence](evidence/ASSIGNMENT3_EXECUTION.md#ade-fix-retest) |
| Security controls | Local evidence covers authentication, role and ownership boundaries, strict CSRF, explicit CORS, 429 and 413 handling, cross-owner idempotency 409, cohort suppression, CSV safety, translation privacy, governed exports, and production startup guards. Application audit evidence includes the new rejected-review regression. Independent ledger integrity, retention and alerting remain pending. |
| A6 and UC-5 | The six A6 states are present. First-run failure is terminal. Prepare records a flag before processing. Only the owning coordinator or admin can prepare. Identifier changes withdraw access until a new Prepare/Process cycle. Failed reprocessing from AnalysisReady preserves the previous analysis reference. |
| Frontend | The `e6eb1b1` production build passed. A strict-CSRF browser check saved a yes/no translation. The submitted field-label suggestion could not be accepted through the tested coordinator screens. The bundle guard, 14 unit tests, full FastAPI smoke, 49 Playwright cases and 18 visual cases are historical. [Current browser evidence](evidence/ASSIGNMENT3_EXECUTION.md#coordinator-browser-check) |
| Confirmed gaps | A2 graphics and A6 omit current actor, guard, and reprocessing details. Coordinator identifier-edit and failure-recovery presentation and custodian requester download-intent presentation remain incomplete. Upload OpenAPI omits the cross-owner idempotency 409. The initial test run reached a default local SQLite path during app startup. The evidence run explicitly isolated that path. |

Promotion to TRE-QA was pending in the supplied repository context. Deployed institutional OIDC, AWS account isolation, PostgreSQL, MinIO, WORM, TLS, independent audit integrity and production acceptance were unavailable. Track deployment evidence and the release decisions on workflow gaps in the sign-off.

The original Assignment 3 plan has **53 passed, 2 failed, 11 partial and 5 blocked** cases out of 71. S2-SEC-03 is now Passed locally. S2-UT-06 and S2-IT-05 still fail the required-translation prerequisite. The changed-module and critical branch gates, CI security gates and staging acceptance remain open. All 25 distinct backend package/advisory pairs have proposed triage, including one publisher-rated Critical advisory. [Assignment compliance](ASSIGNMENT_COMPLIANCE_REPORT.md) · [Branch verification](BRANCH_COVERAGE_VERIFICATION.md) · [Security tooling](SECURITY_TOOLING_RESULTS.md)

[Test results and requirement mappings](QA_TEST_RESULTS.md) · [OWASP matrix](OWASP_COVERAGE_MATRIX.md) · [State verification](STATE_MACHINE_VERIFICATION.md) · [Defect register](DEFECT_REGISTER.md) · [Sign-off](QA_SIGN_OFF.md)
