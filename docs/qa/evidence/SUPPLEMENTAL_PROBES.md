# Existing supplemental probe output

December 8, 2026 · `9aeb9b195633f94b1e97995aeb8949a6916c4b24`

Console output from the completed disposable TestClient probe. The probe exited 0 and its six control checks and one documentation observation are separate from pytest and coverage totals. [Test results](../QA_TEST_RESULTS.md#backend-execution)

```text
PASS exact CORS allowlist: allowed preflight 200, unrelated origin 400 without ACAO
PASS strict CSRF: missing header or cookie 403; matching cookie/header upload 201
PASS first-run failure remains ProcessFailed; Prepare and Process retry both return 409
PASS CheckFailed blocks both Prepare and Process (409)
PASS primary dataset upload rejects a file above the configured maximum (413)
CONFIRMED documentation gap: upload OpenAPI declares Idempotency-Key and omits a 409 response
PASS production startup rejects HTTP translation configuration
```
