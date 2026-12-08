# Phase 21 verification report

Verified on December 8, 2026 in `C:/Users/manus/Documents/TRE-DEV`, on branch `feature/inner-pages-redesign` at `970269fe69d8a69e3e28f43ba1f4fac9a10b1525`.

## Commands and results

From `frontend/`. Playwright used the existing isolated Vite servers, installed Chrome and the Phase 19C fixtures. Each browser command used `PLAYWRIGHT_JSON_OUTPUT_FILE` with the corresponding `test-results/phase21-{coordinator,custodian,full}.json` path.

| Command | Actual result |
|---|---|
| `npm.cmd run test:e2e -- upload-options.spec.ts onboarding.spec.ts functional-ux.spec.ts audit.spec.ts fastapi-adapter.spec.ts --reporter=list,json --output test-results/phase21-coordinator` | 28 passed at the coordinator checkpoint |
| `npm.cmd run test:e2e -- onboarding.spec.ts audit.spec.ts roles.spec.ts functional-ux.spec.ts fastapi-adapter.spec.ts --grep 'custodian invitation\|custodian reviews a dataset request\|custodian decision history\|Custodian sees only supported\|connected file workflow\|custodian sees requester identity\|captures role homes' --reporter=list,json --output test-results/phase21-custodian` | 10 passed at the custodian checkpoint |
| `npm.cmd run type-check` | Passed |
| `npm.cmd run lint` | Passed |
| `npm.cmd test` | 14 passed |
| `npm.cmd run build` | Passed |
| `npm.cmd run test:production` | 1 passed. Production JavaScript excludes demo roles, sign-in controls and fixtures. |
| `npm.cmd run test:e2e -- --reporter=list,json --output test-results/phase21-full` | 49 executed and passed. Zero failed, skipped or flaky. |
| `git diff --check` | Passed |

## Browser verification

- Reviewed 24 after captures at 1920 × 1080, 1440 × 900, 1280 × 800, 1024 × 768, 768 × 1024 and 390 × 844. At 320 CSS px, file selection, Check Report, Local Terms and its dialog, Prepare, Dataset Activity, custodian queue and decision, profile editing and researcher chart filters fit the viewport without page-level horizontal scrolling. The main navigation and workspace tabs stayed within the viewport. [Screenshot index with role, route, data source and baseline](screenshots/README.md)
- Verified keyboard file removal, translation dialog Tab containment and Escape focus return, local horizontal scrolling in activity and queue tables, and the denial reason’s required state and association with its alert. Filing a denial with a blank reason sent zero writes in the screenshot session. The optional grant remained independent of the denial form. Completed synthetic requests exposed history and no decision action.
- The three seeded development personas opened the profile with the existing assigned role. Keyboard edit moved focus to Department and Tab reached Position, Save and Cancel. Cancel returned focus to Edit profile with zero live profile writes. An intercepted validation error retained the draft. The retry sent only Department and Position, announced success and returned focus to Edit profile.
- Eight PNGs were byte-identical to Phase 20 across researcher Home, catalogue, Explore, Charts, access request and governed download. The desktop chart’s keyboard-adjustable split and the mobile stack passed. Six PNGs matched the Phase 19 institutional sign-in, account request and verification captures at 1440 × 900 and 390 × 844. [Matching captures](screenshots/README.md#visual-regression-comparisons)
- Browser and source checks covered wrong-role navigation, coordinator scope, multipart upload and overwrite rejection, server check presentation, identifier exclusion, preparation eligibility, required denial reasons, independent grants, scoped activity, the existing CSRF header and missing-cookie assertions, and the denied and simulated no-file cases. The full suite exercised these paths using demo data or adapter interceptions. No tests, test server configuration or fixtures changed during Phase 21.

Visual checks used local seeded sessions and isolated synthetic responses. Live institutional OIDC, governed exports, audit receipt confirmation, formal accessibility certification and staging acceptance are outside this evidence. Profile edits, workflow mutations and access decisions in the test suite used isolated fixtures. Visual evidence required no live record changes or external translation requests.

## Final Git inventory

`git status --short` reported the combined Phase 18–21 working tree.

```text
 M frontend/playwright.config.ts
 M frontend/src/accounts.tsx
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
?? docs/frontend/phase-21/
?? frontend/src/authenticated.css
?? frontend/src/operations.css
?? frontend/src/researcher.css
?? frontend/tests/e2e/csrf-fixture.ts
?? frontend/tests/vite.config.ts
```

`git diff --stat` reported 16 tracked files, 340 insertions and 163 deletions across the combined phases. It excludes untracked additions. The starting Phase 20 snapshot hashed 158 source, test and prior-documentation files. Only `accounts.tsx`, `activity.tsx`, `app.tsx`, `main.tsx` and `workflow-pages.tsx` differed. Direct source diff review confirmed the intended JSX, presentation and focus changes. The Phase 21 additions are `frontend/src/operations.css` and `docs/frontend/phase-21/`.

Both `git diff --name-only 970269f -- backend/ infra/ deploy/ .github/ Dockerfile docker-compose.yml` and `git ls-files --others --exclude-standard -- backend/ infra/ deploy/ .github/ Dockerfile docker-compose.yml` returned empty. Backend code, APIs, authentication, authorization, security logic, infrastructure, deployment configuration, TRE-QA and TRE-PROD were unchanged. Branch, HEAD and remotes were preserved.
