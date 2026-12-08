# Phase 19C regression stabilization

## Scope and evidence

The working branch is `feature/inner-pages-redesign` at `970269fe69d8a69e3e28f43ba1f4fac9a10b1525`. Phase 19A/B application changes and the Phase 18/19 evidence were present at the start. The original Phase 19 suite executed 48 instances, with 37 passed and 11 failed. Its original records remain in the [verification report](VERIFICATION_REPORT.md).

Reviewed Playwright assertions, screenshots and sanitized request summaries from failure traces against the [QA plan](../QA_TEST_PLAN.md), [traceability matrix](../TRACEABILITY_MATRIX.md), and [Phase 18 regression plan](../phase-18/REGRESSION_PLAN.md). The ten verification-related traces showed API GETs and zero outgoing API writes, consistent with a synchronous client rejection before the test's write intercept. The demo trace contained zero API requests. No trace contents, authentication material or cookies are included here.

## Original failure inventory and comparison

Baseline means archived source at `970269f` with its original tests. Candidate before means the equivalent archive with Phase 19A/B source and mobile coverage overlaid before the Phase 19C fixture corrections. Both used the same pinned test-server configuration, installed dependencies and Chrome, test data, desktop projects and worker count. `1440` and `1920` below denote Playwright projects `desktop-1440` and `desktop-1920`. Locations refer to the original assertion lines in `frontend/tests/e2e/`.

| Exact spec and test | Project | QA / traceability | Assertion and expected behavior | Original candidate observation | Baseline replay | Isolated candidate before | Classification and fixture correction |
|---|---|---|---|---|---|---|---|
| `audit.spec.ts` — server upload receipt and storage fields are displayed and scoped activity handles errors and denial | 1440 | R28, UC-1, TRE-03 | L57. Coordinator upload displays server acceptance and proceeds to receipt and activity verification. | Verification alert before upload result. | Same failure | Same failure | Pre-existing test-harness defect. Provisional coordinator identity and upload/provenance stub need matching cookie and header. |
| `fastapi-adapter.spec.ts` — coordinator sends actual multipart bytes and shows only server check results @visual | 1440 | R19, UC-1/2, TRE-02/03/04/15 | L108. Multipart upload reaches 413 fixture and displays safe limit text. | Verification alert replaces limit response. | Same failure | Same failure | Pre-existing test-harness defect. Built FastAPI coordinator and multipart stub need matching cookie and header. |
| `fastapi-adapter.spec.ts` — coordinator sends actual multipart bytes and shows only server check results @visual | 1920 | R19, UC-1/2, TRE-02/03/04/15 | L108. Same multipart and 413 expectation. | Same verification alert. | Same failure | Same failure | Pre-existing test-harness defect. Same fixture correction at 1920. |
| `fastapi-adapter.spec.ts` — project views paginate existing AnalysisView, render complete-view charts and verified download receipts @visual | 1440 | R09/R13/R14/R16, UC-8/9/10, TRE-12/13a/14 | L169. AnalysisView produces the table containing 25.5 before paging, charting and attachment checks. | Missing table with verification error before view creation. | Same failure | Same failure | Pre-existing test-harness defect. FastAPI researcher and view/chart writes need matching cookie and header. Preserve attachment and denial assertions. |
| `fastapi-adapter.spec.ts` — project views paginate existing AnalysisView, render complete-view charts and verified download receipts @visual | 1920 | R09/R13/R14/R16, UC-8/9/10, TRE-12/13a/14 | L169. Same AnalysisView table expectation. | Same verification error before view creation. | Same failure | Same failure | Pre-existing test-harness defect. Same fixture correction at 1920. |
| `fastapi-adapter.spec.ts` — custodian sees requester identity, sends review decision and separately grants download | 1440 | R20/R29, UC-7, TRE-11/18 | L218. Review succeeds and UI shows Download grant. | Missing grant, with verification alert before decision request. | Same failure | Same failure | Pre-existing test-harness defect. FastAPI custodian and review stub need matching cookie and header. |
| `http-adapter.spec.ts` — [QA-19] HTTP download requires an authorized attachment and reports only supplied audit evidence | 1440 | QA-19, R16, UC-10, TRE-14 | L52. First request reaches configured 503 response and reports service unavailable. | Verification alert replaces service response. | Same failure | Same failure | Pre-existing test-harness defect. Provisional researcher/download stub needs matching cookie and header. Add explicit missing-cookie rejection before positive coverage. |
| `http-adapter.spec.ts` — [QA-20] HTTP dictionary and grid tolerate sparse or malformed values without rendering blocked fields | 1440 | QA-20, R06/R10, UC-8, TRE-12 | L96. Grid renders placeholders for malformed cells and preserves safe projection. | Verification alert blocks view creation, leaving no result cells. | Same failure | Same failure | Pre-existing test-harness defect. Provisional researcher and analysis-view stub need matching cookie and header. |
| `onboarding.spec.ts` — provisional HTTP adapter denies accounts awaiting review or suspended even with misleading role fields @visual | 1440 | R24/R26, TRE-01 | L115. Existing pending/suspended gates hold and explicit email confirmation shows Email verified. | Gates passed. Confirmation POST was blocked before the verification fixture. | Same failure | Same failure | Pre-existing test-harness defect. Seed only the synthetic verification cookie for positive confirmation; preserve restricted-account assertions. |
| `onboarding.spec.ts` — provisional HTTP adapter denies accounts awaiting review or suspended even with misleading role fields @visual | 1920 | R24/R26, TRE-01 | L115. Same account gates and verification confirmation. | Same confirmation failure. | Same failure | Same failure | Pre-existing test-harness defect. Same fixture correction at 1920. |
| `researcher.spec.ts` — shows simulated success and denies unauthorized downloads without emitting a file | 1440 | QA-12, R15/R16, UC-10, TRE-14, S-12/S-12e | Whole-test 30-second budget. Simulated success, ineligible scope, forced denial, zero file events and honest receipt language. | Final denial rendered, then test budget expired. | Passed in 16.7 s | Passed in 23.1 s | Flaky or timing-dependent test. Split full-page workflows, await specific states and assert zero events in both cases. |

