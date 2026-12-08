# Phase 19 implementation report

Phase 19A and 19B were implemented on feature/inner-pages-redesign at baseline `970269fe69d8a69e3e28f43ba1f4fac9a10b1525`. The initial tracked tree and index were clean. The 31 preexisting Phase 18 files were hashed before editing and matched after implementation. See the [approved Phase 18 design](../phase-18/DESIGN_SYSTEM_PLAN.md).

## Phase 19A and checkpoint

The authenticated shell now owns its navy and teal brand, canvas, text, focus, spacing and surface tokens. The masthead separates brand, active project/workspace and account context. The existing role toolbar and workspace tabs wrap in reading order, so the current tab and other destinations remain visible without sideways navigation. Workspace headings are larger and action groups wrap. The shell still gives the analytical workspaces the full content width.

Before applying shared component styling, each development persona opened its expected landing page and existing navigation destinations. Checks covered active indicators, wrong-role routing, account keyboard interaction and focus return, skip-link focus, researcher notifications, project/dataset context and successful sign-out with a subsequent 401 from the session service. Checks ran at 1920, 1440, 768, 390 and 320 CSS px as applicable. The researcher’s scoped analysis and chart navigation fit the same rails at 320 and 390 px. Chrome produced identical sign-in, initial account-request and no-link verification screenshots before and after Phase 19A at 1440×900 and 390×844. [Checkpoint captures](screenshots/README.md)

## Phase 19B

The scoped stylesheet gives existing buttons, inputs, upload options, tables, pagination, panels and dialogs a common control scale. Tables retain their headings, fields, density and local scrolling. Mobile layouts wrap tab rows and stack metadata and download summaries. Disabled controls use readable surface and text colors. Wider controls and visible light/dark focus rings help keyboard and touch use.

Status palettes distinguish approval and readiness, review, processing and failures using the existing text. Shared service errors, blocked access, suppression and success use distinct visual treatments. The custodian denial selection uses the danger button treatment while retaining the same submit control, attached reason validation and handler. The question dialog has viewport-bounded dimensions and retains native dialog behavior. These changes apply shared treatments across the roles. Page-specific content order and layout changes remain separate work.

## Change inventory

| Path | Change |
|---|---|
| `frontend/src/app.tsx` | Added the authenticated wrapper, groupable account identity and workspace-tabs hook. Placed the existing demo badge in its own masthead grid cell. |
| `frontend/src/main.tsx` | Imports the authenticated stylesheet after existing styles. |
| `frontend/src/authenticated.css` | Scoped design tokens, responsive chrome, PageTitle layout and shared visual rules. The body min-width override matches only the authenticated wrapper. |
| `frontend/src/ui.tsx` | Presentational classes for loading, blocked access and privacy, and semantic status tones. Existing messages, alert/status roles and retry conditions remain in place. |
| `frontend/src/explore.tsx` | Marks the existing suppressed-cohort message for the privacy treatment. |
| `frontend/src/workflow-pages.tsx` | Applies the shared danger treatment to the existing denial selection. |
| `frontend/tests/e2e/researcher.spec.ts` | Adds a regression case for wrapping researcher navigation, keeping the current dataset tab in view, and keyboard activation at 390 and 320 px. Existing assertions are unchanged. |
| `docs/frontend/phase-19/` | This report, verification results and before/after index with checkpoint and final screenshots. |

## Functional boundaries and follow-up

Route destinations, permission conditions, authentication handlers, API adapters, native form behavior, filtering, pagination, chart calculations and the split slider interaction were preserved. This phase made no backend, API contract, infrastructure, deployment, or security logic changes. Institutional sign-in CSS and illustration are unchanged.

PR #14 field adoption, frontend representation of PR #13 protections, and populated project/dataset activity remain separate integration or verification work. Local smoke tests used real development sessions and non-destructive routing. Synthetic responses supported record-dependent screens. OIDC, staging policy, server-side lifecycle mutations, actual governed attachments and audit receipt evidence remain outside the local visual results.
