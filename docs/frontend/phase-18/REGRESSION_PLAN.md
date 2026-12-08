# Regression plan

## Baseline and commands

Phase 18 ran the unit suite, with 14 passed and zero failures. Playwright discovery via --list reported 47 project-specific instances across eight spec files. The inventory is 38 logical cases at 1440 and nine @visual repeats at 1920. Test listing launches no test servers and is not a passing browser run. Live Chromium smoke confirmed sign-in and sampled role routes using existing local processes. Fixture screenshots exercise presentation with controlled responses. Keyboard smoke confirmed Enter opens the account disclosure and Escape dismisses it and returns focus in all three roles. Audit capture collected no browser traces and did not perform full formal regression.

Run from frontend/ in PowerShell using the checked-in package and Playwright config.

| Gate | Command | Notes |
|---|---|---|
| Types | npm.cmd run type-check | tsc --noEmit |
| Lint | npm.cmd run lint | eslint . |
| Unit | npm.cmd test | Node test runner with TypeScript stripping, analysis/roles/answers |
| Playwright inventory | npm.cmd run test:e2e -- --list | Baseline discovery only |
| Browser suite | npm.cmd run test:e2e | Starts dedicated Vite instances for explicit demo 4175 and provisional HTTP 4176, plus built fastapi preview 4177 |
| Visual output | npm.cmd run test:visual | Runs @visual in both desktop projects, outputs test-results images for inspection |
| Production build | npm.cmd run build | Type-check then Vite build |
| Production guard | npm.cmd run test:production | Bundle assertion, run with build output available |
| Real local fixture integration | node tests/integration/local-backend.mjs | Existing script requires TRE_LOCAL_BACKEND_URL pointing to an isolated loopback deployment serving production SPA. Script writes new synthetic fixtures and runs development login, requests and downloads. Run only against isolated data. |
| Backend owner evidence | python -m pytest tests/test_identifier_marks.py tests/test_dar_details.py tests/test_answer_translations.py tests/test_security_hardening.py tests/test_sprint3_analysis_airlock.py | From backend/ in existing virtualenv using repository test fixtures and team approval for backend verification. |

Respect the existing local Vite environment and use isolated test configuration per [Phase 17 evidence](../screenshots/phase-17/README.md) for the mocked suites. The 4177 app uses intercepted responses in fastapi-adapter.spec.ts. The dedicated real-backend fixture and deployed QA have independent prerequisites.

## Existing test coverage

| Group | What it covers | Evidence boundary |
|---|---|---|
| researcher.spec.ts and roles.spec.ts | Session navigation, project creation/ownership, readiness and project scope, pending and denied access, notifications, typed filters, columns, paging, charts, download and direct URL/sign-out protection. QA-21 keyboard/account and QA-22 narrow layout. | Demo browser and controlled interception where used. |
| functional-ux.spec.ts and onboarding.spec.ts | Connected synthetic intake, catalogue/discovery, authorizations, review, charts, errors, onboarding consent/invitations/verification, restricted account and editable profile. | Explicit demo and provisional HTTP interception for restriction cases. |
| upload-options.spec.ts | File-option behaviors, local term definitions, translated answers and translator failure fallback. | Synthetic file fixtures and controlled translator response. |
| audit.spec.ts | Scoped event order/filter, provenance, receipts, denial/retry and download history. | Demo plus controlled provisional HTTP. |
| http-adapter.spec.ts | QA-18 unavailable service and trusted identity, QA-19 attachment/receipt evidence, QA-20 sparse/malformed values and safe fields. | Intercepted provisional HTTP. |
| fastapi-adapter.spec.ts | Built app startup, real-shaped search/metadata, multipart/check report, scoped rows/aggregation, attachment receipt and custodian review/grant. | Built app with intercepted FastAPI responses. |
| tests/unit and tests/production | Typed analysis rules, grouping, identifier exclusions, roles, local term parsing and fixture/demo controls excluded from production JavaScript. | Unit and static build evidence. |
| tests/integration/local-backend.mjs | Coordinator upload, preparation, researcher request and downstream review/use against a real isolated backend. | Live FastAPI, synthetic dataset and development identity. |
| Deployed QA | SSO, infrastructure and policy validation, privacy/access restrictions, audit storage and team acceptance. See historical QA-13/24/25/26 pending live gates. | Requires authorized staging and data. |