## Root causes and corrections

- The merged integration introduced configurable client-side verification in `d8f6f19`. PR #12 includes `27fa970`, which enabled enforcement and explicit allowed origins for deployment. The production client reads a configured browser cookie before building the matching verification header on writes. The old intercepted identity fixtures returned JSON without setting the browser credential. Therefore the production client correctly rejected the write locally, before the mocked endpoint. The baseline reproduced each of the ten failures with verification enabled.
- `frontend/playwright.config.ts` and `frontend/tests/vite.config.ts` isolate the existing three test origins on ports 4175–4177. The test-only Vite config loads no local dotenv file and has no live API proxy. Provisional HTTP and built FastAPI suites use explicit same-origin public settings with verification enabled. The demo origin continues to use the existing in-memory adapter.
- `frontend/tests/e2e/csrf-fixture.ts` seeds only a synthetic verifier in a fresh loopback browser context. The intercepted writes in `audit.spec.ts`, `fastapi-adapter.spec.ts`, `http-adapter.spec.ts`, and `onboarding.spec.ts` now assert the matching cookie and header before returning their existing responses. QA-19 first asserts a missing cookie disables the download after the 403 and emits no request or file. After installing the synthetic cookie, reloading clears that intentional denied UI state. Existing 503, malformed attachment, service 403 and receipt checks still run.
- The demo timeout trace showed about 21.5 seconds across five full navigations, including a 7.8-second initial load. The final denied UI was present in the trace. A prior independent Chrome replay completed without a file event, and the isolated baseline passed. There was no missing response or outgoing API request. The two rebuilt scenarios in `researcher.spec.ts` keep simulated success and forced denial together and verify pending, denied and not-requested eligibility separately. Subsequent direct navigations wait for DOM readiness and the same observable outcomes. Both scenarios count browser download events. The per-test and global test budgets are unchanged. The split adds one Playwright instance and preserves every original assertion.

## Source and security audit

Phase 19C made zero application source edits. Hashes of all files under `frontend/src` were recorded before fixture edits for a final equality check. Direct comparison with `970269f` shows the existing Phase 19 wrapper and account layout in `app.tsx`, the CSS import in `main.tsx`, style-only status variants in `ui.tsx` and `explore.tsx`, and the denial button class in `workflow-pages.tsx`. The untracked 557-line `authenticated.css` scopes its rules to the authenticated wrapper, including the narrowly scoped body rule. Wrapping preserves DOM link order. The compact avatar is decorative and its adjacent identity text stays available. Focus styles and 320/390 px navigation checks remain in place. The Phase 19 mobile test remains additive.

No API request, adapter, auth/session, role or approval condition, privacy control, filter, chart computation, download handler or lifecycle changed. The isolated backend regression `test_cookie_csrf_protection_and_oidc_callback` passed against temporary SQLite/storage. It verifies real wrong-token and cross-origin rejection, matching same-origin acceptance and logout. Browser fixture assertions separately verify client behavior and do not establish production backend enforcement or staging status.

Fresh guest Chrome captures matched the archived pre-Phase-19 PNG bytes at 1440×900 and 390×844 for sign-in, account request and verification without a link. Existing Phase 18 and 19 screenshots were preserved.

## Commands and final results

Commands below ran from `frontend/`, except snapshot comparisons and the isolated backend case. Browser runner used installed Chrome 158 and Node 22.16.0. The candidate visual run included both existing desktop projects. Reviewed the restored check report, chart and verified-attachment fixture captures at each desktop size. The 320/390 CSS px navigation test, keyboard/logout case QA-21, narrow chart/grid case QA-22 and clean-console assertion passed.

