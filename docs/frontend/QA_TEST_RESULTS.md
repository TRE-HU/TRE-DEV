# Phase 12 QA execution report

## Phase 16 production verification

December 3, 2026, on `feature/frontend-qa`. The default production build was served in Chromium. The HTTP contract tests intercepted network responses with the fetched FastAPI wire shapes, while the remaining regressions exercised explicit demo or provisional profiles.

| Evidence level | Executed coverage |
|---|---|
| Frontend static and unit | Vite build, TypeScript, ESLint and seven Node unit tests passed. |
| Built-app HTTP integration | Cases cover absent or malformed session data, catalogue search, actual multipart bytes, server report and upload failure, scoped analysis preview and offset, complete-view chart, explicit custodian grant and authorized attachment without a receipt. |
| Production bundle safeguards | Passed. Built assets contain the confirmed routes and exclude known demo authorization, fixture, processing, persona and audit markers. |
| Actual local backend | Passed the built-SPA browser smoke against a running instance of `origin/jibek-backend-api@576c7fe` with a separate SQLite database and local vault. The browser used the branch's synthetic development sessions and received actual service responses through upload, prepare/process, discovery, project creation, request approval, analysis, chart and governed attachment. |
| Staging and institutional OIDC | Pending. Local development authentication, fixture disclosure and attachment delivery provide no staging acceptance evidence. |

