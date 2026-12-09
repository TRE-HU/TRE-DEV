# TRE QA sign-off recommendation

December 8, 2026 · `qa-preparation` · `9aeb9b195633f94b1e97995aeb8949a6916c4b24`

**Conditional local QA acceptance for submission. Formal deployed TRE-QA and production sign-off remain pending.**

The isolated evidence run passed 55 backend tests and the 85% coverage gate at 90.51%. The current production-build browser smoke passed with strict CSRF, including the UC-5 Prepare gate, an authorized CSV, and a verified server receipt. Model/contract documentation and the coordinator and custodian workflow gaps require release disposition. [Test results](QA_TEST_RESULTS.md) · [Defect register](DEFECT_REGISTER.md)

The final Assignment 3 delivery run passed 86 tests at 94.23% combined and 86.73% branch-only coverage. The original assignment remains incomplete with 52 of 71 cases passed, three failed, 11 partial and five blocked. Conditional acceptance applies to the documented local submission scope. [Assignment compliance](ASSIGNMENT_COMPLIANCE_REPORT.md) · [Coverage decisions](BRANCH_COVERAGE_VERIFICATION.md) · [Security tooling](SECURITY_TOOLING_RESULTS.md)

| Gate | Status | Evidence required for formal sign-off |
|---|---|---|
| Official TRE-QA promotion | Pending | An approved deployed revision and QA endpoint. The supplied context states QA promotion is pending. |
| Original Sprint Test Plan exit | Not satisfied | Close or obtain documented disposition for original outcome differences, branch targets, security tooling and a complete staged walkthrough. |
| Institutional OIDC, roles and account lifecycle · QA-25 / R01/R02/R21/R24–R27 | Blocked | Real IdP sign-in, claims, role and ownership boundaries, expiry and logout, account and delivery policy, and deployed-origin CSRF. |
| QA AWS account isolation, PostgreSQL, MinIO, WORM, TLS | Blocked | Deployed account/data boundaries, migrations and PostgreSQL behavior, MinIO object integrity and immutable retention, and live TLS configuration. |
| Deployed access, export and audit · QA-13/24/25 | Blocked | Approved and denied/revoked scopes, configured cohort policy, released attachment, event and receipt reconciliation, independent audit integrity and alerting. |
| Coordinator and custodian release workflows · R19/R20/R21 | Pending disposition | Review identifier-change workflow, failure handling, and requester download-intent display. Confirm which controls the release requires and record fixes or accepted scope. |
| Product acceptance · QA-26 / R22 | Blocked | Authorized staging walkthrough, release scope and product-owner approval. |

[Original QA plan](../frontend/QA_TEST_PLAN.md) · [Existing QA handoff](../frontend/phase-22-23/QA_HANDOFF.md) · [OWASP coverage](OWASP_COVERAGE_MATRIX.md) · [State verification](STATE_MACHINE_VERIFICATION.md)

## Release-blocker handoff

The submitted plan identifies roles. The owners below are **proposed contacts** for these blockers. The audit records no agreement assigning these items. [Submitted plan](TRE_Team_TestPlan.pdf) · [Defect register](DEFECT_REGISTER.md)

