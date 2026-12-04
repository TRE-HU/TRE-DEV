# Phase 16 frontend integration readiness

## Implementation and contract coverage

Normal startup uses the FastAPI-oriented HTTP adapter for `origin/jibek-backend-api@576c7fe`. It validates configuration, normalizes verified response shapes, scopes view and decision responses, distinguishes transport errors from validation errors, cancels superseded reads and shows safe service errors. The alternate provisional profile is an explicit integration choice. Production startup has no demo fallback.

Source-confirmed operations include session identity and logout, coordinator multipart upload and server check reports, term submission, dictionary preparation and processing, catalogue search and status/site filters, project creation and requests, custodian review, notifications, authorized analysis previews and charts, and governed file responses. Discovery sort, file type and pagination use the backend's authorized array because the current API supports only search, site and status. See the [per-operation source evidence and outstanding dependencies](BACKEND_HANDOFF.md).

Institutional browser sign-in and callback, account application and verification, profile updates, role-scoped activity and verifiable download audit receipts remain missing. The backend role-wide audit ledger and development identity routes are outside the production frontend. A failed or missing service never appears as a successful upload, decision or audit.

## Frontend behavior audit

| Finding | Classification and disposition |
|---|---|
| Form values, file selection, filters, table paging, chart inputs, selected workspace and dialog state in React components | **Legitimate frontend state.** Kept in memory; HTTP responses determine workflow state. Navigation and resource keys invalidate stale results. |
| `mock.ts` persona identities, seeded projects/relationships, deterministic rows and notices, authorization, canned failures and artificial delay | **Development-only fixtures.** Explicit dev-mode dynamic import. Excluded from production initialization and assets. |
| `mock-accounts.ts` simulated verification and role assignment, `mock-workflows.ts` processing and decisions, `mock-csv.ts` demo parsing and `mock-audit.ts` generated timestamps/activity | **Development-only fixtures.** Retained for earlier scenarios. Production reaches the HTTP service or an unavailable state. No new simulation. |
| `api/fixtures.json`, synthetic CSV files and intercepted route responses in Playwright | **Automated testing dependencies.** The test runner consumes them. Vite's production bundle safeguard checks for demo controls, data and generation signatures. |
| Backend identity, eligibility, policies, storage, preparation, file issuance and audit | **Backend responsibilities.** Frontend indicators and controls mirror API results for usability. Keyboard navigation, labels and local checks supply no access grants. |
| Stale provisional paths, unchecked response casts, client-side demo text compiled into normal assets, and unbounded UI waiting | **Production defects addressed.** Default adapter follows registered FastAPI routes, validates critical structures, compiles away demo surfaces and uses cancellable deadlines. Provisional paths are available via explicit configuration. |

## Deployment and integration risks

- The branch verifies credentials but does not implement the browser OIDC cookie exchange. Production requires the approved sign-in entry point and callback infrastructure.
- Backend catalogue summaries and details include data beyond the current display whitelist. Backend enforcement of public metadata, coordinator ownership, project-scoped analysis dictionaries and assigned custodian scope is required before real health datasets are used. The frontend projection is only a presentation control.
- The branch lacks server-side catalogue paging/sort and an endpoint for pages of an already-created analysis view. Paging currently uses the confirmed offset preview operation, which creates a fresh server view.
- Preapproval dictionary presentation, requester identity enrichment, scoped history and download audit verification need service contracts. The downloadable attachment and checksum do not supply a receipt.
- Upload uses Fetch, so progress is indeterminate. Timeout or navigation cancellation does not roll back server-side work. Confirm mutation status before retrying.

## Executed verification

The production build, TypeScript, ESLint, seven unit tests and the production bundle safeguard passed. The Playwright suite includes the demo regressions and intercepted provisional and FastAPI operations against the built frontend. [QA record](QA_TEST_RESULTS.md)

A browser smoke test passed against an isolated, running copy of the fetched FastAPI implementation with SQLite, local vault and synthetic development identities. The built SPA exercised a real session, actual CSV intake and report, dictionary preparation, processing, searchable discovery, project creation, DAR submission and custodian decision, authorized rows, a full-view chart and a real governed attachment. The download response did not provide an audit receipt. This test did not establish institutional OIDC, production storage or staging audit integrity.

For a repeatable local smoke, serve the built SPA and the pinned backend at a loopback origin with API routing and history fallback, use a fresh synthetic `dev_stub` backend, set `TRE_LOCAL_BACKEND_URL` to that origin, and run `node tests/integration/local-backend.mjs` from `frontend/`. The script refuses non-loopback origins. Staging acceptance remains pending.

[Deployment configuration](DEPLOYMENT_HANDOFF.md) · [QA record](QA_TEST_RESULTS.md) · [Local pull request description](PULL_REQUEST_PHASE_16.md)
