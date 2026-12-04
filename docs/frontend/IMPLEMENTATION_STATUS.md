# Researcher frontend implementation status

## Phase 16 production conversion

Default service calls now follow the fetched FastAPI source. The alternate provisional transport remains explicit. The frontend has no production demo fallback and keeps data authority in the service. Institutional browser login, onboarding and scoped audit coverage are blocked by missing routes or deployment configuration. [Readiness report](PRODUCTION_READINESS.md)

## Phase 15 functional redesign

The frontend accepts local CSV files, renders file-derived development checks and server-shaped reports, and presents separate contributed datasets and platform discovery. Project creation starts empty. The connected demo carries one uploaded dataset through preparation, explicit project access requests and custodian decisions, notifications, analysis, charts and scoped activity. This section supersedes prior behavior described in earlier phase records.

Build, type-check, lint, seven unit tests and the production bundle safeguard passed. All 37 Playwright cases passed across a full run and a focused locator rerun. The gallery includes 25 workflow screens at each desktop size. [Screenshots](screenshots/README.md#phase-15-connected-synthetic-workflow)

The HTTP adapter uses provisional contracts. Real account verification, storage immutability, structural checks, de-identification, authorization, attachment issuance and audit integrity require backend staging. [Functional UX review](FUNCTIONAL_UX_REVIEW.md) · [QA execution](QA_TEST_RESULTS.md) · [Demo walkthrough](DEMO_WALKTHROUGH.md)

Branch: `feature/frontend-qa`. Local implementation against synthetic fixtures, reviewed 2026-12-02. The Assignment 2 charter and frontend design PDF have been reconciled in the audit and traceability documents.

| Authorized phase | Delivered | Files |
|---|---|---|
| 1. Scaffold and design system | Isolated React, TypeScript and Vite workspace, npm lockfile, custom CSS, shared controls and typed HTTP/demo adapters | `frontend/package*.json`, `frontend/*config.*`, `frontend/src/api/`, `frontend/src/ui.tsx`, `frontend/src/styles.css` |
| 2. Shell and tabs | Researcher sign-in, role and project context, account controls, notifications, toolbar and workspace tabs | `frontend/src/app.tsx`, `frontend/src/main.tsx` |
| 3. Project, catalogue, metadata and requests | Project creation and selection, search/sort/paging, row actions, metadata and dictionary, purpose/benefit validation, scoped status and simulated notification | `frontend/src/catalogue.tsx` |
| 4. Explore | Dynamic authorized projection, numeric/category/date filters, active chips, pagination, dictionary, AnalysisView and error recovery | `frontend/src/explore.tsx`, `frontend/src/api/analysis.ts` |
| 5. Charts | Split layout with adjustable width, chart type selection, bar and line configuration, full-view counts, sums and means, grouping and accessible values | `frontend/src/charts.tsx` |
| 6. Governed download | Eligibility, approved simulation, failure and denied flows. Real adapter requires an authorized attachment and only reports an audit receipt supplied by the service. | `frontend/src/download.tsx`, `frontend/src/api/http.ts` |
| 7. Automated QA | Unit and browser scenarios, including first-pass regression fixes for popup dismissal and browser asset loading | `frontend/tests/`, `frontend/playwright.config.ts`, [QA plan](QA_TEST_PLAN.md) |
| 8. Visual refinement and handoff | Desktop captures at both sizes, catalogue footer anchoring, aligned analysis panes, chart label and scale adjustments | `frontend/src/styles.css`, [API contract](API_CONTRACT.md), [traceability](TRACEABILITY_MATRIX.md) |

## Verification

- Node 22.16.0 and local Windows Chrome. Production build, TypeScript check and ESLint passed. All four analysis unit tests passed.
- Final Playwright run passed all nine scenarios in 47.5 seconds, including both visual projects. Earlier passes exposed two test locator/timing issues, a notification popup that overlapped navigation and a missing favicon reported by the browser console. All were corrected and covered by the final run.
- Production bundling in demo mode succeeded. A scan of the generated assets found no demo fixture, approval, or session markers.
- Inspected 28 final captures across 1440 × 900 and 1920 × 1080. Compared them with all four local references for header and tab proportions, row height, panel spacing and the chart/table split. See the [screenshot index](screenshots/README.md). Reproduce with `npm run test:visual`.

## Remaining integration

- Confirm same-origin API routes and session/CSRF details with Adeoluwa. Confirm access and metadata visibility, pseudonym policy, AnalysisView lifecycle, chart response semantics, download eligibility and audit receipt format. Demo request decisions and notifications are simulated, are scoped to the local session, and reset when the page reloads.
- Confirm real staging URL, user roles, project/dataset access scenarios, safe analysis fixtures and backend audit evidence with the owners. Staging acceptance, real authorization, de-identification and auditing have not been verified.
- Reconcile shared frontend integration with Anu. Scatter/pie, coordinator and custodian applications, and the later audit-log viewer are outside this implementation.
- The next implementation step is service contract confirmation followed by adapter integration and staging acceptance using synthetic data.

Run instructions are in the [frontend README](../../frontend/README.md).

## Phase 10 visual refinement

- Refined the shell, workspace identity and tabs, centered institutional sign-in with demo disclosure, and linked the home page to projects and their dataset catalogues. Updated `app.tsx` and `catalogue.tsx`.
- Improved catalogue columns, sorting indicators, status and action menus, metadata panel dividers, and the access request context and validation treatment. Kept download eligibility and response handling in the existing governed workflow. Updated `catalogue.tsx` and `styles.css`.
- Refined the read-only Explore grid and chart workspace. The chart view starts at 55% table width, can be adjusted by keyboard, and labels the data columns used in the rendered chart. Chart legends, tooltips, axis hierarchy and configuration have clearer placement. Updated `explore.tsx`, `charts.tsx`, and `styles.css`.
- Extended the Playwright checks for home-to-dataset navigation, keyboard resizing and chart column state, and added a line-chart capture. Updated `tests/e2e/researcher.spec.ts` and the [screenshot gallery](screenshots/README.md).
- Phase 10 production build, TypeScript, ESLint and four unit tests passed. The full Playwright suite passed nine scenarios in 49.2 seconds. Bundle checks found no demo fixture, session or approval markers. Thirty updated screenshots cover both desktop sizes and eighteen prior captures provide comparable before views.
- Reference differences include the shorter synthetic catalogue, TRE-specific navigation, three metadata panels with a dictionary below, and bar/line plots in place of the reference density plot. The staging dependencies above remain open.

## Phase 11 role and team integration

- The shared shell now resolves a supported platform role from the session, uses role-specific home pages and navigation, and denies cross-role direct URLs before mounting the requested page. The three demo personas are available only in explicit development mode.
- The researcher project list and active workspace show ownership when the project response names the session user as owner. The research methods demo project illustrates that the same owner can still have a pending dataset request.
- Coordinator upload, check, local terms and preparation paths, and custodian queue and request-detail paths, are reserved and guarded. Their workflow pages, forms and backend actions remain team integration work. S-09e is a future review-form validation state.
- Code changes are in `app.tsx`, `roles.ts`, `catalogue.tsx`, `styles.css`, and the API types and mock adapter. QA changes are in `tests/unit/roles.test.ts`, `tests/e2e/roles.spec.ts` and `tests/production/bundle.test.mjs`. See the [role matrix](ROLE_PERMISSION_MATRIX.md), [collaboration guide](FRONTEND_COLLABORATION_GUIDE.md), [API contract](API_CONTRACT.md) and [traceability matrix](TRACEABILITY_MATRIX.md).
- Standard production and production demo-mode builds passed, along with TypeScript, ESLint and all seven unit tests. The 12-scenario Playwright run passed, followed by two passing role-visual scenarios at 1440 × 900 and 1920 × 1080. The production bundle test passed for both builds. See the six [role workspace screenshots](screenshots/README.md#phase-11-role-workspaces).
- Integration next steps are to confirm coordinator page ownership and custodian frontend ownership, then agree the live role-claim mapping, project ownership response, intake and review endpoints and server authorization with the backend owners. Staging API authorization and audits remain unverified.

## Phase 12 acceptance

- Fixed chart configuration loss across filtered views, malformed grid cell handling, account-popup keyboard focus and strict governed attachment detection. Added HTTP-adapter interception and expanded the existing researcher and keyboard scenarios.
- Production build, TypeScript, ESLint, seven unit tests, 19 unique Playwright scenarios, the production bundle test and both static smoke scripts passed after reruns. Four live acceptance cases remain blocked. See [QA results](QA_TEST_RESULTS.md) for exact runs and [final acceptance](FINAL_ACCEPTANCE_REVIEW.md) for the scope of readiness.
- Inspected 36 captured screenshots across both required desktop resolutions and retained eight Phase 12 samples in the [gallery](screenshots/README.md#phase-12-acceptance).
- The frontend is ready for PR review. Live identity, authorization, prepared data, chart and download contracts, audit verification and PO staging acceptance remain dependencies. See the [backend handoff](BACKEND_HANDOFF.md) for the evidence needed.

## Phase 13 institutional onboarding and role workflows

- Added account request, role-specific institutional information, affiliation and invitation, review acknowledgement, resend and verification, account status and session restrictions, and session-bound profile presentation and limited edits. These extend the original OIDC MVP. Institutional sign-in and recovery remain with the approved provider.
- Implemented original coordinator S-03–S-06 and custodian S-09/S-09b/S-09e frontend routes with scoped typed adapters. The coordinator demo covers check failure, local terms, preparation and an authorized prepared dictionary. The custodian demo covers dataset decisions and required denial reason, which the researcher can see after switching personas in the same tab.
- Added `accounts.tsx`, `account-validation.ts`, `workflow-pages.tsx`, typed account/workflow interfaces and isolated mocks. Updated the app shell, adapter, roles, styles and local `AGENTS.md`. See [onboarding](AUTHENTICATION_AND_ONBOARDING.md), [account verification policy](ACCOUNT_VERIFICATION_POLICY.md), [API contract](API_CONTRACT.md) and [traceability](TRACEABILITY_MATRIX.md).
- Verification on 2026-12-03 passed production compilation, TypeScript, ESLint, 7 unit tests, and the bundle safeguard with demo mode explicitly requested. All 28 unique Playwright cases passed across the full run and focused reruns. The first run found stale coordinator intake data across steps, which was fixed. The revised full run passed 26 cases. A focused rerun cleared an ambiguous project link locator and a 1920 × 1080 verification capture timeout, and repeated the 1440 × 900 verification case. The account gallery retains 30 captures at the two requested desktop sizes.
- Live email delivery and verification, session/claim mapping, invitation policy, profile and account staff authorization, dataset intake/preparation, custodian scope and backend audits remain unverified. Adopt or revise the proposed paths with the backend team, approve the consent and review policy, and exercise them on staging before enabling real onboarding.

## Scoped audit history and provenance

- Added the coordinator's dataset activity tab and upload provenance, the researcher's personal and governed download history, and the custodian's per-request history. Intake and metadata show supplied provenance fields and the governed download shows the server-returned receipt reference.
- New shared UI and types are in `activity.tsx` and `api/audit.ts`. The demo generator in `api/mock-audit.ts` records actual simulated workflow events without issuing receipts. The provisional HTTP adapter is read-only for audit and receipt retrieval.
- The approved scope preserves TRE-20 as a later viewer. Live audit generation, original storage integrity, retention, permissions and receipt reconciliation remain backend and staging dependencies. See [audit and provenance](AUDIT_AND_PROVENANCE.md).
- The production build, TypeScript, ESLint, seven unit tests and production bundle safeguard passed. All 31 unique Playwright scenarios passed across runs. The initial run passed 28. Three existing scenarios hit the runner's 30-second timeout and passed in the serial rerun, which also repeated the audit cases. Browser evidence covers scoped ordering, history, receipt presence and absence, and 503/403 states using development data or intercepted HTTP. See the [audit screenshots](screenshots/README.md#scoped-audit-and-provenance).
