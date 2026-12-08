# Draft pull request description

## Modernize the Global Health TRE authenticated frontend

This updates all 27 authenticated page inventory entries on `feature/inner-pages-redesign` from integrated baseline `970269fe69d8a69e3e28f43ba1f4fac9a10b1525`. Researchers get clearer project and dataset context, paged read-only analysis and a responsive chart workspace. Coordinators get clearer upload options, validation findings and preparation status. Custodians can review request rationale alongside approval and denial controls. The shared profile groups assigned institutional identity and editable professional details.

The same shell and semantic styles apply across roles. Navigation wraps at narrow widths, dense tables support local scrolling, and tested keyboard actions have visible focus and predictable focus restoration. The existing chart split remains adjustable on desktop. The scope is frontend presentation and accessibility, test-only stabilization and acceptance documentation.

The Playwright suite uses isolated Vite servers and synthetic CSRF fixtures. The matching credential checks, missing-cookie negative and zero-file download assertions were preserved. The production guard confirms test and demo behavior stays outside the built JavaScript.

### Verification

- 49 full Playwright and 18 visual Playwright instances passed with zero failures, skips or flakes.
- 14 unit tests, type-check, lint, build and the production bundle guard passed.
- Isolated FastAPI smoke passed from coordinator upload through valid access, chart, authorized CSV and receipt verification with enforced CSRF.
- Six institutional sign-in and pre-shell captures and eight representative researcher captures matched their approved baselines. Reflow was checked down to 320 CSS px.
- Reviewed the actual source diff for API calls, route/role restrictions, lifecycle, privacy, approval, chart and download behavior. Restricted backend and infrastructure paths have zero tracked or untracked changes.

[TRE-QA handoff](QA_HANDOFF.md) · [Acceptance matrix](FRONTEND_ACCEPTANCE_MATRIX.md) · [Regression evidence](FINAL_REGRESSION_REPORT.md) · [Screenshot index](screenshots/README.md)

### Reviewer checklist

- [ ] Compare failed validation, narrow navigation and custodian rationale/decision with the linked captures.
- [ ] Confirm the application and test diffs match the approved frontend scope.
- [ ] Confirm the isolated test harness and production exclusions are intact.
- [ ] Keep PR #13 identifier/reprocessing representation, PR #14 requested-download intent, and formal identity, governance and staged audit checks in the QA handoff.

## Proposed file inventory

Review these paths before staging. The index should exclude local environment files, SQLite and vault data, credentials and auth state, browser traces, temporary integration resources, dependencies, builds and `test-results/`.

<details>
<summary>Application source (13)</summary>

```text
frontend/src/accounts.tsx
frontend/src/activity.tsx
frontend/src/app.tsx
frontend/src/authenticated.css
frontend/src/catalogue.tsx
frontend/src/charts.tsx
frontend/src/download.tsx
frontend/src/explore.tsx
frontend/src/main.tsx
frontend/src/operations.css
frontend/src/researcher.css
frontend/src/ui.tsx
frontend/src/workflow-pages.tsx
```

</details>

<details>
<summary>Test configuration (2)</summary>

```text
frontend/playwright.config.ts
frontend/tests/vite.config.ts
```

</details>

<details>
<summary>Test source (6)</summary>

```text
frontend/tests/e2e/audit.spec.ts
frontend/tests/e2e/csrf-fixture.ts
frontend/tests/e2e/fastapi-adapter.spec.ts
frontend/tests/e2e/http-adapter.spec.ts
frontend/tests/e2e/onboarding.spec.ts
frontend/tests/e2e/researcher.spec.ts
```

</details>

<details>
<summary>Design and implementation documentation (8)</summary>

```text
docs/frontend/phase-18/DESIGN_AUDIT.md
docs/frontend/phase-18/DESIGN_SYSTEM_PLAN.md
docs/frontend/phase-18/IMPLEMENTATION_ROADMAP.md
docs/frontend/phase-18/PAGE_REDESIGN_PLAN.md
docs/frontend/phase-18/REGRESSION_PLAN.md
docs/frontend/phase-19/IMPLEMENTATION_REPORT.md
docs/frontend/phase-20/IMPLEMENTATION_REPORT.md
docs/frontend/phase-21/IMPLEMENTATION_REPORT.md
```

</details>

<details>
<summary>Verification documentation and evidence indexes (14)</summary>

```text
docs/frontend/phase-18/screenshots/README.md
docs/frontend/phase-19/REGRESSION_STABILIZATION_REPORT.md
docs/frontend/phase-19/VERIFICATION_REPORT.md
docs/frontend/phase-19/screenshots/README.md
docs/frontend/phase-20/VERIFICATION_REPORT.md
docs/frontend/phase-20/screenshots/README.md
docs/frontend/phase-21/VERIFICATION_REPORT.md
docs/frontend/phase-21/screenshots/README.md
docs/frontend/phase-22-23/FINAL_REGRESSION_REPORT.md
docs/frontend/phase-22-23/FRONTEND_ACCEPTANCE_MATRIX.md
docs/frontend/phase-22-23/FRONTEND_ACCEPTANCE_REPORT.md
docs/frontend/phase-22-23/PR_SUMMARY_DRAFT.md
docs/frontend/phase-22-23/QA_HANDOFF.md
docs/frontend/phase-22-23/screenshots/README.md
```

