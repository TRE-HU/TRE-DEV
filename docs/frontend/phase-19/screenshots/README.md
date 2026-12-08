# Phase 19 screenshot evidence

All captures use local Vite, Chrome and a neutral pointer. **Live** means the existing local FastAPI service and seeded development accounts or a guest account surface. **Fixture** means a real development session with synthetic responses for the represented records. No persisted dataset, approval or file operation was used for the screenshot comparisons.

## Before and after

Compare the links below against the [Phase 18 baseline index](../../phase-18/screenshots/README.md). The current guest sign-in, account request and no-link verification screens also had a fresh pre-edit capture at each listed width. The identical post-change PNGs are linked here. Public Phase 17 links provide historical references for the indicated guest screens.

| Role | Route | Viewport | Source | Screenshots | Observed result |
|---|---|---|---|---|---|
| researcher | `/` | 1920 × 1080 | Live | [Before](../../phase-18/screenshots/before/researcher-home-1920x1080.png) · [After](after/researcher-home-1920x1080.png) | Larger title, panel padding and distinct role navigation. |
| researcher | `/` | 390 × 844 | Live | [Before](../../phase-18/screenshots/before/researcher-navigation-390x844.png) · [After](after/researcher-navigation-390x844.png) | Role links wrap and account and notifications remain visible. |
| researcher | `/projects` | 1280 × 800 | Live | [Before](../../phase-18/screenshots/before/researcher-projects-empty-1280x800.png) · [After](after/researcher-projects-empty-1280x800.png) | Compact empty table, clear control boundaries and count footer. |
| researcher | `/discover` | 1024 × 768 | Live | [Before](../../phase-18/screenshots/before/researcher-discovery-empty-1024x768.png) · [After](after/researcher-discovery-empty-1024x768.png) | Search, sort and empty message occupy a shorter working surface. |
| researcher | `/projects/p/datasets/d` | 1440 × 900 | Fixture | [Before](../../phase-18/screenshots/before/researcher-fixture-metadata-1440x900.png) · [After](after/researcher-fixture-metadata-1440x900.png) | Metadata groups, status labels and dictionary header share the new hierarchy. |
| researcher | `/projects/p/datasets/d` | 390 × 844 | Fixture | — · [After](after/researcher-fixture-metadata-390x844.png) | Metadata stacks and the dictionary keeps local table overflow. |
| researcher | `/projects/p/datasets/d/analysis` | 1920 × 1080 | Fixture | [Before](../../phase-18/screenshots/before/researcher-fixture-analysis-1920x1080.png) · [After](after/researcher-fixture-analysis-1920x1080.png) | Full-width analysis, visible scope and aligned numeric columns. |
| researcher | `/projects/p/datasets/d/analysis` | 390 × 844 | Fixture | [Before](../../phase-18/screenshots/before/researcher-fixture-analysis-390x844.png) · [After](after/researcher-fixture-analysis-390x844.png) | Both nav rows wrap and the spreadsheet retains local scrolling. |
| researcher | `/projects/p/datasets/d/analysis?tab=charts` | 1440 × 900 | Fixture | [Before](../../phase-18/screenshots/before/researcher-fixture-charts-1440x900.png) · [After](after/researcher-fixture-charts-1440x900.png) | The desktop split and bar chart remain visible with consistent controls. |
| researcher | `/account/profile` | 768 × 1024 | Live | [Before](../../phase-18/screenshots/before/researcher-profile-768x1024.png) · [After](after/researcher-profile-768x1024.png) | Profile summary and edit affordance use shared spacing and geometry. |
| coordinator | `/` | 1920 × 1080 | Live | [Before](../../phase-18/screenshots/before/coordinator-home-1920x1080.png) · [After](after/coordinator-home-1920x1080.png) | Shared masthead and clear intake actions. |
| coordinator | `/coordinator/uploads/new` | 768 × 1024 | Live | [Before](../../phase-18/screenshots/before/coordinator-upload-768x1024.png) · [After](after/coordinator-upload-768x1024.png) | Consistent input and file control boundaries, aligned upload options. |
| coordinator | `/coordinator/uploads/new` | 390 × 844 | Live | [Before](../../phase-18/screenshots/before/coordinator-upload-390x844.png) · [After](after/coordinator-upload-390x844.png) | Stacked form and comfortable file controls. |
| coordinator | `/coordinator/datasets/d/check` | 1440 × 900 | Fixture | [Before](../../phase-18/screenshots/before/coordinator-fixture-check-failed-1440x900.png) · [After](after/coordinator-fixture-check-failed-1440x900.png) | Readable failed status, styled dataset tabs and server report typography. |
| coordinator | `/coordinator/datasets/d/check` | 390 × 844 | Fixture | — · [After](after/coordinator-fixture-check-failed-390x844.png) | Dataset tabs wrap and the failed status is visible. |
| custodian | `/` | 1280 × 800 | Live | [Before](../../phase-18/screenshots/before/custodian-home-1280x800.png) · [After](after/custodian-home-1280x800.png) | Clear review action and role context in the shared shell. |
| custodian | `/custodian/requests/a` | 1440 × 900 | Fixture | [Before](../../phase-18/screenshots/before/custodian-fixture-review-1440x900.png) · [After](after/custodian-fixture-review-1440x900.png) | Structured request summary and legible approval controls. |
| custodian | `/custodian/requests/a` | 390 × 844 | Fixture | [Before](../../phase-18/screenshots/before/custodian-fixture-review-390x844.png) · [After](after/custodian-fixture-review-390x844.png) | Summary and decision stay in reading order on a narrow screen. |
| custodian | `/custodian/requests/a` | 1440 × 900 | Fixture | — · [After](after/custodian-fixture-denial-validation-1440x900.png) | Denial, existing missing-reason alert and danger action. |
| guest | `/` | 1440 × 900 | Live | [Before](../../phase-18/screenshots/before/guest-sign-in-1440x900.png) · [After](after/guest-sign-in-1440x900.png) | Identical to the matching fresh pre-edit capture. |
| guest | `/` | 390 × 844 | Live | [Before](../../screenshots/phase-17/after-390x844.png) · [After](after/guest-sign-in-390x844.png) | Identical to the matching fresh pre-edit capture. |
| guest | `/account/request` | 1440 × 900 | Live | [Before](../../screenshots/phase-17/registration-after.png) · [After](after/guest-account-request-1440x900.png) | Identical to the matching fresh pre-edit capture. |
| guest | `/account/request` | 390 × 844 | Live | — · [After](after/guest-account-request-390x844.png) | Identical to the matching fresh pre-edit capture. |
| guest | `/account/verify` | 1440 × 900 | Live | — · [After](after/guest-verification-1440x900.png) | No-link state matched its pre-edit capture. |
| guest | `/account/verify` | 390 × 844 | Live | — · [After](after/guest-verification-390x844.png) | No-link state matched its pre-edit capture. |

