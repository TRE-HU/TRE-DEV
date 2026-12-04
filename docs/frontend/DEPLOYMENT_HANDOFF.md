# Frontend deployment handoff

## Build and serve

From `frontend/`, use Node 22 and run `npm ci`, `npm run build`, and `npm run test:production`. Publish the contents of `frontend/dist/` to the selected static web host. Serve the SPA at the origin root and route non-asset application URLs to `index.html`. Route the API prefix to the backend before the SPA fallback. Keep API failures as service responses instead of returning HTML with 200. Serve fingerprinted assets as immutable and revalidate the application entry HTML.

The current branch's root Dockerfile builds the Hello World site. The fetched backend branch packages a separate FastAPI service. Hosting, reverse proxy, OIDC gateway, cookies and deployment automation require the infrastructure team's configuration and acceptance.

## Public build configuration

| Setting | Behavior |
|---|---|
| `VITE_TRE_API_BASE` | Defaults to same-origin `/api/v1`. Absolute cross-origin URLs must use HTTPS. |
| `VITE_TRE_API_CONTRACT` | Defaults to `fastapi` for branch `576c7fe`. Use `provisional` only against a service implementing the earlier contract or in intercepted tests. |
| `VITE_TRE_LOGIN_URL` | Set to the team-approved institutional browser entry. The confirmed profile has no default login because the fetched backend only verifies sessions. |
| `VITE_TRE_ENVIRONMENT` | `development`, `staging` or `production`. The API adapter is used in every normal environment. |
| `VITE_TRE_CREDENTIALS` | Defaults to `same-origin`. Explicit cross-origin configurations require a compatible credential policy and backend CORS. |
| `VITE_TRE_CSRF_COOKIE` | Optional name of an agreed readable same-origin double-submit cookie. When set, mutations require that cookie and send `X-CSRF-Token`. Server token issuance and validation must be configured first. |
| `VITE_TRE_TIMEOUT_MS` | Defaults to 60000. Applies to transport and response decoding. Fetch sends multipart uploads without a byte-progress callback, so the UI shows indeterminate submission. |

Build-time values in `.env.example` are public. Keep OAuth client secrets, session keys and deployment credentials server-side. When the backend and SPA are split across origins, agree on cookie attributes, CORS, exposed download headers and origin protections. The inspected FastAPI CORS setup does not list the optional CSRF header and has no confirmed cross-origin attachment-header exposure. Same-origin deployment is the default recommendation for this handoff.

Register a backend-controlled OIDC redirect URI and app return URL with the institution. The callback must establish the expected browser session cookie without putting tokens in frontend storage or the URL. The frontend reads `GET /auth/me` and sends `POST /auth/logout`; global IdP logout and callback behavior require a backend decision.

The existing explicit `npm run dev:demo` command is local regression tooling. Normal startup and the production bundle exclude the demo adapter. [Backend operation inventory](BACKEND_HANDOFF.md)
