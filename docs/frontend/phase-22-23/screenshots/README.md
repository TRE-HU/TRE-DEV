# Curated final screenshot evidence

The [side-by-side comparison](check-and-review-comparison.png) puts the Phase 19 and final Check Report and Review Request next to each other at 1440 × 900. Both pairs use synthetic fixtures in equivalent failed and pending states, respectively. The report puts blocking issues first, while the review places rationale alongside the active decision.

Local images use the running development backend and seeded personas. Fixtures are synthetic browser interceptions. The isolated integration run produced execution results without screenshots. The curated set reuses approved Phase 20–21 files, including final templates reviewed against the [Phase 18 baseline](../../phase-18/screenshots/README.md). The [Phase 20](../../phase-20/screenshots/README.md) and [Phase 21](../../phase-21/screenshots/README.md) indexes cover the other inventory rows and variants.

| View | Route | Viewport | Data and state | Final | Matching or closest baseline |
|---|---|---|---|---|---|
| Researcher Home | `/` | 1920 × 1080 | Local | [Capture](../../phase-20/screenshots/after/home-1920x1080.png) | [Earlier capture](../../phase-18/screenshots/before/researcher-home-1920x1080.png) |
| Researcher catalogue | `/discover` | 1024 × 768 | Fixture | [Capture](../../phase-20/screenshots/after/discovery-catalogue-1024x768.png) | — |
| Dataset metadata | `/projects/p/datasets/d` | 1440 × 900 | Fixture | [Capture](../../phase-20/screenshots/after/dataset-metadata-1440x900.png) | [Earlier capture](../../phase-18/screenshots/before/researcher-fixture-metadata-1440x900.png) |
| Explore | `/projects/p/datasets/d/analysis` | 1920 × 1080 | Fixture | [Capture](../../phase-20/screenshots/after/explore-1920x1080.png) | [Earlier capture](../../phase-18/screenshots/before/researcher-fixture-analysis-1920x1080.png) |
| Charts | `/projects/p/datasets/d/analysis?tab=charts` | 1440 × 900 | Fixture | [Capture](../../phase-20/screenshots/after/charts-1440x900.png) | [Earlier capture](../../phase-18/screenshots/before/researcher-fixture-charts-1440x900.png) |
| Governed download | `/projects/p/datasets/d/download` | 1280 × 800 | Fixture | [Capture](../../phase-20/screenshots/after/governed-download-1280x800.png) | [Earlier capture](../../phase-18/screenshots/before/researcher-fixture-download-1280x800.png) |
| Coordinator Home | `/` | 1920 × 1080 | Local | [Capture](../../phase-21/screenshots/after/coordinator-home-1920x1080.png) | [Earlier capture](../../phase-18/screenshots/before/coordinator-home-1920x1080.png) |
| Selected upload | `/coordinator/uploads/new` | 1440 × 900 | Local + synthetic file choice | [Capture](../../phase-21/screenshots/after/coordinator-upload-selected-1440x900.png) | — |
| Check Report | `/coordinator/datasets/d/check` | 1440 × 900 | Fixture, failed | [Capture](../../phase-21/screenshots/after/coordinator-check-failed-1440x900.png) | [Earlier capture](../../phase-19/screenshots/after/coordinator-fixture-check-failed-1440x900.png) |
| Local Terms | `/coordinator/datasets/d/local-terms` | 1440 × 900 | Fixture | [Capture](../../phase-21/screenshots/after/coordinator-local-terms-1440x900.png) | [Earlier capture](../../phase-18/screenshots/before/coordinator-fixture-local-terms-1440x900.png) |
| Prepare | `/coordinator/datasets/d/prepare` | 1024 × 768 | Fixture, blocked | [Capture](../../phase-21/screenshots/after/coordinator-prepare-blocked-1024x768.png) | [Earlier capture](../../phase-18/screenshots/before/coordinator-fixture-prepare-1024x768.png) |
| Custodian Home | `/` | 1280 × 800 | Local | [Capture](../../phase-21/screenshots/after/custodian-home-1280x800.png) | [Earlier capture](../../phase-18/screenshots/before/custodian-home-1280x800.png) |
| Review Queue | `/custodian/requests` | 1440 × 900 | Fixture | [Capture](../../phase-21/screenshots/after/custodian-queue-populated-1440x900.png) | [Earlier capture](../../phase-18/screenshots/before/custodian-fixture-queue-1440x900.png) |
| Review Request | `/custodian/requests/a` | 1440 × 900 | Fixture, pending | [Capture](../../phase-21/screenshots/after/custodian-review-1440x900.png) | [Earlier capture](../../phase-19/screenshots/after/custodian-fixture-review-1440x900.png) |
| Denial | `/custodian/requests/a` | 1440 × 900 | Fixture, validation | [Capture](../../phase-21/screenshots/after/custodian-denial-validation-1440x900.png) | [Earlier capture](../../phase-19/screenshots/after/custodian-fixture-denial-validation-1440x900.png) |
| Account profile | `/account/profile` | 768 × 1024 | Local seeded researcher | [Capture](../../phase-21/screenshots/after/account-profile-768x1024.png) | [Earlier capture](../../phase-19/screenshots/after/researcher-profile-768x1024.png) |
| Mobile researcher navigation and Explore | `/projects/p/datasets/d/analysis` | 390 × 844 | Fixture | [Capture](../../phase-20/screenshots/after/explore-390x844.png) | [Earlier capture](../../phase-18/screenshots/before/researcher-fixture-analysis-390x844.png) |
| Mobile Charts | `/projects/p/datasets/d/analysis?tab=charts` | 390 × 844 | Fixture | [Capture](../../phase-20/screenshots/after/charts-390x844.png) | — |
| Mobile upload | `/coordinator/uploads/new` | 390 × 844 | Local | [Capture](../../phase-21/screenshots/after/coordinator-upload-390x844.png) | [Earlier capture](../../phase-18/screenshots/before/coordinator-upload-390x844.png) |
| Mobile review | `/custodian/requests/a` | 390 × 844 | Fixture, denial | [Capture](../../phase-21/screenshots/after/custodian-review-mobile-390x844.png) | [Earlier capture](../../phase-19/screenshots/after/custodian-fixture-review-390x844.png) |

