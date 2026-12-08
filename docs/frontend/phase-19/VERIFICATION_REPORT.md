# Phase 19 verification report

## Commands and results

Commands ran from `frontend/` unless noted.

| Command | Outcome |
|---|---|
| `npm.cmd run type-check` | Passed. |
| `npm.cmd run lint` | Passed. |
| `npm.cmd test` | 14 passed, zero failed. |
| `npm.cmd run build` | Initial sandboxed run was blocked by Windows access to the ancestor path used by Vite's config loader. The same command with approved process access completed successfully. |
| `npm.cmd run test:production` | One passed, zero failed. Production JavaScript excludes demo controls and fixtures. |
| `npm.cmd run test:e2e -- --output test-results/phase19-suite` | Initial sandboxed attempt was blocked during Vite server startup. The approved retry started the full suite and discovered 48 instances. See final suite result below. |
| `git diff --check` | Passed from repository root. No staged files. |

## Browser and visual evidence

- At the Phase 19A checkpoint, Chromium verified three development persona sign-ins and sign-outs. All original role links opened the expected paths. Wrong-role direct URLs showed the access-denied screen. Researcher project and dataset links retained their destinations and current indicators. Notification controls opened and closed. Skip link and account disclosures retained keyboard focus and Escape behavior.
- Both primary role navigation and contextual rails fit 390 px and 320 CSS px on the inspected researcher routes. The final check also covered 320 px upload, check report, dataset metadata, generated chart and custodian review. Only local table containers may scroll sideways. The chart width slider changed the table width on desktop.
- The blocked check report and denial reason were readable. The denial form still required a reason and exposed its existing accessible error association. Existing buttons, labels, links, native input types, status/alert roles and table headings were retained. Keyboard and responsive sampling were performed with Chrome. Independent screen-reader acceptance remains pending.
- The fresh Chrome baselines for sign-in, initial account request and verification without a link were byte-identical to after screenshots at both 1440×900 and 390×844, at the checkpoint and again after the final stylesheet changes. Clicking Request an account reached its existing route. Local development authentication exercised the real configured browser flow. Institutional OIDC remains unverified.
- Reviewed 10 checkpoint and 25 final PNGs. Verified every indexed PNG, viewport dimension and link. Pixel parity runs used fresh pre-edit captures in ignored test output. The linked Phase 18 and Phase 17 samples provide historical reference. [Screenshot evidence](screenshots/README.md)

Token-pair checks yield 6.72:1 for white primary action text, 5.30:1 for disabled text, 3.47:1 for control boundaries on canvas and 5.28:1 to 11.30:1 for the checked dark-shell and light-canvas focus pairs. Status text pairs checked were above 6:1. These values and the sampled keyboard behavior are partial accessibility evidence.

## Full browser suite result

The full suite executed **48 instances: 37 passed and 11 failed**, with no skipped cases. The added 320/390 px navigation test passed. Both existing QA-21 and QA-22 cases passed, including sign-out protection, account focus, the chart stack and two-axis grid scrolling. The connected synthetic workflow passed at both desktop sizes.

| Failure group | Instances | Observed reason |
|---|---:|---|
| Intercepted audit upload receipt | 1 | Request verification stopped the upload before the intercepted response. |
| Built FastAPI adapter | 5 | Request verification stopped intercepted multipart uploads, AnalysisView creation or the review decision and download grant. Includes two visual repeats. |
| Provisional HTTP QA-19 and QA-20 | 2 | The download or analysis request stopped at request verification before the mocked result. |
| Provisional institutional onboarding | 2 | Request verification stopped mocked confirmation. Both desktop widths. |
| Demo governed download | 1 | The suite reached the denial message but exceeded its 30-second test timeout. An independent Chrome replay against the same demo test server completed simulated success, pending/denied cases, server-shaped denial and zero emitted files. The full-suite attempt remains a failure. |

Current protected-write configuration expects a browser verification credential. The intercepted identity fixtures used by those failing tests supply the identity response but do not establish that credential. The test cases, CSRF handling and server setup for those specs are unchanged by the redesign. Real browser sign-in, fixture-backed analysis in a real development session and logout completed under the configured protection. No verification setting was relaxed.

In an isolated git archive of `970269f`, the original FastAPI multipart test and provisional QA-19 both reproduced the same missing-token error. The comparison executed **two tests**, both failed at their original assertion. It used the checked-in Playwright config and the existing Vite settings, with no edits to either. From the snapshot frontend directory the command was:

```powershell
node --env-file=../../../.env.local ../../../node_modules/playwright/cli.js test --project=desktop-1440 --workers=1 --grep 'coordinator sends actual multipart bytes|HTTP download requires an authorized attachment' --output test-results/comparison
```

## Remaining verification

The local backend was used for development sign-in, session/logout and read-only navigation. Browser response interception supplied synthetic records for populated analysis, check and review screenshots. Live data processing, actual attachments, audit receipts, institutional OIDC, staging enforcement and complete accessibility acceptance are separate checks. PR #13/#14 representation and populated project/dataset activity stay on the integration follow-up list. No test was suppressed or weakened to accommodate a failure.

## Phase 19C addendum

The original 37-pass, 11-fail run above remains the historical Phase 19 result. The isolated baseline and unchanged pre-fix redesign comparison each executed the 11 originally failing instances. Each reproduced ten missing-CSRF-credential failures and passed the original simulated-download test. The prior download timeout was timing-dependent. Phase 19C isolated the tester origins, installed a matching synthetic verification credential only in intercepted fixtures, asserted pre-request rejection when absent and split the demo download test without increasing timeouts or removing assertions.

The focused run passed 15/15. The complete Playwright suite discovered and executed 49, with **49 passed, zero failed, zero skipped and zero blocked**. Both download scenarios also passed four additional executions each. Type-check, lint, 14 unit tests, standard production build, bundle guard and the isolated real backend CSRF case passed. Guest sign-in, account request and verification remained byte-identical at both tested widths. See the [full per-instance comparison and commands](REGRESSION_STABILIZATION_REPORT.md).
