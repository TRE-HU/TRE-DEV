# Final frontend regression report

The commands below were executed on December 8, 2026 from `frontend/`, except the Git commands. Browser suites used the existing two desktop projects and isolated servers. Playwright JSON results were written to ignored `test-results/phase22-23-full.json` and `test-results/phase22-23-visual.json` using `PLAYWRIGHT_JSON_OUTPUT_FILE`.

| Command | Passed | Failed | Skipped | Blocked | Not executed |
|---|---:|---:|---:|---:|---:|
| `npm.cmd run type-check` | 1 gate | 0 | 0 | 0 | 0 |
| `npm.cmd run lint` | 1 gate | 0 | 0 | 0 | 0 |
| `npm.cmd test` | 14 | 0 | 0 | 0 | 0 |
| `npm.cmd run build` | 1 gate | 0 | 0 | 0 | 0 |
| `npm.cmd run test:production` | 1 | 0 | 0 | 0 | 0 |
| `npm.cmd run test:e2e -- --reporter=list,json --output test-results/phase22-23-full` | 49 | 0 | 0 | 0 | 0 |
| `npm.cmd run test:visual -- --reporter=list,json --output test-results/phase22-23-visual` | 18 | 0 | 0 | 0 | 0 |
| `node tests/integration/local-backend.mjs` | 1 scenario | 0 | 0 | 0 | 0 |

No Playwright case was flaky. The visual suite reran the tagged subset independently. Historical Phase 20/21 checkpoint counts are in the previous reports and are excluded from these totals. Formal staging QA and full assistive-technology review were not executed.

## Real isolated local integration

Reviewed `frontend/tests/integration/local-backend.mjs` and backend startup/configuration before running. Reused the existing backend virtual environment. Created a new temporary directory for the SPA, SQLite database and vault. Built with `npm.cmd run build -- --config tests/vite.config.ts --outDir $env:TRE_FRONTEND_DIST_DIR`, explicit same-origin FastAPI client settings and `VITE_TRE_CSRF_COOKIE=tre_csrf`. Started `python.exe -m uvicorn app.main:app --app-dir <repository>/backend --host 127.0.0.1 --port 4185 --no-access-log` from the temporary working directory. Set development identities, loopback origin, `TRE_ENFORCE_CSRF_TOKEN=true`, temporary storage and SQLite, and left external services unused. Verified health and creation of the dedicated database before running against `TRE_LOCAL_BACKEND_URL=http://127.0.0.1:4185`.

The production SPA blocked the guest route and opened the three seeded role sessions. The browser uploaded a synthetic CSV, confirmed structural dimensions, prepared/processed to AnalysisReady, discovered the dataset, created a project and access request, approved and granted download as custodian, explored the authorized data, generated a chart, saved a CSV attachment and verified the service's receipt. Successful writes ran under strict cookie CSRF. The script exercised the authorized path; fixture tests supply denial and missing-cookie coverage. Staging OIDC, live notifications, populated histories across all scopes, independent ledger integrity, and the separate Airlock process remain outside the smoke. The owned loopback process stopped and temporary resources were removed. The existing shared database and vault were outside this test.

## Regression and security evidence

- Phase 19C's isolated configuration, synthetic matching-cookie/header assertions, missing-cookie negative, service denial, malformed attachment, zero-file simulation and eligibility cases passed in the suites. The production bundle guard passed. The scoped activity fixtures preserved populated, unavailable and denied state coverage. [Phase 19C root-cause report](../phase-19/REGRESSION_STABILIZATION_REPORT.md)
- Six final guest PNGs matched Phase 19 baseline bytes at 1440 × 900 and 390 × 844 for institutional sign-in, account request and no-link verification. Eight matched Phase 20 researcher PNGs for Home, catalogue, Explore, Charts, access request and governed download. The same local Chrome channel, fixture state, viewport and neutral pointer position were used. The visual suite exercised additional account states. [Matching baseline images](screenshots/README.md#visual-parity)
- Development sign-in on existing local services opened the expected landing pages. Keyboard disclosures and protected URL/logout checks passed. The browser checks identified one implicit Chrome favicon fallback 404. The declared SVG returns 200 and matches the baseline. Expected negative-test responses remain visible in their intended tests. No frontend blockers remain in the exercised scope. [Staging and formal QA gates](QA_HANDOFF.md)

## Final Git checks

`git status --short` shows the approved Phase 18–21 working tree and the new acceptance directory.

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
?? docs/frontend/phase-22-23/
?? frontend/src/authenticated.css
?? frontend/src/operations.css
?? frontend/src/researcher.css
?? frontend/tests/e2e/csrf-fixture.ts
?? frontend/tests/vite.config.ts
```

- `git diff --stat` reported 16 tracked files, 340 insertions and 163 deletions. `git diff --name-status` reported those same 16 paths as modified. Untracked files were audited via `git ls-files --others --exclude-standard`. [Exact staging inventory](PR_SUMMARY_DRAFT.md#proposed-file-inventory)
- `git diff --name-only 970269f -- backend/ infra/ deploy/ .github/ Dockerfile docker-compose.yml` and `git ls-files --others --exclude-standard -- backend/ infra/ deploy/ .github/ Dockerfile docker-compose.yml` both returned empty.
- `git diff --check` passed and `git diff --cached --name-only` returned empty. Branch and HEAD remained at the approved baseline.
