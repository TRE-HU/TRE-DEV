# Phase 16 pull request description

## Summary

- Use the FastAPI routes and response shapes verified on `jibek-backend-api@576c7fe` by default, with a documented provisional profile for earlier contracts.
- Normalize server-backed intake, catalogue, projects, governance, analysis, charts and governed downloads. Add cancellable transport, validation and safe error states.
- Preserve the established research workstation and isolate existing demo fixtures from production assets.
- Add built-app browser contract tests and an isolated local backend smoke script.

## Verification

Build, type-check, lint, unit, Playwright and production artifact results are documented separately from local backend and staging results. [QA record](QA_TEST_RESULTS.md)

## Dependencies before staging

Configure institutional login/callback and cookie/CSRF handling. Confirm service-level disclosure, coordinator ownership, assigned custodian scope and safe analysis schema. Add or agree on account onboarding, scoped audit histories and receipt verification. Provide hosted SPA/API routing and a staging validation plan. [Backend handoff](BACKEND_HANDOFF.md) · [Deployment handoff](DEPLOYMENT_HANDOFF.md)