| Run | Selected / executed | Passed | Failed | Skipped | Blocked |
|---|---:|---:|---:|---:|---:|
| Historical Phase 19 full | 48 / 48 | 37 | 11 | 0 | 0 |
| Baseline comparison with unchanged tests | 11 / 11 | 1 | 10 | 0 | 0 |
| First isolated pre-fix candidate comparison | 11 / 0 | 0 | 0 | 0 | 11 |
| Pre-fix candidate comparison retry | 11 / 11 | 1 | 10 | 0 | 0 |
| Corrected focused run | 15 / 15 | 15 | 0 | 0 | 0 |
| Corrected full suite | 49 / 49 | 49 | 0 | 0 | 0 |
| Corrected governed-download repeat, four of each scenario | 8 / 8 | 8 | 0 | 0 | 0 |

The first isolated pre-fix candidate attempt hit the existing 120-second web-server startup limit before tests ran. It was retried without changing that limit. The final application suite discovered and executed all 49 instances, with no skips, retries or blocked tests.

```powershell
npm.cmd run type-check
npm.cmd run lint
npm.cmd test
npm.cmd run build
npm.cmd run test:production
npm.cmd run test:e2e -- --grep 'server upload receipt|coordinator sends actual multipart|project views paginate|custodian sees requester|QA-19|QA-20|provisional HTTP adapter denies|shows simulated success|blocks governed downloads|wraps authenticated navigation|QA-21|QA-22' --reporter=list,json --output test-results/phase19c-focused
npm.cmd run test:e2e -- --reporter=list,json --output test-results/phase19c-full
npm.cmd run test:e2e -- --project desktop-1440 --repeat-each=4 --grep 'shows simulated success|blocks governed downloads' --reporter=list,json --output test-results/phase19c-download-repeat
```

Type-check and lint passed. Unit tests passed 14/14. The standard production build and one-test bundle guard passed. On Windows the Vite invocations used managed process access. The browser archive comparisons ran this command from each snapshot's `frontend/` with a separate JSON output file:

```powershell
node ../../../../node_modules/playwright/cli.js test --grep 'server upload receipt|coordinator sends actual multipart|project views paginate|custodian sees requester|QA-19|QA-20|provisional HTTP adapter denies|shows simulated success' --reporter=list,json --output test-results/comparison
```

The candidate retry used `--output test-results/comparison-retry`. Temporary copies and browser reports are in ignored `frontend/test-results/phase19c-compare/`. These are git archives and ordinary file copies without worktrees, an extra branch, local environment files or a shared development database. Test servers ran sequentially on 4175–4177. An unhandled API probe returned 404 at each test origin while the user's existing backend health endpoint returned 200. The backend validation ran from `backend/` using the existing TRE virtual environment:

```powershell
& "$env:USERPROFILE/.venvs/tre-backend/Scripts/python.exe" -B -m pytest -p no:cacheprovider tests/test_handoff_alignment.py -k test_cookie_csrf_protection_and_oidc_callback
```

The backend case passed, with five other tests deselected. This is the existing standalone contract fixture, separate from the browser's intercepted sessions.

## Final scope and recommendation

Phase 19C edited `frontend/playwright.config.ts` and five specs under `frontend/tests/e2e/` (`audit.spec.ts`, `fastapi-adapter.spec.ts`, `http-adapter.spec.ts`, `onboarding.spec.ts` and `researcher.spec.ts`). It appended to `VERIFICATION_REPORT.md`. New files are `frontend/tests/vite.config.ts`, `frontend/tests/e2e/csrf-fixture.ts`, and this report. All 36 app source files matched their pre-Phase-19C hashes. The 69 historical evidence files matched before the verification addendum. The previous verification report was preserved byte-for-byte as the prefix of the appended version.

`git diff --name-only 970269f -- backend/ infra/ deploy/ .github/ Dockerfile docker-compose.yml` returned no paths. Restricted-path `git status --short` was also empty, and the API adapter, governed-download application module and production Vite config had no diff. TRE-QA was untouched. No commit, push, deploy or branch switch occurred.

**Recommendation:** Approve Phase 19 for the frontend scope. All original failing paths passed after test-only corrections, and the complete 49-instance suite had no unresolved failures. The live staging checks for institutional sign-in, actual processing and governed receipts remain separate release evidence. No researcher page modernization was started.

Final `git status --short`:

```text
 M frontend/playwright.config.ts
 M frontend/src/app.tsx
 M frontend/src/explore.tsx
 M frontend/src/main.tsx
 M frontend/src/ui.tsx
 M frontend/src/workflow-pages.tsx
 M frontend/tests/e2e/audit.spec.ts
 M frontend/tests/e2e/fastapi-adapter.spec.ts
 M frontend/tests/e2e/http-adapter.spec.ts
 M frontend/tests/e2e/onboarding.spec.ts
 M frontend/tests/e2e/researcher.spec.ts
?? docs/frontend/phase-18/
?? docs/frontend/phase-19/
?? frontend/src/authenticated.css
?? frontend/tests/e2e/csrf-fixture.ts
?? frontend/tests/vite.config.ts
```
