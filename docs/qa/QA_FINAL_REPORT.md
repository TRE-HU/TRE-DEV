# TRE final local QA report

December 8, 2026 · `qa-preparation` · `9aeb9b195633f94b1e97995aeb8949a6916c4b24`

**Decision.** Conditional local QA acceptance for submission. The local candidate passed the backend suite, coverage gate, and integrated UC-5 browser workflow. Formal deployed TRE-QA and production acceptance remain pending.

| Gate | Result |
|---|---|
| Backend regression | Final delivery **86/86**, **94.23% combined** against the configured **85%**, and **961/1,108 branches (86.73%)**. Prior 55-, 62- and 82-test results are retained in the evidence. |
| Security controls | Local evidence covers authentication, role and ownership boundaries, strict CSRF, explicit CORS, 429 and 413 handling, cross-owner idempotency 409, cohort suppression, CSV safety, translation privacy, governed exports, and production startup guards. Application audit evidence passed for the asserted cases. Independent ledger integrity is pending. |
| A6 and UC-5 | The six A6 states are present. First-run failure is terminal. Prepare records a flag before processing. Only the owning coordinator or admin can prepare. Identifier changes withdraw access until a new Prepare/Process cycle. Failed reprocessing from AnalysisReady preserves the previous analysis reference. |
| Frontend | Current production build, bundle guard, 14 unit tests, and the existing real FastAPI browser smoke passed. The smoke used strict CSRF and synthetic fixtures and ended with an authorized CSV and verified server receipt. The earlier 49 Playwright and 18 visual results are historical. |
| Confirmed gaps | A2 graphics and A6 omit current actor, guard, and reprocessing details. Coordinator identifier-edit and failure-recovery presentation and custodian requester download-intent presentation remain incomplete. Upload OpenAPI omits the cross-owner idempotency 409. The initial test run reached a default local SQLite path during app startup. The evidence run explicitly isolated that path. |

Promotion to TRE-QA was pending in the supplied repository context. Deployed institutional OIDC, AWS account isolation, PostgreSQL, MinIO, WORM, TLS, independent audit integrity and production acceptance were unavailable. Track deployment evidence and the release decisions on workflow gaps in the sign-off.

The original Assignment 3 plan has **52 passed, 3 failed, 11 partial and 5 blocked** cases out of 71. The final delivery covered the dataset-disappearance guard, leaving the governance fallback as the only unmet measured critical arc. The changed-module and critical branch gates, original required-translation and denied-review audit behavior, CI security gates, and staging acceptance remain open. All 25 distinct backend package/advisory pairs have proposed triage, including one publisher-rated Critical advisory. [Assignment compliance](ASSIGNMENT_COMPLIANCE_REPORT.md) · [Branch verification](BRANCH_COVERAGE_VERIFICATION.md) · [Security tooling](SECURITY_TOOLING_RESULTS.md)

[Test results and requirement mappings](QA_TEST_RESULTS.md) · [OWASP matrix](OWASP_COVERAGE_MATRIX.md) · [State verification](STATE_MACHINE_VERIFICATION.md) · [Defect register](DEFECT_REGISTER.md) · [Sign-off](QA_SIGN_OFF.md)