</details>

<details>
<summary>Approved screenshots (113)</summary>

```text
docs/frontend/phase-18/screenshots/before/coordinator-datasets-empty-1440x900.png
docs/frontend/phase-18/screenshots/before/coordinator-fixture-check-failed-1440x900.png
docs/frontend/phase-18/screenshots/before/coordinator-fixture-local-terms-1440x900.png
docs/frontend/phase-18/screenshots/before/coordinator-fixture-prepare-1024x768.png
docs/frontend/phase-18/screenshots/before/coordinator-home-1920x1080.png
docs/frontend/phase-18/screenshots/before/coordinator-upload-390x844.png
docs/frontend/phase-18/screenshots/before/coordinator-upload-768x1024.png
docs/frontend/phase-18/screenshots/before/custodian-fixture-denial-form-1440x900.png
docs/frontend/phase-18/screenshots/before/custodian-fixture-queue-1440x900.png
docs/frontend/phase-18/screenshots/before/custodian-fixture-review-1440x900.png
docs/frontend/phase-18/screenshots/before/custodian-fixture-review-390x844.png
docs/frontend/phase-18/screenshots/before/custodian-home-1280x800.png
docs/frontend/phase-18/screenshots/before/custodian-queue-empty-1440x900.png
docs/frontend/phase-18/screenshots/before/guest-sign-in-1440x900.png
docs/frontend/phase-18/screenshots/before/researcher-discovery-empty-1024x768.png
docs/frontend/phase-18/screenshots/before/researcher-fixture-analysis-1920x1080.png
docs/frontend/phase-18/screenshots/before/researcher-fixture-analysis-390x844.png
docs/frontend/phase-18/screenshots/before/researcher-fixture-charts-1440x900.png
docs/frontend/phase-18/screenshots/before/researcher-fixture-discovery-request-1440x900.png
docs/frontend/phase-18/screenshots/before/researcher-fixture-download-1280x800.png
docs/frontend/phase-18/screenshots/before/researcher-fixture-metadata-1440x900.png
docs/frontend/phase-18/screenshots/before/researcher-home-1920x1080.png
docs/frontend/phase-18/screenshots/before/researcher-navigation-390x844.png
docs/frontend/phase-18/screenshots/before/researcher-profile-768x1024.png
docs/frontend/phase-18/screenshots/before/researcher-projects-empty-1280x800.png
docs/frontend/phase-19/screenshots/after/coordinator-fixture-check-failed-1440x900.png
docs/frontend/phase-19/screenshots/after/coordinator-fixture-check-failed-390x844.png
docs/frontend/phase-19/screenshots/after/coordinator-home-1920x1080.png
docs/frontend/phase-19/screenshots/after/coordinator-upload-390x844.png
docs/frontend/phase-19/screenshots/after/coordinator-upload-768x1024.png
docs/frontend/phase-19/screenshots/after/custodian-fixture-denial-validation-1440x900.png
docs/frontend/phase-19/screenshots/after/custodian-fixture-review-1440x900.png
docs/frontend/phase-19/screenshots/after/custodian-fixture-review-390x844.png
docs/frontend/phase-19/screenshots/after/custodian-home-1280x800.png
docs/frontend/phase-19/screenshots/after/guest-account-request-1440x900.png
docs/frontend/phase-19/screenshots/after/guest-account-request-390x844.png
docs/frontend/phase-19/screenshots/after/guest-sign-in-1440x900.png
docs/frontend/phase-19/screenshots/after/guest-sign-in-390x844.png
docs/frontend/phase-19/screenshots/after/guest-verification-1440x900.png
docs/frontend/phase-19/screenshots/after/guest-verification-390x844.png
docs/frontend/phase-19/screenshots/after/researcher-discovery-empty-1024x768.png
docs/frontend/phase-19/screenshots/after/researcher-fixture-analysis-1920x1080.png
docs/frontend/phase-19/screenshots/after/researcher-fixture-analysis-390x844.png
docs/frontend/phase-19/screenshots/after/researcher-fixture-charts-1440x900.png
docs/frontend/phase-19/screenshots/after/researcher-fixture-metadata-1440x900.png
docs/frontend/phase-19/screenshots/after/researcher-fixture-metadata-390x844.png
docs/frontend/phase-19/screenshots/after/researcher-home-1920x1080.png
docs/frontend/phase-19/screenshots/after/researcher-navigation-390x844.png
docs/frontend/phase-19/screenshots/after/researcher-profile-768x1024.png
docs/frontend/phase-19/screenshots/after/researcher-projects-empty-1280x800.png
docs/frontend/phase-19/screenshots/checkpoint/coordinator-home-1440x900.png
docs/frontend/phase-19/screenshots/checkpoint/coordinator-home-1920x1080.png
docs/frontend/phase-19/screenshots/checkpoint/coordinator-home-390x844.png
docs/frontend/phase-19/screenshots/checkpoint/custodian-home-1440x900.png
docs/frontend/phase-19/screenshots/checkpoint/custodian-home-1920x1080.png
docs/frontend/phase-19/screenshots/checkpoint/custodian-home-390x844.png
docs/frontend/phase-19/screenshots/checkpoint/researcher-context-charts-390x844.png
docs/frontend/phase-19/screenshots/checkpoint/researcher-home-1440x900.png
docs/frontend/phase-19/screenshots/checkpoint/researcher-home-1920x1080.png
docs/frontend/phase-19/screenshots/checkpoint/researcher-home-390x844.png
docs/frontend/phase-20/screenshots/after/associated-datasets-1280x800.png
docs/frontend/phase-20/screenshots/after/charts-1440x900.png
docs/frontend/phase-20/screenshots/after/charts-390x844.png
docs/frontend/phase-20/screenshots/after/cohort-suppression-1440x900.png
docs/frontend/phase-20/screenshots/after/dataset-metadata-1440x900.png
docs/frontend/phase-20/screenshots/after/dataset-metadata-390x844.png
docs/frontend/phase-20/screenshots/after/discovery-access-request-1440x900.png
docs/frontend/phase-20/screenshots/after/discovery-catalogue-1024x768.png
docs/frontend/phase-20/screenshots/after/discovery-details-1440x900.png
docs/frontend/phase-20/screenshots/after/discovery-empty-1024x768.png
docs/frontend/phase-20/screenshots/after/download-history-1024x768.png
docs/frontend/phase-20/screenshots/after/explore-1920x1080.png
docs/frontend/phase-20/screenshots/after/explore-390x844.png
docs/frontend/phase-20/screenshots/after/explore-applied-filters-1280x800.png
docs/frontend/phase-20/screenshots/after/explore-filter-editor-1280x800.png
docs/frontend/phase-20/screenshots/after/explore-service-error-1280x800.png
docs/frontend/phase-20/screenshots/after/governed-download-1280x800.png
docs/frontend/phase-20/screenshots/after/governed-download-denied-390x844.png
docs/frontend/phase-20/screenshots/after/home-1920x1080.png
docs/frontend/phase-20/screenshots/after/personal-activity-768x1024.png
docs/frontend/phase-20/screenshots/after/project-access-request-1440x900.png
docs/frontend/phase-20/screenshots/after/project-access-validation-390x844.png
docs/frontend/phase-20/screenshots/after/project-activity-1440x900.png
docs/frontend/phase-20/screenshots/after/project-analysis-1280x800.png
docs/frontend/phase-20/screenshots/after/project-overview-1440x900.png
docs/frontend/phase-20/screenshots/after/project-requests-1440x900.png
docs/frontend/phase-20/screenshots/after/projects-create-1440x900.png
docs/frontend/phase-20/screenshots/after/projects-empty-1280x800.png
docs/frontend/phase-21/screenshots/after/account-profile-768x1024.png
docs/frontend/phase-21/screenshots/after/account-profile-coordinator-1440x900.png
docs/frontend/phase-21/screenshots/after/account-profile-edit-390x844.png
docs/frontend/phase-21/screenshots/after/coordinator-check-failed-1440x900.png
docs/frontend/phase-21/screenshots/after/coordinator-check-failed-390x844.png
docs/frontend/phase-21/screenshots/after/coordinator-dataset-activity-1024x768.png
docs/frontend/phase-21/screenshots/after/coordinator-datasets-empty-1440x900.png
docs/frontend/phase-21/screenshots/after/coordinator-datasets-mixed-1280x800.png
docs/frontend/phase-21/screenshots/after/coordinator-home-1920x1080.png
docs/frontend/phase-21/screenshots/after/coordinator-local-terms-1440x900.png
docs/frontend/phase-21/screenshots/after/coordinator-prepare-blocked-1024x768.png
docs/frontend/phase-21/screenshots/after/coordinator-prepare-ready-1440x900.png
docs/frontend/phase-21/screenshots/after/coordinator-translation-dialog-390x844.png
docs/frontend/phase-21/screenshots/after/coordinator-upload-390x844.png
docs/frontend/phase-21/screenshots/after/coordinator-upload-768x1024.png
docs/frontend/phase-21/screenshots/after/coordinator-upload-selected-1440x900.png
docs/frontend/phase-21/screenshots/after/custodian-approval-grant-1440x900.png
docs/frontend/phase-21/screenshots/after/custodian-decision-history-1440x900.png
docs/frontend/phase-21/screenshots/after/custodian-denial-validation-1440x900.png
docs/frontend/phase-21/screenshots/after/custodian-home-1280x800.png
docs/frontend/phase-21/screenshots/after/custodian-queue-empty-1440x900.png
docs/frontend/phase-21/screenshots/after/custodian-queue-populated-1440x900.png
docs/frontend/phase-21/screenshots/after/custodian-review-1440x900.png
docs/frontend/phase-21/screenshots/after/custodian-review-mobile-390x844.png
docs/frontend/phase-22-23/screenshots/check-and-review-comparison.png
```

</details>
