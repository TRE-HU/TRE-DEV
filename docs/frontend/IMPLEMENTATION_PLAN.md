# Researcher frontend implementation plan

## Phase 15 implementation and integration

The existing React, TypeScript and Vite app now separates contributor intake, platform discovery, project ownership, dataset relationships and analysis. A development-only CSV parser feeds structural reports and deterministic synthetic preparation through the same typed interfaces used by the HTTP adapter. The connected persona walkthrough and file/browser regressions supplement the existing researcher and onboarding suite.

Staging work begins with agreement on the provisional upload envelope, catalogue visibility, lifecycle and lineage payloads, grant semantics, scope, and audit evidence. [Functional UX review](FUNCTIONAL_UX_REVIEW.md) · [Backend handoff](BACKEND_HANDOFF.md)

Phase 13 expands frontend ownership to include the documented coordinator and custodian dataset screens. Registration, profile editing and institutional verification are proposed extensions to the original institutional OIDC scope. See [Authentication and onboarding](AUTHENTICATION_AND_ONBOARDING.md) and the [account verification policy](ACCOUNT_VERIFICATION_POLICY.md).

## Stack and placement

Use React for the shared shell, forms and stateful exploration workspace, TypeScript for typed API boundaries and filter/chart definitions, and Vite for local development and a static build under `frontend/`. This source layout preserves the monolith architecture. The implementation uses npm, React Router, custom CSS, native semantic tables, accessible SVG plots with a values table, the Node test runner and Playwright. It keeps the dependency set small for the committed chart types.

## Visual observations

| Local reference | Observed pattern | Global Health TRE design decision |
|---|---|---|
| 01-aridhia-metadata.jpeg | Slim dark navy header, teal action strip, tabs and three bordered metadata columns beside stacked panes | Use a distinct project/account header and an independent three-column metadata layout for description, attribution/dictionary and restrictions/status. Show only authorized fields. |
| 02-aridhia-chart-selection.jpeg | A persistent left spreadsheet and right picker with two columns of bordered chart panels | Keep the active table present while choosing a supported bar or line chart. Use compact labeled panels. |
| 03-aridhia-analysis-workspace.jpeg | Near-even split, dense grid, compact dropdowns above a large plot, visual association between configured fields and columns | Use a keyboard-accessible adjustable divider if practical. Keep the project, dataset and current AnalysisView visible. Highlight selected columns with accessible cues. |
| 04-aridhia-dataset-catalogue.jpeg | Teal navigation, low tab strip, right-aligned filtering, compact rectangular rows, contextual ellipsis actions and bottom counts | Apply the density and information hierarchy to projects and datasets. Provide contextual actions based on server eligibility. |

Use Global Health TRE branding and a visually distinct interface. Measure bar/tab heights, row density, padding and pane proportions against the local screenshots at 1440 × 900 and 1920 × 1080. Start from the navy, teal, neutral and status tokens in AGENTS.md. The public site is supplementary product context. [Aridhia platform](https://aridhia.com/our-platform/)

## Delivery sequence

| Phase | Deliverable and acceptance checkpoint |
|---|---|
| 1 | Confirm shared scope with Anu, initialize local frontend and tokens, define service types and deterministic development/test fixture selection. |
| 2 | Researcher shell, workspace tabs, meaningful navigation, current project indicator, account and notification states. Keep OIDC and role wiring behind the service layer. |
| 3 | Projects, catalogue, metadata and access requests. Include supported search, status, sort and pagination, optional metadata, scoped purpose/benefit validation and request decisions. |
| 4 | TRE-12 Explore. Use service-supplied schema and filtering/pagination. Include typed filters, column selection, counts, dictionary, loading, empty and error states. Scope view state to project and dataset and ignore stale responses on context changes. |
| 5 | TRE-13a bar and line charts. Include split layout, title, axes, grouping, full-view aggregation and validation. TRE-13b scatter and pie are stretch or deferred. |
| 6 | TRE-14 and TRE-19. Present eligibility and audit explanation, map service failures to actionable states and verify denied attempts emit no file. Label development simulations. |
| 7 | Playwright and unit tests. Record actual results and separate mock frontend evidence from staging criteria. |
| 8 | Compare both desktop viewports against the four references, refine the layouts, update documentation and hand off backend dependencies. |

## Decisions to resolve

- Confirm integration ownership of shared components with Anu. The charter confirms Manushi's Explore/chart and QA responsibilities, while the design draft proposes governed-download integration and shared project/request surfaces.
- Define backend authentication, allowed pre-approval metadata, project creation rules, request status and resubmission, analysis view lifecycle, derived field types and pseudonym handling.
- Agree on supported filter operators, sort and pagination conventions, aggregate functions, date bucketing, null behavior, permissions, download policy and audit confirmation.
- Run dev/test mocks behind explicit opt-in and exclude their fixtures from production builds. Label mock approvals, notifications, permissions and downloads. Include a second compatible dataset shape to exercise generic rendering.
- Leave infrastructure, API implementation, authorization decisions, de-identification and audit generation with the respective owners. No changes to deployment configuration are needed for the local scaffold.
