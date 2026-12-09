# QA execution and requirements traceability

December 8, 2026 · isolated TRE-DEV/main retest at `e6eb1b183c8422a96e6ead0c12876a31904c4b8c`

**Passed** means the cited assertion or local scenario ran successfully. **Failed** means an observed requirement mismatch. **Partially verified** means some required behavior has evidence. **Not tested** means the check was available but lacked current execution. **Blocked** means the target, service, or prerequisite was unavailable. **Not applicable** is limited to work deferred from this acceptance scope.

## Backend execution

The `e6eb1b1` isolated run collected and passed **92 tests** with **0 failures, skips or errors** and one Starlette/AnyIO deprecation warning. The configured combined coverage gate passed at **94.27%**. Coverage.py measured **971/1,118 branches (86.85%)**, with 147 missing. The run used the merged upstream and supplemental tests. The targeted API and browser probes were outside the pytest count. [Targeted retest evidence](evidence/ASSIGNMENT3_EXECUTION.md#ade-fix-retest) · [Branch verification](BRANCH_COVERAGE_VERIFICATION.md)

### Archived baseline at `9aeb9b1`

HEAD was verified before testing. No separate Python or pytest process was visible before launch. The first full run used `python.exe -m pytest --cov=app --cov-branch --cov-report=term-missing -v` with a unique `COVERAGE_FILE` and returned 55 passes and 90.51%. While examining isolation, QA verified that `test_env` overrides SQLite and local storage per case, but several standalone lifespan tests invoke the global engine. The initial run reached the default repository-local SQLite path. The second full run isolated the global engine, default storage, fixture directories, coverage file, and pytest cache. The suite uses synthetic identities/data, local or in-memory storage, and mocked S3 and OIDC at the relevant test boundaries.

The evidence run used the existing Windows virtual environment from `backend/`.

```powershell
$qaRoot = Join-Path ([System.IO.Path]::GetTempPath()) ('treqa-9aeb9b1-pytest-' + [guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $qaRoot -ErrorAction Stop | Out-Null
$env:TRE_ENVIRONMENT = 'test'
$env:TRE_DATABASE_URL = 'sqlite:///' + ((Join-Path $qaRoot 'lifespan.sqlite3') -replace '\\','/')
$env:TRE_STORAGE_BACKEND = 'local'
$env:TRE_LOCAL_STORAGE_DIR = Join-Path $qaRoot 'storage'
$env:COVERAGE_FILE = Join-Path $qaRoot '.coverage'
& 'C:/Users/manus/.venvs/tre-backend/Scripts/python.exe' -m pytest --cov=app --cov-branch --cov-report=term-missing --basetemp (Join-Path $qaRoot 'fixtures') -o ('cache_dir=' + (Join-Path $qaRoot 'cache')) -vv
```

| Collected | Passed | Failed | Skipped | Errors | Coverage | Threshold |
|---:|---:|---:|---:|---:|---:|---|
| 55 | 55 | 0 | 0 | 0 | **90.51%** | **85%, passed** |

Coverage.py reported 3,800 statements, 238 missed statements, 1,108 branch opportunities and 200 partial branches. `processing.py` rounded to 90%, `datasets.py` to 97%, and `audit.py` to 90%. The run exited 0 in 36.73 seconds with one upstream Starlette/AnyIO deprecation warning. It used Windows Python 3.13.4, pytest 8.3.4, pytest-cov 6.0.0, and the configured threshold and two existing coverage omissions. [Coverage configuration](../../backend/pyproject.toml) · [Fixtures](../../backend/tests/conftest.py) · [App lifespan](../../backend/app/main.py)

Sanitized excerpts from the completed run preserve the collection and result lines, the Prepare test results, and the terminal coverage table. [Pytest and coverage evidence](evidence/PYTEST_AND_COVERAGE.md)

| Existing module | Passes |
|---|---:|
| `test_answer_translations.py`, `test_coverage_and_edge_cases.py`, `test_dar_details.py` | 7, 6, 4 |
| `test_handoff_alignment.py`, `test_identifier_marks.py`, `test_prepare_gate.py` | 6, 4, 2 |
| `test_security_hardening.py`, `test_spa_serving.py` | 7, 3 |
| Sprint 1 intake, Sprint 2 governance, Sprint 3 analysis and Airlock | 7, 6, 3 |

A separate disposable TestClient probe against the checked-in app passed six control checks. Explicitly configured CORS returned 200 for the permitted origin and 400 with no allow-origin header for an unrelated origin. Strict CSRF returned 403 with either the token header or cookie absent and accepted matching tokens with a valid synthetic upload. An injected service failure yielded `ProcessFailed`, with Prepare and Process retries returning 409. `CheckFailed` also rejected both actions with 409. A file one byte above the configured limit returned 413 on the primary dataset upload route. Production app construction rejected an HTTP translation endpoint. The same probe confirmed that the runtime OpenAPI document declares `Idempotency-Key` and omits a 409 response. The first probe used a CSV missing required columns as its positive fixture. The corrected fixture retained the response and state assertions. Probe results are separate from pytest counts and coverage. [Supplemental probe evidence](evidence/SUPPLEMENTAL_PROBES.md)

## Assignment 3 supplemental execution

The initial assignment audit passed **62** backend tests at **90.79% combined** and **80.05% branch-only**. The local closeout added 20 test cases and passed **82/82** with **0** failures, skips or errors. Combined coverage was **93.85%** against the configured **85%**. Actual branch-only coverage was **950/1,108 (85.74%)**. The application revision remained `9aeb9b1`. S2-SEC-02 moved from Partial to Passed. The six cases that require PostgreSQL/MinIO stayed Partial. [Original plan and results](ORIGINAL_TEST_PLAN_EXECUTION_MATRIX.md) · [Closeout execution](evidence/ASSIGNMENT3_EXECUTION.md#local-closeout) · [Branch verification](BRANCH_COVERAGE_VERIFICATION.md)

Four final-delivery tests cover the maintenance-deletion race, OIDC-mode suppression of development login and verification headers, rejected browser login with audit, and forwarding-list address selection. All four passed in isolation. The full test-only rerun collected and passed **86**, with **0 failures, skips or errors**, **94.23% combined** against the configured **85%**, and **961/1,108 (86.73%) branch-only**. The 71 original case statuses stayed at **52 Passed, 3 Failed, 11 Partial and 5 Blocked**. [Final delivery rerun](evidence/ASSIGNMENT3_EXECUTION.md#final-delivery-rerun)

## Frontend verification

At `e6eb1b1`, the production build passed. Chrome used real loopback FastAPI, strict CSRF and a temporary SQLite database and local vault. The coordinator saved `Ndiyo` as `Yes` through the translation dialog. The API confirmed persistence. The pending dictionary field-label suggestion had no accept control on the tested screens, and pressing Prepare returned 200 while the field stayed unaccepted. [Current browser evidence](evidence/ASSIGNMENT3_EXECUTION.md#coordinator-browser-check)

### Archived frontend verification at `9aeb9b1`

TRE-QA initially lacked `node_modules`. The TRE-DEV and TRE-QA tracked lockfiles had the same SHA-256. Dependencies were copied into TRE-QA's ignored `frontend/node_modules`, and `npm.cmd ls --depth=0` passed there. The work used the TRE-QA sources and generated its own ignored `frontend/dist`. The restricted build initially failed when esbuild could not read its config path. The authorized rerun passed.

| Archived command in `frontend/` | Result and scope |
|---|---|
| `npm.cmd test` | 14 passed. Analysis, roles, and answer handling. |
| `npm.cmd run build -- --config tests/vite.config.ts` | TypeScript and production Vite build passed. The test Vite config isolates local environment files. The build used the FastAPI profile, same-origin `/api/v1`, `/api/v1/auth/login`, and the `tre_csrf` cookie name. |
| `npm.cmd run test:production` | 1 bundle guard passed. |
| `node tests/integration/local-backend.mjs` | 1 browser workflow passed. The production SPA and real FastAPI ran on loopback with temporary SQLite and a temporary local vault, development identities, and strict CSRF. Health and `/api/info` confirmed the instance and configured SHA. The workflow verified guest sign-in presentation, coordinator upload and dimensions, Prepare then Process to AnalysisReady, researcher discovery and project request, custodian approval with grant, Explore, chart, CSV attachment, and server receipt verification. The owned service shut down and the temporary smoke resources were removed. |

The full 49-case Playwright suite, 18-case visual subset and assistive-technology checks were not rerun. The original frontend findings and historical runs remain available. [QA plan](../frontend/QA_TEST_PLAN.md) · [Historical results](../frontend/QA_TEST_RESULTS.md) · [Final acceptance review](../frontend/FINAL_ACCEPTANCE_REVIEW.md) · [Acceptance report](../frontend/phase-22-23/FRONTEND_ACCEPTANCE_REPORT.md) · [Regression report](../frontend/phase-22-23/FINAL_REGRESSION_REPORT.md) · [QA handoff](../frontend/phase-22-23/QA_HANDOFF.md)

## Original use cases and requirements

The November 4 Assignment 3 Sprint Test Plan is now included. The prior baseline mapping below predates its recovery. The execution matrix records the original case verdicts. Sprint case IDs below are linked to assertions identified in the checked-in tests. Suite-level comments alone do not establish a result for every ID in a range. [A2 use cases](../models/A2-use-cases.md) · [A3 textual cases](../models/A3-textual-use-cases.md) · [Traceability matrix](../frontend/TRACEABILITY_MATRIX.md) · [Sprint plan reference](../../backend/README.md)

| Original trace | Status | Current evidence |
|---|---|---|
| UC-1 Upload, UC-2 Check · PP-2 · R19/R28 · TRE-02/03/04/15 · S-03/S-04 | Passed locally | Sprint 1 `S1-IT-01`–`06` and `S1-RT-03` exercise upload/check, invalid shape, auth, overwrite and replay. The browser confirmed structural dimensions. [Sprint 1 tests](../../backend/tests/test_sprint1_intake.py) |
| UC-3 Document local term · PP-3 · R19 · TRE-05 · S-05 | Passed locally | `S2-UT-01/02`, `S2-IT-03` and local-term state guards verify required definitions and a blocker before preparation. [Sprint 2 tests](../../backend/tests/test_sprint2_governance.py) · [Hardening tests](../../backend/tests/test_security_hardening.py) |
| UC-4 Process/de-identify · PP-5 · R19/R21 · TRE-06 · S-06 | Partially verified | `S2-UT-03/04/05`, `S2-IT-01/04`, and identifier-mark cases passed. Local processing and withdrawal are covered. Coordinator identifier controls and deployed retention need evidence. [State verification](STATE_MACHINE_VERIFICATION.md) |
| UC-5 Prepare · PP-1 · R06/R19 · TRE-07/08 · S-06 | Passed locally for initial gating | The initial Prepare gate and coordinator scope passed. S2-UT-06 and S2-IT-05 still fail the required field-translation check. A2 actor and A6 guard documentation need reconciliation. [Current browser evidence](evidence/ASSIGNMENT3_EXECUTION.md#coordinator-browser-check) [Gate tests](../../backend/tests/test_prepare_gate.py) · [Defects](DEFECT_REGISTER.md) |
| UC-6 Request access · PP-4 · R04/R07/R08/R29 · TRE-09/10 · S-07/S-08 | Passed locally for core flow | `S2-IT-06/07`, DAR-detail tests and browser creation/submission passed. Backend persists optional download intent. [Sprint 2 tests](../../backend/tests/test_sprint2_governance.py) · [DAR tests](../../backend/tests/test_dar_details.py) |
| UC-7 Review request · PP-4 · R08/R20/R29 · TRE-11/18 · S-09 | Partially verified | S2-SEC-03 passed locally on `e6eb1b1`. The admin exception keeps S2-SEC-01 partial. Earlier browser approval and grant passed. Frontend download-intent display and deployed delivery or assignment policy remain open. [Original case verdicts](ORIGINAL_TEST_PLAN_EXECUTION_MATRIX.md) [Defects](DEFECT_REGISTER.md) |
| UC-8 Explore · PP-1 · R09–R13 · TRE-12/19 · S-10 | Passed locally for exercised scope | `S3-IT-03/04/05/06`, `S3-SEC-01` and local API tests verify permission, readiness and safe projection. The browser opened authorized results. [Sprint 3 tests](../../backend/tests/test_sprint3_analysis_airlock.py) |
| UC-9 Create chart · PP-1 · R13/R14 · TRE-13a · S-11 | Passed locally for exercised scope | `S3-UT-05/06`, `S3-IT-07`, `S3-SEC-02`, and the browser bar chart passed. Browser line and visual regression are historical. [Sprint 3 tests](../../backend/tests/test_sprint3_analysis_airlock.py) |
| UC-10 Download · PP-4 · R15/R16/R30 · TRE-14 · S-12 | Passed locally for exercised scope | `S3-IT-02/08`, `S3-SEC-05`, and receipt tests cover direct and Airlock decisions, revocation, permitted attachments and receipts. The browser verified one authorized direct download. [Sprint 3 tests](../../backend/tests/test_sprint3_analysis_airlock.py) · [Receipt tests](../../backend/tests/test_handoff_alignment.py) |

Additional original acceptance scope is tracked here.

| Original trace | Status | Current evidence and boundary |
|---|---|---|
| R01–R03 · QA-01/16/18/21/23 · TRE-01 | Partially verified | Seeded authentication, role checks and production bundle guard passed. Current deployed identity and session policy are blocked. |
| R05/R06/R10–R14 · QA-03/07–11/15/20/22 | Partially verified | Real catalogue/Explore/bar smoke plus backend safe views, filters and typed pagination. Full browser filter/error permutations, line rendering and layout coverage are historical. |
| R17/R18 · QA-14/15/21/22 | Not tested on this revision | Formal accessibility, keyboard, visual and viewport regression relied on the prior acceptance report. |
| R24–R27 | Partially verified | Backend account applications, invitations, verification, review and profile tests passed. Live IdP, credential delivery and account-policy acceptance are blocked. |
| R21/R28–R30 · QA-13/24/25 | Partially verified locally, blocked deployed | Browser and API checks provide artifact, activity and receipt evidence. Deployment and independent audit verification remain open. |
| R22 · QA-26 | Blocked | Requires promoted TRE-QA, its backing services and product-owner walkthrough. |
| R23/R31 · TRE-13b/20–23 | Not applicable to this release scope | The traceability matrix defers these functions. Where backend scatter cases ran, they do not establish deferred frontend acceptance. |