## Visual parity

Fresh Phase 22–23 captures matched these PNGs byte for byte. Identical files were reused.

| Guest surface | 1440 × 900 | 390 × 844 |
|---|---|---|
| Institutional sign-in | [Phase 19](../../phase-19/screenshots/after/guest-sign-in-1440x900.png) | [Phase 19](../../phase-19/screenshots/after/guest-sign-in-390x844.png) |
| Account request | [Phase 19](../../phase-19/screenshots/after/guest-account-request-1440x900.png) | [Phase 19](../../phase-19/screenshots/after/guest-account-request-390x844.png) |
| No-link verification | [Phase 19](../../phase-19/screenshots/after/guest-verification-1440x900.png) | [Phase 19](../../phase-19/screenshots/after/guest-verification-390x844.png) |

Eight researcher comparisons also matched Phase 20. [Home](../../phase-20/screenshots/after/home-1920x1080.png) · [Catalogue](../../phase-20/screenshots/after/discovery-catalogue-1024x768.png) · [Explore desktop](../../phase-20/screenshots/after/explore-1920x1080.png) · [Explore mobile](../../phase-20/screenshots/after/explore-390x844.png) · [Charts desktop](../../phase-20/screenshots/after/charts-1440x900.png) · [Charts mobile](../../phase-20/screenshots/after/charts-390x844.png) · [Access request](../../phase-20/screenshots/after/project-access-request-1440x900.png) · [Governed download](../../phase-20/screenshots/after/governed-download-1280x800.png)
