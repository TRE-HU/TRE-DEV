# Phase 18 baseline screenshot index

Captured from the running local Vite app at commit `970269f` using Playwright with installed Chrome. Live means local FastAPI or an empty/default form in a live session. Fixture means browser-intercepted synthetic application data while keeping the real development session. The project, dataset and request keys `p`, `d` and `a` are fixture keys. No browser storage files, network traces, downloaded files or raw clinical records are included. Identity visible in the shell and profile comes from seeded development personas. Files represent the existing interface.

| Screenshot | Role | Viewport | Route | State | Data |
|---|---|---|---|---|---|
| [coordinator-datasets-empty-1440x900.png](before/coordinator-datasets-empty-1440x900.png) | coordinator | 1440 × 900 | `/coordinator/datasets` | Empty contributed dataset list | Live local |
| [coordinator-fixture-check-failed-1440x900.png](before/coordinator-fixture-check-failed-1440x900.png) | coordinator | 1440 × 900 | `/coordinator/datasets/d/check` | Server-shaped blocking check report | Synthetic interception |
| [coordinator-fixture-local-terms-1440x900.png](before/coordinator-fixture-local-terms-1440x900.png) | coordinator | 1440 × 900 | `/coordinator/datasets/d/local-terms` | Checked dataset and local terms form | Synthetic interception |
| [coordinator-fixture-prepare-1024x768.png](before/coordinator-fixture-prepare-1024x768.png) | coordinator | 1024 × 768 | `/coordinator/datasets/d/prepare` | Preparation blocked by failed check | Synthetic interception |
| [coordinator-home-1920x1080.png](before/coordinator-home-1920x1080.png) | coordinator | 1920 × 1080 | `/` | Coordinator home | Live local |
| [coordinator-upload-390x844.png](before/coordinator-upload-390x844.png) | coordinator | 390 × 844 | `/coordinator/uploads/new` | Initial upload form, stacked | Live local |
| [coordinator-upload-768x1024.png](before/coordinator-upload-768x1024.png) | coordinator | 768 × 1024 | `/coordinator/uploads/new` | Initial upload form and options | Live local |
| [custodian-fixture-denial-form-1440x900.png](before/custodian-fixture-denial-form-1440x900.png) | custodian | 1440 × 900 | `/custodian/requests/a` | Denial selected, blank reason, no submission | Synthetic interception |
| [custodian-fixture-queue-1440x900.png](before/custodian-fixture-queue-1440x900.png) | custodian | 1440 × 900 | `/custodian/requests` | Synthetic submitted request | Synthetic interception |
| [custodian-fixture-review-1440x900.png](before/custodian-fixture-review-1440x900.png) | custodian | 1440 × 900 | `/custodian/requests/a` | Pending review with approve selected | Synthetic interception |
| [custodian-fixture-review-390x844.png](before/custodian-fixture-review-390x844.png) | custodian | 390 × 844 | `/custodian/requests/a` | Pending review on narrow viewport | Synthetic interception |
| [custodian-home-1280x800.png](before/custodian-home-1280x800.png) | custodian | 1280 × 800 | `/` | Custodian home | Live local |
| [custodian-queue-empty-1440x900.png](before/custodian-queue-empty-1440x900.png) | custodian | 1440 × 900 | `/custodian/requests` | Empty queue | Live local |
| [guest-sign-in-1440x900.png](before/guest-sign-in-1440x900.png) | guest | 1440 × 900 | `/` | Institutional sign-in in a fresh browser session | Live local |
| [researcher-discovery-empty-1024x768.png](before/researcher-discovery-empty-1024x768.png) | researcher | 1024 × 768 | `/discover` | Empty platform catalogue | Live local |
| [researcher-fixture-analysis-1920x1080.png](before/researcher-fixture-analysis-1920x1080.png) | researcher | 1920 × 1080 | `/projects/p/datasets/d/analysis` | Three columns, 25 displayed synthetic rows and 28 total | Synthetic interception |
| [researcher-fixture-analysis-390x844.png](before/researcher-fixture-analysis-390x844.png) | researcher | 390 × 844 | `/projects/p/datasets/d/analysis` | Synthetic grid and horizontal navigation on mobile | Synthetic interception |
| [researcher-fixture-charts-1440x900.png](before/researcher-fixture-charts-1440x900.png) | researcher | 1440 × 900 | `/projects/p/datasets/d/analysis?tab=charts` | Generated bar chart with spreadsheet/configuration split | Synthetic interception |
| [researcher-fixture-discovery-request-1440x900.png](before/researcher-fixture-discovery-request-1440x900.png) | researcher | 1440 × 900 | `/discover/d/request` | Project selection before submission | Synthetic interception |
| [researcher-fixture-download-1280x800.png](before/researcher-fixture-download-1280x800.png) | researcher | 1280 × 800 | `/projects/p/datasets/d/download` | Download grant on file, no file requested | Synthetic interception |
| [researcher-fixture-metadata-1440x900.png](before/researcher-fixture-metadata-1440x900.png) | researcher | 1440 × 900 | `/projects/p/datasets/d` | Metadata and safe-field dictionary | Synthetic interception |
| [researcher-home-1920x1080.png](before/researcher-home-1920x1080.png) | researcher | 1920 × 1080 | `/` | Research workspace entry | Live local |
| [researcher-navigation-390x844.png](before/researcher-navigation-390x844.png) | researcher | 390 × 844 | `/` | Researcher navigation and stacked workspace | Live local |
| [researcher-profile-768x1024.png](before/researcher-profile-768x1024.png) | researcher | 768 × 1024 | `/account/profile` | Seeded development profile | Live local |
| [researcher-projects-empty-1280x800.png](before/researcher-projects-empty-1280x800.png) | researcher | 1280 × 800 | `/projects` | Empty project list | Live local |