Use [traceability](../TRACEABILITY_MATRIX.md) and [QA plan](../QA_TEST_PLAN.md) for original R, TRE, UC, S, PP and QA links. Core acceptance is S-03–06 / UC-1–5, S-07–09b / UC-6/7, and S-10–12 / UC-8–10, plus S-03e/04e/05e/08e/09e/10e/12e. Keep assertions for empty purpose, denial reason, untouched raw data, safe field projection, authorized cohort and all-filtered aggregation. Use existing semantic test names. If a locator changes, document why and show that equivalent semantics, scope and assertions remain.

## PR #12–#15 preservation

| PR | Existing behavior and ownership | Visual exposure and risk | Coverage and required verification |
|---|---|---|---|
| #12 integration | App/session, api/fastapi.ts and client.ts preserve service errors, configured credentials/CSRF, metadata rights and query handling. Coordinator workflow and questions preserve selective translation, dataset metadata and supported charts. CORS configuration lives in deployment/backend. | Shell actions, forms, labels and chart reflow, high. | fastapi-adapter, upload-options, answers/analysis units and bundle guard. In isolated actual backend verify credentialed requests, CSRF on write and logout, configured allowed origins with backend owner, translation request privacy, metadata before/after approval, and supported chart types. |
| #13 de-identification | Backend exclusively drops marked identifiers, requires audited reason for unmarking, forces reprocessing and preserves last good analysis copy when a retry fails. Preparation UI and dictionary show currently delivered state and supported classification. | Check/prepare visual emphasis and disabled-state presentation, high. | functional-ux, fastapi-adapter and backend test_identifier_marks.py, test_sprint2_governance.py and test_coverage_and_edge_cases.py. Verify existing states and error wording, required audited reason via supported backend flow, removal of hash selection, and last-good-copy safety in isolated data. Do not add frontend controls by implication. |
| #14 full DAR details | Backend adds requested-download intent, titles and single-request GET. Current adapter still uses list then project/dataset lookups for review details. UI displays current requester/context, reason, optional grant and history. | Review form and evidence hierarchy, high. | fastapi-adapter, audit, onboarding and backend test_dar_details.py. Verify server output and scoped single-record GET through existing backend coverage. Separately verify current UI request scope, fallback/title paths, requester context and grant semantics. Adoption of new fields needs separate approval. |
| #15 sign-in | App guest/restricted branches, sign-in.css and network illustration, Brand, accounts and existing institution/registration flow. | Shared CSS leak and DOM scope, medium-high. | Phase 17 screenshots and onboarding/roles; screenshot parity at 1920, 1440, 1024, 768 and 390 with stable response, settings and pointer. Confirm guest → development identity → previous intended workspace, Request an account, and logout flow. Institutional OIDC is a deployed gate. |

## Future smoke and visual gates

1. Use isolated synthetic state for submissions, processing, decisions and file actions. Record real backend versus intercepted response. Researcher checks two project scopes, pending/denied/approved states, safe dictionary, paging, filters, full-view charts, inhibited downloads and verified receipt. Confirm suppression messages without surfacing blocked values.
2. Coordinator checks upload precheck versus service report, malformed file, terms or answer review, processing/failed/ready statuses and scoped provenance. Verify original and prepared workflow evidence with the backend owner. Custodian checks titles and requester purpose, eligible approval, required denial reason, separate download grant and scoped decision history.
3. Inspect baseline and candidate captures at 1920×1080, 1440×900, 1280×800, 1024×768, 768×1024 and 390×844, plus reflow at 320 CSS px. Keep all controls reachable, allow local scrolling of data grids, verify labels, table and SVG summaries, focus both ends of every disclosure, modal Escape and return, disabled conditions, reduced motion, screen-reader announcements and zoom. Use [WCAG 2.2](https://www.w3.org/TR/WCAG22/) as design target.
4. Require green type, lint, unit, applicable browser suite, build and bundle gates. Review unexpected errors and failed requests, CSS leakage, access visibility, API calls, keyboard behavior, clipping and screenshot parity for sign-in. Record concrete before/after improvements with role, route, viewport and fixture state.
5. Real local integration and staged policy/institutional SSO acceptance have separate outcomes. Current empty data and fixture-only workflow states limit Phase 18 evidence. Keep notes on unverified service behavior and observe team release gates before GitHub delivery.
