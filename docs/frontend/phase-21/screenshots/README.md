# Phase 21 screenshot index

24 after captures cover all 11 templates. **Local** uses the existing development backend with seeded test personas. **Fixture** uses contract-shaped synthetic data intercepted in a disposable browser context. **Local + file** selects a tiny synthetic CSV without uploading it. A dash indicates no historical capture of that state. Where the earlier state differs, the linked image shows the available layout counterpart. Full-page captures retain the listed viewport width and may extend beyond the listed height.

| Role | Route | Viewport | After | Data source | State and observed change | Baseline |
|---|---|---|---|---|---|---|
| Coordinator | `/` | 1920 × 1080 | [Capture](after/coordinator-home-1920x1080.png) | Local | Intake entry and both existing actions | [Phase 19](../../phase-19/screenshots/after/coordinator-home-1920x1080.png) |
| Coordinator | `/coordinator/datasets` | 1440 × 900 | [Capture](after/coordinator-datasets-empty-1440x900.png) | Local | Empty list, aligned controls and upload entry | [Phase 18](../../phase-18/screenshots/before/coordinator-datasets-empty-1440x900.png) |
| Coordinator | `/coordinator/datasets` | 1280 × 800 | [Capture](after/coordinator-datasets-mixed-1280x800.png) | Fixture | All A6 states, filter and clearer row actions | — |
| Coordinator | `/coordinator/uploads/new` | 768 × 1024 | [Capture](after/coordinator-upload-768x1024.png) | Local | File and metadata columns, both intake options | [Phase 19](../../phase-19/screenshots/after/coordinator-upload-768x1024.png) |
| Coordinator | `/coordinator/uploads/new` | 390 × 844 | [Capture](after/coordinator-upload-390x844.png) | Local | Full-page mobile stacking with submission visible in the document | [Phase 19](../../phase-19/screenshots/after/coordinator-upload-390x844.png) |
| Coordinator | `/coordinator/uploads/new` | 1440 × 900 | [Capture](after/coordinator-upload-selected-1440x900.png) | Local + file | Synthetic file selected with replace/remove controls | — |
| Coordinator | `/coordinator/datasets/d/check` | 1440 × 900 | [Capture](after/coordinator-check-failed-1440x900.png) | Fixture | Blocking verdict above distinct warnings and dimensions | [Phase 19](../../phase-19/screenshots/after/coordinator-fixture-check-failed-1440x900.png) |
| Coordinator | `/coordinator/datasets/d/check` | 390 × 844 | [Capture](after/coordinator-check-failed-390x844.png) | Fixture | Full-page mobile layout puts verdict and issues before metadata | [Phase 19](../../phase-19/screenshots/after/coordinator-fixture-check-failed-390x844.png) |
| Coordinator | `/coordinator/datasets/d/local-terms` | 1440 × 900 | [Capture](after/coordinator-local-terms-1440x900.png) | Fixture | Existing answer review, outstanding terms and dictionary separated by purpose | [Phase 18](../../phase-18/screenshots/before/coordinator-fixture-local-terms-1440x900.png) |
| Coordinator | `/coordinator/datasets/d/local-terms` | 390 × 844 | [Capture](after/coordinator-translation-dialog-390x844.png) | Fixture | Named modal with current question and actions | — |
| Coordinator | `/coordinator/datasets/d/prepare` | 1024 × 768 | [Capture](after/coordinator-prepare-blocked-1024x768.png) | Fixture | Check failure and disabled Prepare in the same flow | [Phase 18](../../phase-18/screenshots/before/coordinator-fixture-prepare-1024x768.png) |
| Coordinator | `/coordinator/datasets/d/prepare` | 1440 × 900 | [Capture](after/coordinator-prepare-ready-1440x900.png) | Fixture | Analysis ready with prepared dictionary and provenance | — |
| Coordinator | `/coordinator/datasets/d/activity` | 1024 × 768 | [Capture](after/coordinator-dataset-activity-1024x768.png) | Fixture | Scoped paged event and keyboard-scrollable table | — |
| Custodian | `/` | 1280 × 800 | [Capture](after/custodian-home-1280x800.png) | Local | Compact review queue entry | [Phase 19](../../phase-19/screenshots/after/custodian-home-1280x800.png) |
| Custodian | `/custodian/requests` | 1440 × 900 | [Capture](after/custodian-queue-empty-1440x900.png) | Local | Empty list under aligned controls | [Phase 18](../../phase-18/screenshots/before/custodian-queue-empty-1440x900.png) |
| Custodian | `/custodian/requests` | 1440 × 900 | [Capture](after/custodian-queue-populated-1440x900.png) | Fixture | Labeled pending and approved rows in All requests | [Phase 18](../../phase-18/screenshots/before/custodian-fixture-queue-1440x900.png) |
| Custodian | `/custodian/requests/a` | 1440 × 900 | [Capture](after/custodian-review-1440x900.png) | Fixture | Requester, project and rationale alongside pending decision | [Phase 19](../../phase-19/screenshots/after/custodian-fixture-review-1440x900.png) |
| Custodian | `/custodian/requests/a` | 1440 × 900 | [Capture](after/custodian-approval-grant-1440x900.png) | Fixture | Optional download grant selected without submission | — |
| Custodian | `/custodian/requests/a` | 1440 × 900 | [Capture](after/custodian-denial-validation-1440x900.png) | Fixture | Required reason and associated error beside the evidence | [Phase 19](../../phase-19/screenshots/after/custodian-fixture-denial-validation-1440x900.png) |
| Custodian | `/custodian/requests/a` | 390 × 844 | [Capture](after/custodian-review-mobile-390x844.png) | Fixture | Full-page request evidence and denial validation in reading order | [Phase 19](../../phase-19/screenshots/after/custodian-fixture-review-390x844.png) |
| Custodian | `/custodian/requests/b` | 1440 × 900 | [Capture](after/custodian-decision-history-1440x900.png) | Fixture | Full-page recorded decision and scoped history with synthetic actor and timestamp | — |
| Researcher | `/account/profile` | 768 × 1024 | [Capture](after/account-profile-768x1024.png) | Local | Read-only identity adjacent to editable professional details | [Phase 19](../../phase-19/screenshots/after/researcher-profile-768x1024.png) |
| Coordinator | `/account/profile` | 1440 × 900 | [Capture](after/account-profile-coordinator-1440x900.png) | Local | Assigned role and verification in the identity panel | — |
| Custodian | `/account/profile` | 390 × 844 | [Capture](after/account-profile-edit-390x844.png) | Local | Full-page edit state with two labeled fields and Save/Cancel | — |

