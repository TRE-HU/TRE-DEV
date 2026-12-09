# Security scan configuration

CI runs these on every pull request and push to `main` (`.github/workflows/app.yml`), as the test plan requires (S1-SEC-03, S3-SEC-04, §1.2 CI environment):

| Job | Tools | Fails when |
|---|---|---|
| Security: Dependency Audit & SBOM | `pip-audit` (OSV) + `scripts/ci/sca_gate.py`, `npm audit`, CycloneDX SBOMs | A backend or frontend dependency has a High or Critical advisory (unknown severity also blocks) |
| Security: Static Analysis | Semgrep (`p/python`, `p/typescript`, `p/react`) | Semgrep reports an ERROR-severity finding |
| Security: Secrets & Manifests | Gitleaks, kubeconform | A secret is found, or `deploy/tre-app.yaml` is not valid Kubernetes |

Reports (SARIF, JSON and SBOMs) are kept as workflow artifacts for 30 days.

## Triaging a dependency advisory

If a High or Critical advisory cannot be fixed straight away, add it to `sca-allowlist.json` with a reason and an expiry date, in a reviewed pull request:

```json
[
  {"id": "GHSA-xxxx-xxxx-xxxx", "package": "example", "reason": "Not reachable: we do not call the affected function. Upgrade tracked in #123.", "expires": "2027-01-31"}
]
```

Expired entries stop applying, so the build fails again until the dependency is upgraded or the entry is renewed with a new reason.
