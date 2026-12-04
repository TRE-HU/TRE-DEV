# Frontend collaboration guide

Add role pages to the existing React/Vite application under `frontend/`. The modular monolith remains the application/API architecture.

## Where to work

| Area | Existing entry points |
|---|---|
| Application shell and routes | `frontend/src/app.tsx`: `App`, `Shell`, `RoleRoute`, `useTre()`. The guard forwards the shell outlet context. |
| Role registry | `frontend/src/roles.ts`: role labels, home titles, navigation and workflow route definitions. |
| UI and styles | `frontend/src/ui.tsx`: `PageTitle`, `State`, `Status`, `Pager`, `useResource`. `styles.css` defines shared shell tokens and the `workspace`, `panel`, `panel-body`, `list-table`, and `form` classes. See `DatasetMetadata`, `Dictionary` and `AccessRequest` in `catalogue.tsx` for panel, table and form patterns. |
| API | `frontend/src/api/types.ts` defines `TreApi`. `http.ts` is the provisional same-origin adapter. `index.ts` selects the development-only adapter and `mock.ts` holds simulated responses. |
| QA | `frontend/playwright.config.ts`, `tests/e2e/researcher.spec.ts`, `tests/e2e/roles.spec.ts`, `tests/unit/` and `tests/production/`. |

## Coordinator and custodian route map

| Role | Path | Screen |
|---|---|---|
| Coordinator | `/coordinator/uploads/new` | S-03 Upload dataset |
| Coordinator | `/coordinator/datasets/:datasetId/check` | S-04 Check report |
| Coordinator | `/coordinator/datasets/:datasetId/local-terms` | S-05 Document local terms |
| Coordinator | `/coordinator/datasets/:datasetId/prepare` | S-06 Process and prepare dataset |
| Custodian | `/custodian/requests` | S-09 Review queue |
| Custodian | `/custodian/requests/:requestId` | S-09b Review request, including S-09e missing-denial-reason state |

Home is shared at `/` and renders the role's workspace. The guarded initial pages are implemented in `workflow-pages.tsx`. They call the typed workflow adapter, which uses synthetic data in explicit demo mode and unverified service contracts otherwise.

## Add a page

1. Confirm frontend ownership with Anu and agree the operation shape and authorization behavior with the backend owner. Use the route map and retain the prototype screen ID.
2. Add the page component under `frontend/src/`. In `App`, register the applicable page element under the existing `RoleRoute`. For example, use `<Route path="custodian/requests" element={<ReviewQueue />} />` inside `<Route element={<RoleRoute role="Custodian" />}>`. Keep the route definition in sync with `integrationRoutes` and update the role home if the workflow entry point changes. Link only pages that are ready to use.
3. In the page, read `api`, `user` and `onError` through `useTre()`. Use route params for the resource ID and `useResource` with a memoized loader and scope key. Use `State` for loading, empty and error cases. Keep buttons labeled and form errors associated with their inputs.
4. Extend `TreApi` only after agreeing the operation. Implement the same response shape in the HTTP adapter and a clearly simulated dev/test fixture as needed. A server session supplies platform role through `me()`; server responses supply resource permissions. Never derive a role from query parameters or project ownership.
5. Run the role and researcher regression tests. Add direct-URL denial coverage, permitted actions, form validation and 401/403/404 handling for the new screen. Test server authorization separately against staging.

## Run locally

From `frontend/`, run `npm run dev:demo` to choose a simulated persona. Sign out before changing personas. The browser stores the simulated role for the current tab. Use `npm run type-check`, `npm run lint`, `npm test` and `npm run test:e2e`. After `npm run build`, run `npm run test:production` to verify the bundle omits the demo role controls and fixtures. The default dev server and production build use the HTTP adapter and institutional sign-in.