## Shell checkpoint before shared component changes

| Role | Route | Viewport | Source | Screenshot |
|---|---|---|---|---|
| researcher | `/` | 1440 × 900 | Live | [Checkpoint](checkpoint/researcher-home-1440x900.png) |
| researcher | `/` | 1920 × 1080 | Live | [Checkpoint](checkpoint/researcher-home-1920x1080.png) |
| researcher | `/` | 390 × 844 | Live | [Checkpoint](checkpoint/researcher-home-390x844.png) |
| coordinator | `/` | 1440 × 900 | Live | [Checkpoint](checkpoint/coordinator-home-1440x900.png) |
| coordinator | `/` | 1920 × 1080 | Live | [Checkpoint](checkpoint/coordinator-home-1920x1080.png) |
| coordinator | `/` | 390 × 844 | Live | [Checkpoint](checkpoint/coordinator-home-390x844.png) |
| custodian | `/` | 1440 × 900 | Live | [Checkpoint](checkpoint/custodian-home-1440x900.png) |
| custodian | `/` | 1920 × 1080 | Live | [Checkpoint](checkpoint/custodian-home-1920x1080.png) |
| custodian | `/` | 390 × 844 | Live | [Checkpoint](checkpoint/custodian-home-390x844.png) |
| researcher | `/projects/p/datasets/d/analysis?tab=charts` | 390 × 844 | Fixture | [Checkpoint](checkpoint/researcher-context-charts-390x844.png) |
