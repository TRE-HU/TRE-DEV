# Phase 20 researcher workspace modernization

Implemented on `feature/inner-pages-redesign` at original baseline `970269fe69d8a69e3e28f43ba1f4fac9a10b1525`. The starting tree contained the approved Phase 18 and 19 changes. The live local frontend and FastAPI health endpoint responded successfully. [Approved redesign matrix](../phase-18/PAGE_REDESIGN_PLAN.md)

## Phase 20A checkpoint

Explore and Charts now separate dataset identity and project governance from the analysis tools and results. The results pane groups column selection, filtering and the dictionary under a readable heading and identifies the data as read-only. Filter chips say Requested filters while the updated view is pending, then Applied filters when the corresponding result is available. The spreadsheet retains its sticky row and column headings, local scroll, numeric alignment, page size and counts.

Chart types remain Bar, Line, Scatter and Pie. The existing title and axis controls are arranged in an adaptive configuration form, with the generated SVG, legend and values under a separate preview heading. Data and configuration remain side by side on desktop and stack on narrow screens. The keyboard-operable table width control still changes the desktop split.

Before starting Phase 20B, reviewed Explore at 1920×1080 and 390×844 and Charts at 1440×900 and 390×844. Verified 320 px reflow with the mobile chart and filter form, and used Arrow Right to resize the desktop table. All **14 unit tests** and **20 focused browser instances** passed. The focused tests cover project scope, authorization failure, safe projection, typed filters, paging, chart calculations and governed downloads. [Verification report](VERIFICATION_REPORT.md) · [Screenshot index](screenshots/README.md)

## Phase 20B and 20C page results

| Researcher template | Existing route | Presentation change |
|---|---|---|
| Home | `/` | The project list keeps its primary entry action next to the heading, with dataset discovery and project continuation in a distinct access panel. |
| Projects | `/projects` | Project creation has a titled form and grouped actions. Search and the compact project list sit in a separate surface with a labeled scroll region. |
| Project overview | `/projects/:projectId` | The project description leads into a three-part summary using the existing dataset and grant totals. |
| Project analysis landing | `/projects/:projectId/analysis` | Project scope sits above eligible dataset entries, their readiness labels, and the existing Explore and Create chart links. |
| Project activity | `/projects/:projectId/activity` | Project scope, query controls and event details read in that order. Wide audit columns scroll within the table region. |
| Discovery catalogue | `/discover` | Search, existing facets, sort and clear controls align separately from the dataset results and pager. |
| Discovery dataset details | `/discover/:datasetId` | Description and provenance form the main reading column. Access and readiness are in a separate side section, followed by the full-width dictionary. |
| Discovery access request | `/discover/:datasetId/request` | The dataset context appears during project selection, then the shared request form places scope beside purpose and benefit. The project select has an explicit accessible label. |
| Associated datasets | `/projects/:projectId/datasets` | The project name anchors filters above the table. Readiness and project-specific access stay separate, and the row menu remains keyboard-operable in the local scroll region. |
| Project requests | `/projects/:projectId/requests` | Scoped requests keep dataset, purpose, benefit, status, submitted date and decision in distinct columns with wrapping decision details. |
| Dataset metadata | `/projects/:projectId/datasets/:datasetId` | Description and attribution form the primary column. Access, version and restrictions sit together, with the dictionary across the full reading width below. |
| Project access request | `/projects/:projectId/datasets/:datasetId/request` | Uses the same scope-and-fields composition as discovery. On mobile the scope stacks before the form and its field-level errors. |
| Explore and Charts | `/projects/:projectId/datasets/:datasetId/analysis` and `?tab=charts` | Shared context and result hierarchy, confirmed filter labels, compact scrollable results and separate chart configuration and preview. |
| Governed download | `/projects/:projectId/datasets/:datasetId/download` | Project, approval and eligibility lead the page. Policy, outcomes and receipt evidence remain visible next to the download action, with dataset details and history grouped below. |
| Personal activity | `/activity` | Search and action filters sit above a labeled audit table with the existing event details, sorting and pager. |
| Download history | `/activity/downloads` | Uses the same activity layout while retaining the download-only scope and existing receipt-verification action. |

## Source inventory and preservation

Phase 20 changed `frontend/src/catalogue.tsx`, `explore.tsx`, `charts.tsx`, `activity.tsx`, `download.tsx` and `main.tsx`, and added `frontend/src/researcher.css`. Style rules target researcher pages under the existing authenticated tokens. Shared activity and dictionary accessibility additions apply to researcher usage and preserve coordinator/custodian rendering. The Phase 19 navigation and test isolation files were carried forward intact.

The application diff leaves the route and permission gates, adapter calls, request and workflow handlers, filtering and pagination semantics, renderers and chart calculations, suppression logic, audit and receipt handlers, and download behavior in place. Existing test assertions, fixtures and configuration were preserved. Local table regions gained descriptive labels and keyboard focus. Heading and form order remains readable with stacked mobile layouts, and status labels communicate meaning in text.

The PR #13 identifier/reprocessing and PR #14 DAR field follow-ups, and live audit/receipt and institutional OIDC verification, remain separate. Populated activity, metadata, analysis and governance screenshots use isolated synthetic intercepts. No persisted project, request, dataset, audit or download record was created for this evidence. This is frontend and Chrome verification, with formal accessibility and deployed acceptance still separate.