| Proposed contact | Work requiring a decision or evidence |
|---|---|
| Ade · Backend | Resolve Prepare accepting an unaccepted translation in `S2-UT-06` and `S2-IT-05` and the missing rejected-review audit in `S2-SEC-03`. If expected behavior is changing, route that decision to Anu and retain the original observations. [Acceptance evidence](evidence/ASSIGNMENT3_EXECUTION.md#confirmed-differences-from-the-original-plan) |
| Ade / Security · Dependency review | Triage the publisher-rated Critical PyJWT advisory and approve compatible remediation or an explicit risk disposition. Verify applicability using actual image and identity configuration. Preserve the wider 25-item triage. [Critical advisory record](https://github.com/advisories/GHSA-ffc3-869f-jxw9) · [Security tooling and triage](SECURITY_TOOLING_RESULTS.md#advisory-remediation-triage) |
| Jibek · DevOps / staging | Provide the approved test deployment and window, real PostgreSQL and MinIO evidence, TLS/OIDC and network controls, image SCA and SBOM, CI SAST, secret scan and manifest evidence, ZAP, and retained results. The three penetration cases require the authorized staging window. [Staging checklist](STAGING_PENETRATION_CHECKLIST.md) |
| Anu · Product Owner | Confirm the Prepare contract and administrator exceptions, review any risk dispositions, and record product acceptance after the authorized staging walkthrough. [Assignment acceptance gates](ASSIGNMENT_COMPLIANCE_REPORT.md#original-13-exit-criteria) |

Local QA evidence for the handoff includes 86 passing backend tests, all nine original regression cases, 961/1,108 covered branches and 94.23% combined coverage. The maintenance-transaction test covered the dataset disappearance guard. Four measured critical decision groups reached 100%. The governance fallback and the generic exception-module threshold remain unmet. [Final run](evidence/ASSIGNMENT3_EXECUTION.md#final-delivery-rerun) · [Coverage detail](BRANCH_COVERAGE_VERIFICATION.md)

## Remote revision check

Fetched both `main` references on December 8, 2026. TRE-DEV `main` is still the tested integrated commit `9aeb9b195633f94b1e97995aeb8949a6916c4b24`. TRE-QA `main` is `e134148753cec24cbfa161ea2093c063d9b54d8f`. The full local repository reports no merge base between the refs. Use a checkout at the tested integrated commit for this delivery. The fetched TRE-QA ref does not establish staging acceptance.

## Manual delivery inventory

| Category | Paths to include |
|---|---|
| Supplemental backend tests | `backend/tests/test_assignment3_compliance.py` · `backend/tests/test_assignment3_critical_paths.py` |
| QA reports under `docs/qa/` | `ASSIGNMENT_COMPLIANCE_REPORT.md` · `BRANCH_COVERAGE_VERIFICATION.md` · `DEFECT_REGISTER.md` · `ORIGINAL_TEST_PLAN_EXECUTION_MATRIX.md` · `OWASP_COVERAGE_MATRIX.md` · `QA_FINAL_REPORT.md` · `QA_SIGN_OFF.md` · `QA_TEST_RESULTS.md` · `SECURITY_TOOLING_RESULTS.md` · `STAGING_PENETRATION_CHECKLIST.md` · `STATE_MACHINE_VERIFICATION.md` |
| Original assignment plan | `docs/qa/TRE_Team_TestPlan.pdf` |
| Sanitized execution and branch evidence under `docs/qa/evidence/` | `ASSIGNMENT3_BRANCH_ARCS.json` · `ASSIGNMENT3_CLOSEOUT_PYTEST.txt` · `ASSIGNMENT3_EXECUTION.md` · `PYTEST_AND_COVERAGE.md` · `SUPPLEMENTAL_PROBES.md` |
| SBOM and security evidence under `docs/qa/evidence/` | `FRONTEND_LOCKFILE_CYCLONEDX.json` · `ASSIGNMENT3_SECURITY_SCAN_RESULTS.json` |
| Excluded runtime files | SQLite databases, vault contents, pytest caches, coverage databases, temporary profiler/scanner output, authentication or browser storage, credentials and environment files. |

Commit and push are manual delivery steps for the user. The reviewed inventory consists of the two test files, eleven QA reports, original PDF and seven evidence files.

### Transfer and stage the reviewed files

Run in PowerShell. Press Enter at the prompt to stage in the existing `qa-preparation` checkout. To transfer the files, enter a different checkout root at the tested revision. The commands check both revisions and detect differing destination files before copying. Review the staged inventory before committing manually.

```powershell
$qaSource = (Resolve-Path -LiteralPath 'C:\Users\manus\Documents\TRE-QA').Path
$qaDestinationInput = Read-Host 'Destination checkout root (Enter uses the source checkout)'
$qaDestination = if ([string]::IsNullOrWhiteSpace($qaDestinationInput)) {
    $qaSource
} else {
    (Resolve-Path -LiteralPath $qaDestinationInput -ErrorAction Stop).Path
}
$qaRevision = '9aeb9b195633f94b1e97995aeb8949a6916c4b24'
foreach ($qaCheckout in @($qaSource, $qaDestination)) {
    $qaRoot = git -C $qaCheckout rev-parse --show-toplevel
    if ($LASTEXITCODE -ne 0 -or (Resolve-Path -LiteralPath $qaRoot).Path -ne $qaCheckout) {
        throw "Expected a Git checkout root at $qaCheckout"
    }
    $qaHead = git -C $qaCheckout rev-parse HEAD
    if ($LASTEXITCODE -ne 0 -or $qaHead -ne $qaRevision) {
        throw "Expected the tested revision at $qaCheckout"
    }
}

$qaFiles = @(
    'backend/tests/test_assignment3_compliance.py'
    'backend/tests/test_assignment3_critical_paths.py'
    'docs/qa/ASSIGNMENT_COMPLIANCE_REPORT.md'
    'docs/qa/BRANCH_COVERAGE_VERIFICATION.md'
    'docs/qa/DEFECT_REGISTER.md'
    'docs/qa/ORIGINAL_TEST_PLAN_EXECUTION_MATRIX.md'
    'docs/qa/OWASP_COVERAGE_MATRIX.md'
    'docs/qa/QA_FINAL_REPORT.md'
    'docs/qa/QA_SIGN_OFF.md'
    'docs/qa/QA_TEST_RESULTS.md'
    'docs/qa/SECURITY_TOOLING_RESULTS.md'
    'docs/qa/STAGING_PENETRATION_CHECKLIST.md'
    'docs/qa/STATE_MACHINE_VERIFICATION.md'
    'docs/qa/TRE_Team_TestPlan.pdf'
    'docs/qa/evidence/ASSIGNMENT3_BRANCH_ARCS.json'
    'docs/qa/evidence/ASSIGNMENT3_CLOSEOUT_PYTEST.txt'
    'docs/qa/evidence/ASSIGNMENT3_EXECUTION.md'
    'docs/qa/evidence/ASSIGNMENT3_SECURITY_SCAN_RESULTS.json'
    'docs/qa/evidence/FRONTEND_LOCKFILE_CYCLONEDX.json'
    'docs/qa/evidence/PYTEST_AND_COVERAGE.md'
    'docs/qa/evidence/SUPPLEMENTAL_PROBES.md'
)

foreach ($qaPath in $qaFiles) {
    $qaFrom = Join-Path $qaSource $qaPath
    $qaTo = Join-Path $qaDestination $qaPath
    if (-not (Test-Path -LiteralPath $qaFrom -PathType Leaf)) { throw "Missing source file $qaPath" }
    if (Test-Path -LiteralPath $qaTo) {
        if (-not (Test-Path -LiteralPath $qaTo -PathType Leaf)) { throw "Destination is not a file $qaPath" }
        if ((Get-FileHash -LiteralPath $qaFrom).Hash -ne (Get-FileHash -LiteralPath $qaTo).Hash) {
            throw "Destination differs at $qaPath. Resolve it before staging."
        }
    }
}

foreach ($qaPath in $qaFiles) {
    $qaTo = Join-Path $qaDestination $qaPath
    if (-not (Test-Path -LiteralPath $qaTo -PathType Leaf)) {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $qaTo) -ErrorAction Stop | Out-Null
        Copy-Item -LiteralPath (Join-Path $qaSource $qaPath) -Destination $qaTo -ErrorAction Stop
    }
}
git -C $qaDestination add -- @qaFiles
if ($LASTEXITCODE -ne 0) { throw 'Git staging failed.' }
git -C $qaDestination diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Review and resolve staged whitespace errors.' }
git -C $qaDestination diff --cached --name-status
git -C $qaDestination status --short --branch
```
