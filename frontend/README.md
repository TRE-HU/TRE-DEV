# Global Health TRE frontend

From this directory, use Node 22 and npm.

The normal application uses the configured HTTP API. Use `npm run dev` for integration and `npm run build` for deployment. Start from the public settings in `.env.example` and review the [deployment handoff](../docs/frontend/DEPLOYMENT_HANDOFF.md). With no backend service, normal startup shows the service error and a retry action.

## Optional demo and regression testing

```sh
npm ci
npm run dev:demo
```

Open the printed local URL with `/?scenario=clean` for an empty-project walkthrough. A demo coordinator can select a local synthetic CSV, check and prepare it, and then switch to researcher to discover that dataset and request access. Switch to custodian to make the decision. The default URL also provides sample projects with existing approvals and requests. [Connected demo walkthrough](../docs/frontend/DEMO_WALKTHROUGH.md)

Demo mode is explicit and available only on the Vite development server. Use the account menu to switch personas while keeping in-memory data. Reload or **Reset demo** clears local changes. Simulated downloads check the project and prepared synthetic source and record simulated activity without issuing files or server receipts. By default `npm run dev` and production builds use the provisional same-origin HTTP adapter.

To exercise account requests, use invented details and an `@example.test` address. See the [onboarding guide](../docs/frontend/AUTHENTICATION_AND_ONBOARDING.md).

```sh
npm run build
npm run test:production
npm run type-check
npm run lint
npm test
npm run test:e2e
```

Playwright uses installed Chrome at its standard Windows location if present. Other environments can install Chromium with `npx playwright install chromium`, or set `TRE_CHROMIUM_EXECUTABLE` to a compatible local browser. `npm run test:visual` captures the major screens at both desktop resolutions in `test-results/`.

See the [implementation status](../docs/frontend/IMPLEMENTATION_STATUS.md) and [proposed API contract](../docs/frontend/API_CONTRACT.md).