The provisional verification fixture was corrected to supply its required institutional verification flag. A missing session endpoint now presents a recoverable configuration/service error. Startup recovery tests also verify that successful identity refresh clears the previous error. [Production interface screenshots](screenshots/README.md#phase-16-production-build-with-http-test-responses)

All 44 Playwright cases passed across the complete suite and the focused recovery rerun. The complete run passed 42 cases. The two startup cases detected stale error feedback after recovery in its built assets and passed at both desktop sizes after a fresh build with the fix. Ten production-interface screenshots are archived.

## Phase 15 functional redesign

Run on December 3, 2026 on `feature/frontend-qa`, with the Vite demo and HTTP-mode test servers and local Chromium. TypeScript, ESLint, the production build, all seven Node unit tests and the production bundle safeguard passed.

All 37 Playwright cases passed across the full run and a focused rerun. The final full run passed 36 cases. Its 1440-pixel researcher screenshot case matched links on the outgoing Home screen during navigation. Waiting for the My Projects heading and using an exact project link fixed the test. Both desktop variants passed on rerun.

| Coverage | Verified result |
|---|---|
| Native CSV upload and checks | A Playwright file chooser selected a local CSV with a 1-row, 5-column shape. An independently supplied corrected file with the same filename produced a 31-row, 5-column report and a distinct original object ID. A failed structural check blocked preparation. |
| File and failure edge cases | The browser handled quoted multiline values, escaped quotes, BOM, blank lines, uneven row widths, file drop and removal. The explicit overwrite conflict stayed on S-03e. ProcessFailed stayed out of discovery. |
| Discovery and project separation | Researcher searched and opened permitted metadata before creating a project. Search cleared after zero matches. Project creation from both My Projects and Request access started without dataset associations. |
| Governance and analysis | The same uploaded dataset was independently requested in two projects. The custodian approved one and denied the other with a reason. The researcher saw scoped notifications and 31 prepared rows in the approved project. The chart counted 28 filtered records across both pages. |
| Download and evidence | Authorized demo download identified the same 31 prepared rows and recorded simulated activity. Denied download emitted no attachment. The intercepted HTTP adapter sent the actual multipart bytes and rendered only the supplied storage and audit evidence. |
| Visual review | Captured and inspected 50 screenshots across 1440 × 900 and 1920 × 1080. Intake navigation was corrected to start at the heading. [Screenshot index](screenshots/README.md#phase-15-connected-synthetic-workflow) |

The browser evidence covers the development simulation and intercepted HTTP responses. Staging checks for the institutional session, actual storage, de-identification, service authorization, audit integrity and live notifications remain pending. The earlier sections below retain the historical Phase 12 results.

Branch `feature/frontend-qa`. Results use deterministic synthetic data. QA identifiers can map to groups of assertions in one browser test. Totals count executable cases, and blocked cases were not executed.

## Execution summary

| Layer | Executed | Passed after fixes | Final failures |
|---|---:|---:|---:|
| Node unit | 7 | 7 | 0 |
| Browser frontend integration with intercepted HTTP | 3 | 3 | 0 |
| Browser demo workflows and desktop visual cases | 16 | 16 | 0 |
| Production bundle safeguards | 1 | 1 | 0 |
| Existing Node/Python static smoke scripts | 2 | 2 | 0 |
| Total unique executable cases | 29 | 29 | 0 |

Build, TypeScript and ESLint checks passed separately. The full 19-case browser run had 18 passes and one test timeout caused by the catalogue filter locator. The corrected locator passed in a focused rerun. A separate focused rerun passed the strengthened HTTP test for the malformed attachment directive. An earlier runner attempt stopped before collection on JSON module loading; the fixture is now read through Node's filesystem API in the test. Four live acceptance cases remain blocked and were not executed.

## Local acceptance results

| Test ID / requirements | Preconditions | Steps | Expected result | Actual result / status | Evidence and outstanding dependency |
|---|---|---|---|---|---|
| QA-01/02/03/14 · R01/R02/R04/R05/R06/R17/R18 | Demo researcher, initial projects | Use skip link and keyboard menu, validate a blank project name, create project, sort and filter catalogue, open dictionary | Focus visible, context correct, readable safe metadata and no console errors | Pass ? Project validation, sort/filter, focus and clean console verified after the catalogue locator rerun. | `researcher.spec.ts`, navigation case; real project and catalogue API pending. |
| QA-04/05 · R07/R08 | Survey available without access | Open through projects and catalogue, submit blanks, submit purpose and benefit, refresh decision, open notification, explore/chart/download | Required fields enforced and full researcher handoff through simulated approval | Pass ? Survey progressed from submitted through simulated approval, chart and simulated download. | `researcher.spec.ts`, request-to-download case; real custodian and notification server pending. |
| QA-06/17 · R04/R09 | Two owned projects with different approval, a processing dataset and a denied pilot | Compare direct URLs, view decision reason and try owner access | Scoped states visible; owner/pending and unready data do not unlock Explore | Pass ? Pending, denied and processing states withheld Explore; ownership did not bypass approval. | `researcher.spec.ts` scope and `roles.spec.ts` ownership cases; backend access gate pending. |
| QA-07/08 · R10–R13 | 73 synthetic baseline records | Paginate to last page and back via projection change, check stable view ID, deselect/reselect, combine category/date filters and exercise numeric invalid/empty/clear states | Correct counts, boundary controls, missing placeholder, view kept across pages and no results until filters cleared | Pass ? View ID survived page changes, first/last controls disabled appropriately and combined filters matched four records. | `researcher.spec.ts`, filters case; live paging and typed filters pending. |
| QA-09 · R12 | Demo row-error, rows-denied and expired-session fixtures | Load, retry, visit denied scope, simulate expiry | Recoverable error and retry, protected rows withheld, session re-entry shown | Pass ? Loading, retry, scoped denial and session expiry rendered without protected rows. | `researcher.spec.ts`, state case; live error semantics pending. |
| QA-10/11 · R13/R14/R17 | Independently count rows grouped by sex and visit date from baseline fixture | Configure bar then line, compare every chronological date count and the full filtered total across pages, keyboard resize, filter to empty and recover, remove axis column | Exact fixture counts and labels, empty chart, automatic refresh, invalidated axis and matching grid highlight | Pass ? Bar count was 48 across two pages. Every line date/value matched the independent fixture calculation. Empty and removed-axis states updated correctly. | `researcher.spec.ts`, chart case and `analysis.test.ts`; live chart API pending. |
| QA-12 · R15 | Demo approved, pending and denied datasets and an at-request 403 | Simulate authorized result then try pending, not requested, denied and revoked scopes | Demo explicitly labeled; zero emitted files and no invented audit | Pass ? Approved simulation returned no file or audit; pending, denied and 403 attempts emitted zero files. | `researcher.spec.ts`, download case; real download policy pending. |
| QA-15 · R05/R18 | Local Vite and headless Chrome, both desktop sizes | Capture researcher and role workflows | Major screen and role views render at each requested resolution | Pass ? 36 screenshots captured and inspected, 18 at each desktop resolution. | Playwright visual projects and [screenshot gallery](screenshots/README.md); staging visuals pending. |
| QA-16 · R02/R19/R20 | Demo roles and protected direct URLs | Sign in as coordinator and custodian, visit own reservation and other-role URLs, sign out | Role navigation and no unintended forms/actions, correct guard on cross-role URLs | Pass ? Role-specific homes and actions plus cross-role restrictions and logout verified. | `roles.spec.ts` and `roles.test.ts`; real role claims and workflow integration pending. |
| QA-18 · R01/R03 | Default Vite server with no API, demo role in browser storage and query | Open protected analysis URL, then intercept /me with 401 and retry | Explain missing API, require institutional sign-in, expose no demo buttons or protected views | Pass ? Missing-service error recovered to institutional sign-in on stubbed 401; no demo controls or protected table. | `http-adapter.spec.ts`; deployed IdP and service must be verified. |
| QA-19 · R16 | HTTP adapter, intercepted eligibility and responses | Submit POST download returning 503, 200 with a malformed attachment directive, 403, and valid attachment with/without receipt | Distinct failures, no files until valid attachment, audit confirmation only on receipt | Pass ? Five governed POSTs; three failures emitted no file, valid attachments downloaded and only the receipt-bearing result claimed confirmation. | `http-adapter.spec.ts`; real endpoint, authorization and audit blocked. |
| QA-20 · R06/R10 | HTTP fixture includes a flagged field, sparse row and malformed numeric cell | Load analysis and dictionary, inspect view projection and grid | Blocked field excluded from projection and display; invalid values show em dash, zero/false remain valid | Pass ? Captured projection excluded the flagged field; sparse/malformed cells rendered dashes and zero/false rendered correctly. | `http-adapter.spec.ts`; server must withhold identifiers upstream. |
| QA-21/22 · R01/R17/R18 | Guest URL, demo researcher, small desktop widths | Verify deep-link gate and logout, use keyboard to dismiss account popup, exercise chart stack and grid scrolling | Session clears, focus returns to trigger, keyboard scrolling works without clipping data | Pass ? Escape restored focus, logout blocked a direct URL and both grid scroll axes and stacking worked at smaller widths. | `researcher.spec.ts`, keyboard and narrow cases; broader assistive-technology coverage pending. |
| QA-23 · R03/R16 | Built assets and repository inventory | Run bundle exclusions and inspect ignored references/local env files | No demo role switching, raw fixtures, common credential patterns or data-URL CSV export, and references untracked | Pass ? Bundle check passed; source byte path is the governed HTTP attachment. Local references were untracked and env files covered by ignore rules. | `tests/production/bundle.test.mjs`, `git ls-files` and `git check-ignore`; staging runtime configuration pending. |
| QA-27 · regression gate | Local Node/Python and frontend dependencies | Build, type check, lint and execute both static smoke scripts | Green build and checks | Pass ? Build, TypeScript, ESLint and both Hello World scripts passed. | npm and static script output. |

## Blocked backend and staging cases

| Test ID / req. | Preconditions | Steps | Expected | Actual / status | Evidence or dependency |
|---|---|---|---|---|---|
| QA-13 · R16/R21 | Deployed download endpoint and authorized audit verifier | Request with approved and denied project scopes and reconcile audit | 403 with no file; approved analysis attachment and matching real audit | Not executed / Blocked | Endpoint, staging credentials, audit evidence from backend. |
| QA-24 · R19–R21 | Coordinator/custodian pages and backing services | Upload, check/prepare, review with valid/invalid denial reason; verify notification | Original preserved, data prepared, decision scoped and audited | Not executed / Blocked | Confirm frontend owners, intake and decision API, async audit/notification evidence. |
| QA-25 · R01/R09/R21 | Live IdP test sessions and prepared fixtures | Verify live 401/403, wrong project and unavailable fields, filtered chart response | Server authorization and safe field projection, correct complete aggregation | Not executed / Blocked | Live identity, reachable API and permission fixtures. |
| QA-26 · R22 | Integrated staging and PO reviewer | Execute full Sprint 3 walkthrough and negative paths | End-to-end staging evidence and PO acceptance | Not executed / Blocked | Staging URL, deployed stack, all persona accounts, PO review. |
