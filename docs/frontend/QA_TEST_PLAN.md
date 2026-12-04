# Phase 12 frontend QA test plan

## Phase 16 evidence levels

Run unit tests, the Playwright regression suite, built-app intercepted FastAPI cases and the bundle safeguard. Keep a separate local connection smoke against an isolated copy of the backend and a separate staging sign-off with institutional credentials, scoped authorization and auditable storage/export evidence. The development identities in the local smoke are never production sign-in evidence.

## Phase 15 acceptance

- Exercise file chooser, drop, removal and replacement with synthetic CSVs. Verify selected filename, shape, missing required fields, malformed quoting or rows, processing failure, explicit overwrite rejection and distinct new objects for corrected uploads.
- In one browser session, prepare synthetic input, discover it before creating a project, verify the new project's counts, request access from two projects, then approve one and deny the other as custodian. Verify blocked pending and denied analysis, decision notifications, the correct authorized dataset, complete filtered chart counts and simulated download activity.
- Exercise the HTTP adapter with intercepted multipart bytes, returned evidence and service error states. Confirm production assets exclude parser, fixture, simulated access, simulated processing, audit generation and switch/reset controls.
- Inspect 1440 × 900 and 1920 × 1080 workflow captures. Staging must separately verify real authorization, storage, preparation, notifications, audit and attachment behavior. [Execution](QA_TEST_RESULTS.md)

## Scoped audit and provenance

Run `audit.spec.ts` for dataset confirmation, simulated chronology and filtering, read-only presentation, recipient/role boundaries, scoped denial and download history. Intercept the live adapter for an upload receipt, supplied storage/checksum, receipt verification and 503/403 history responses. The existing HTTP download test checks receipt presence and absence, and the existing researcher workflow verifies a simulated approval event. The production test checks exclusion of the mock generator. Real audit integrity, ordering, retention and authorization require the independent staging evidence in [audit and provenance](AUDIT_AND_PROVENANCE.md).

## Phase 13 additions

Run `onboarding.spec.ts` alongside the existing researcher, role and intercepted HTTP suites. Verify role validation, required affiliation and consent, invalid and valid invitations, verify/resend, pending and rejected workspace gates, simulated role assignment, profile field permissions, coordinator check/prepare and custodian denial validation. Confirm live-adapter handling with intercepted pending and suspended sessions. Capture all account surfaces at both desktop widths. Expand the production bundle check to exclude demo invitation/verification codes, account outcome controls and intake fixtures. Live delivery, token handling, OIDC, staff policy and privilege enforcement remain staging acceptance tasks.

Reconcile each researcher acceptance criterion with the charter, sprint plans, MVP model, prototype and design plan. Use only deterministic synthetic records. The [traceability matrix](TRACEABILITY_MATRIX.md) records requirement IDs and coverage, and [test results](QA_TEST_RESULTS.md) track evidence and blockers.

| Layer | Method | Boundary |
|---|---|---|
| Unit | Node tests in `frontend/tests/unit/` exercise inclusive typed filters, blocked projections, grouping and null handling, chart shape validation, role registry and ownership. | Pure frontend logic. |
| Frontend integration, mocked HTTP | `http-adapter.spec.ts` runs the default HTTP adapter. Playwright intercepts controlled responses for identity, field definitions, rows and governed download. The absent-service case uses the local server with no API. | Tests browser behavior and request/response contract assumptions. |
| Browser end-to-end, demo | `researcher.spec.ts` and `roles.spec.ts` run the development adapter. Check the full researcher journey, three role presentations, all scoped access states, chart refresh and summary values, keyboard behavior, narrow workspace and requested desktop widths. | Simulated approvals, authorization, notifications and downloads. |
| Production and smoke checks | Check actual production JavaScript for demo controls/fixtures, raw schema signatures, common credential patterns and direct CSV URL signatures. Confirm local references are excluded, and run the static Node/Python scripts. | Static safeguards, not a full secret scan or authorization test. |
| Real API integration | Verify OIDC, role mapping, project and field scope, access decisions, safe analysis data, aggregation, governed attachments and audit. | Blocked on working API and test identities. |
| Staging acceptance | Run the charter walkthrough and failure paths with prepared synthetic data, required roles and a permitted audit verifier. | Blocked on staging and the upstream workflow integration. |

## Execute locally

From `frontend/`, run `npm run build`, `npm run type-check`, `npm run lint`, `npm test`, `npm run test:production` and `npm run test:e2e`. Playwright starts local Vite on ports 4175 (explicit demo) and 4176 (HTTP adapter). Browser screenshots go to `frontend/test-results/`. Both desktop projects cover 1440 × 900 and 1920 × 1080 visual inspection, and a narrow-layout case covers 800 and 500 CSS pixels. From repository root run `node hello-world/hello.test.js` and `python -B hello-world/hello_test.py`.

## Release evidence

Inspect actual screenshots and check console errors on the happy-path navigation. Distinguish mocked HTTP tests from any deployed API calls. Record any unavailable acceptance scenarios as blocked and keep upstream workflow ownership with the assigned team. See the [backend handoff](BACKEND_HANDOFF.md) for the required staging setup.
