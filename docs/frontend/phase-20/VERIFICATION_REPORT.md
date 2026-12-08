# Phase 20 verification report

## Commands and results

From `frontend/` using the existing Phase 19C isolated Playwright servers and installed Chrome. Standard and isolated Vite builds used managed Windows process access.

| Command | Result |
|---|---|
| `npm.cmd test` at the analytical checkpoint and after final edits | 14 passed each run |
| `npm.cmd run test:e2e -- researcher.spec.ts fastapi-adapter.spec.ts --reporter=list,json --output test-results/phase20-analysis` | 20 executed, 20 passed, zero failed or skipped. Checkpoint passed before changes to the other researcher pages. |
| `npm.cmd run type-check` | Passed |
| `npm.cmd run lint` | Passed |
| `npm.cmd run build` | Passed |
| `npm.cmd run test:production` | 1 passed, including exclusion of demo controls and fixture markers |
| `npm.cmd run test:e2e -- --reporter=list,json --output test-results/phase20-full` | 49 discovered and executed, 49 passed, zero failed, skipped or blocked |
| `git diff --check` | Passed |

## Browser evidence

- Reviewed four analytical checkpoint images and the remaining researcher pages against the applicable Phase 18/19 images. Representative routes were verified for local scroll and page-width fit at 1920, 1440, 1280, 1024, 768 and 390 px. At 320 CSS px the Charts filter form and associated datasets remained contained. At 320 px an associated dataset action menu opened on Enter, exposed its focused metadata link and returned focus to the trigger on Escape. Existing QA-21/22 and mobile navigation checks also passed.
- Verified that a pending category filter displayed Requested filters. The confirmed synthetic response switched to Applied filters and showed 14 of 14 rows. A 503 produced a retryable error and restored the table on retry. The suppression fixture produced the existing minimum-size message with neither rows nor chart controls. Project access validation displayed both existing required-field errors. The denied download action remained disabled.
- Sign-in, initial account request and verification without a link matched the pre-redesign PNGs byte for byte at 1440×900 and 390×844. The coordinator home and upload form at their matching Phase 19 sizes and the custodian home and fixture-backed review form also matched byte for byte. Browser role, upload and review checks passed.
- Full regression retained the Phase 19C matching and missing CSRF credential checks, denied and simulated no-file cases, attachment and receipt evidence, pre-grant identifier restrictions, read-only data access and request-decision assertions. Test code and test configuration were unchanged.

## Scope and limitations

Source comparison confirmed seven Phase 20 files and no change to backend code, API contracts, authentication, authorization, role permissions, requests or security logic, infrastructure or deployment configuration. The existing application code retains actual chart computations, request handlers and download/receipt behavior. `git diff --name-only 970269f -- backend/ infra/ deploy/ .github/ Dockerfile docker-compose.yml` and restricted-path `git status --short` returned no paths.

The visual and keyboard checks are representative Chrome evidence. Institutional OIDC, actual audit and receipt delivery, staging authorization and formal WCAG certification are separate. The screenshots use only synthetic research data or live local empty states. [Screenshot index](screenshots/README.md) · [Implementation report](IMPLEMENTATION_REPORT.md)

## Final working tree

Current branch: `feature/inner-pages-redesign` at `970269f`. The tracked diff against HEAD spans 15 files, with 216 insertions and 92 deletions, including the approved Phase 19 changes. Untracked source and evidence are enumerated below. Phase 20 modified six existing source files and added the scoped stylesheet.

```text
 M frontend/playwright.config.ts
 M frontend/src/activity.tsx
 M frontend/src/app.tsx
 M frontend/src/catalogue.tsx
 M frontend/src/charts.tsx
 M frontend/src/download.tsx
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
?? docs/frontend/phase-20/
?? frontend/src/authenticated.css
?? frontend/src/researcher.css
?? frontend/tests/e2e/csrf-fixture.ts
?? frontend/tests/vite.config.ts
```