## Visual regression comparisons

Recaptured at the same viewports with the same data and interaction states. All 14 PNG comparisons were byte-identical. The links below point to the matching historical evidence.

| Surface and route | Data source | Matching evidence |
|---|---|---|
| Researcher home `/` | Local | [1920 × 1080](../../phase-20/screenshots/after/home-1920x1080.png) |
| Dataset catalogue `/discover` | Fixture | [1024 × 768](../../phase-20/screenshots/after/discovery-catalogue-1024x768.png) |
| Explore `/projects/p/datasets/d/analysis` | Fixture | [1920 × 1080](../../phase-20/screenshots/after/explore-1920x1080.png) · [390 × 844](../../phase-20/screenshots/after/explore-390x844.png) |
| Charts `/projects/p/datasets/d/analysis?tab=charts` | Fixture | [1440 × 900](../../phase-20/screenshots/after/charts-1440x900.png) · [390 × 844](../../phase-20/screenshots/after/charts-390x844.png) |
| Project access request `/projects/p/datasets/d/request` | Fixture | [1440 × 900](../../phase-20/screenshots/after/project-access-request-1440x900.png) |
| Governed download `/projects/p/datasets/d/download` | Fixture | [1280 × 800](../../phase-20/screenshots/after/governed-download-1280x800.png) |
| Institutional sign-in `/` | Local, guest | [1440 × 900](../../phase-19/screenshots/after/guest-sign-in-1440x900.png) · [390 × 844](../../phase-19/screenshots/after/guest-sign-in-390x844.png) |
| Account request `/account/request` | Local, guest | [1440 × 900](../../phase-19/screenshots/after/guest-account-request-1440x900.png) · [390 × 844](../../phase-19/screenshots/after/guest-account-request-390x844.png) |
| Verification without a link `/account/verify` | Local, guest | [1440 × 900](../../phase-19/screenshots/after/guest-verification-1440x900.png) · [390 × 844](../../phase-19/screenshots/after/guest-verification-390x844.png) |
