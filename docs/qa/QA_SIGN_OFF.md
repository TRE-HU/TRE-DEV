# TRE QA sign-off recommendation

December 8, 2026 · isolated TRE-DEV/main retest at `e6eb1b183c8422a96e6ead0c12876a31904c4b8c`

**Conditional local QA acceptance for submission. Formal deployed TRE-QA and production sign-off remain pending.**

The isolated backend run passed **92/92**, with **94.27% combined coverage** against the configured **85%** gate and **971/1,118 branches (86.85%)**. The production build passed. Under strict CSRF, the coordinator saved a yes/no translation in the browser. The tested screens offered no control to accept a pending field-label suggestion, and Prepare accepted the dataset with that suggestion still pending. [Test results](QA_TEST_RESULTS.md) · [Defect register](DEFECT_REGISTER.md)

The original Assignment 3 plan now has **53 Passed, 2 Failed, 11 Partial and 5 Blocked** out of 71. S2-SEC-03 passed on retest. S2-UT-06 and S2-IT-05 remain failed. Conditional acceptance applies to the documented local submission scope. [Assignment compliance](ASSIGNMENT_COMPLIANCE_REPORT.md) · [Coverage decisions](BRANCH_COVERAGE_VERIFICATION.md) · [Security tooling](SECURITY_TOOLING_RESULTS.md)

| Gate | Status | Evidence required for formal sign-off |
|---|---|---|
| Official TRE-QA promotion | Pending | An approved deployed revision and QA endpoint. The supplied context states QA promotion is pending. |
| Original Sprint Test Plan exit | Not satisfied | Close or obtain documented disposition for original outcome differences, branch targets, security tooling and a complete staged walkthrough. |
| Institutional OIDC, roles and account lifecycle · QA-25 / R01/R02/R21/R24–R27 | Blocked | Real IdP sign-in, claims, role and ownership boundaries, expiry and logout, account and delivery policy, and deployed-origin CSRF. |
| QA AWS account isolation, PostgreSQL, MinIO, WORM, TLS | Blocked | Deployed account/data boundaries, migrations and PostgreSQL behavior, MinIO object integrity and immutable retention, and live TLS configuration. |
| Deployed access, export and audit · QA-13/24/25 | Blocked | Approved and denied/revoked scopes, configured cohort policy, released attachment, event and receipt reconciliation, independent audit integrity and alerting. |
| Coordinator and custodian release workflows · R19/R20/R21 | Pending disposition | Review required field-translation acceptance, identifier-change workflow, failure handling, and requester download-intent display. Confirm which controls the release requires and record fixes or accepted scope. |
| Product acceptance · QA-26 / R22 | Blocked | Authorized staging walkthrough, release scope and product-owner approval. |

[Original QA plan](../frontend/QA_TEST_PLAN.md) · [Existing QA handoff](../frontend/phase-22-23/QA_HANDOFF.md) · [OWASP coverage](OWASP_COVERAGE_MATRIX.md) · [State verification](STATE_MACHINE_VERIFICATION.md)

## Release-blocker handoff

The submitted plan identifies roles. The owners below are **proposed contacts** for these blockers. The audit records no agreement assigning these items. [Submitted plan](TRE_Team_TestPlan.pdf) · [Defect register](DEFECT_REGISTER.md)

| Proposed contact | Work requiring a decision or evidence |
|---|---|
| Ade · Backend, with coordinator frontend owner | Resolve `S2-UT-06` and `S2-IT-05` by enforcing and surfacing the required field-translation prerequisite. Route any proposed change to expected behavior to Anu. The rejected-review audit passed locally and remains subject to deployment audit assurance. [Targeted retest evidence](evidence/ASSIGNMENT3_EXECUTION.md#ade-fix-retest) |
| Ade / Security · Dependency review | Triage the publisher-rated Critical PyJWT advisory and approve compatible remediation or an explicit risk disposition. Verify applicability using actual image and identity configuration. Preserve the wider 25-item triage. [Critical advisory record](https://github.com/advisories/GHSA-ffc3-869f-jxw9) · [Security tooling and triage](SECURITY_TOOLING_RESULTS.md#advisory-remediation-triage) |
| Jibek · DevOps / staging | Provide the approved test deployment and window, real PostgreSQL and MinIO evidence, TLS/OIDC and network controls, image SCA and SBOM, CI SAST, secret scan and manifest evidence, ZAP, and retained results. The three penetration cases require the authorized staging window. [Staging checklist](STAGING_PENETRATION_CHECKLIST.md) |
| Anu · Product Owner | Confirm the Prepare contract and administrator exceptions, review any risk dispositions, and record product acceptance after the authorized staging walkthrough. [Assignment acceptance gates](ASSIGNMENT_COMPLIANCE_REPORT.md#original-13-exit-criteria) |

The combined suite includes the assertions supporting all nine original regression cases. The maintenance-transaction test still covers the dataset-disappearance guard. The governance fallback and the generic exception-module threshold remain unmet. The earlier full-stack browser smoke, visual regression and security tooling evidence are archived under their original revision. [Targeted retest evidence](evidence/ASSIGNMENT3_EXECUTION.md#ade-fix-retest) · [Coverage detail](BRANCH_COVERAGE_VERIFICATION.md)

## Remote revision check

TRE-DEV/main was fetched on December 8, 2026 and advanced from `9aeb9b1` to `e6eb1b183c8422a96e6ead0c12876a31904c4b8c`. The latest local verification used that revision in a detached checkout. The earlier TRE-QA/main snapshot was `e134148753cec24cbfa161ea2093c063d9b54d8f`, with no merge base found at the time. This retest fetched TRE-DEV/main only. Deployed TRE-QA acceptance remains pending.

## Manual delivery inventory

TRE-DEV/main already tracks both supplemental backend test files, the original plan PDF, the existing reports and prior sanitized evidence. The staging checklist and historical evidence files already on main need no transfer. The follow-up delivery consists of the eleven updated Markdown paths listed in the PowerShell block. Temporary DB and vault files, browser storage, dependency trees, build output, caches, coverage databases and raw logs stay outside delivery.

### Transfer and stage the retest updates

Run in PowerShell. The revised reports are in the QA source checkout. The command copies them to the detached checkout at the tested revision and stages the exact list. The destination can also be a clean checkout at the same tested SHA. Review the staged inventory before completing delivery manually.

```powershell
$qaSource = 'C:\Users\manus\Documents\TRE-QA'
$qaDestination = 'C:\Users\manus\AppData\Local\Temp\treqa-ade-6b2c1e7155294cb88b8efcdbe3996fa5'
$qaSourceRevision = '5e17175b6a86cc3b5a2eebee4cb336b1a4a76e0d'
$qaTestedRevision = 'e6eb1b183c8422a96e6ead0c12876a31904c4b8c'
$qaFiles = @(
    'docs/qa/ASSIGNMENT_COMPLIANCE_REPORT.md'
    'docs/qa/BRANCH_COVERAGE_VERIFICATION.md'
    'docs/qa/DEFECT_REGISTER.md'
    'docs/qa/ORIGINAL_TEST_PLAN_EXECUTION_MATRIX.md'
    'docs/qa/OWASP_COVERAGE_MATRIX.md'
    'docs/qa/QA_FINAL_REPORT.md'
    'docs/qa/QA_SIGN_OFF.md'
    'docs/qa/QA_TEST_RESULTS.md'
    'docs/qa/SECURITY_TOOLING_RESULTS.md'
    'docs/qa/STATE_MACHINE_VERIFICATION.md'
    'docs/qa/evidence/ASSIGNMENT3_EXECUTION.md'
)

$qaSourceHead = git -C $qaSource rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $qaSourceHead -ne $qaSourceRevision) { throw 'Unexpected QA source revision.' }
$qaDestinationHead = git -C $qaDestination rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $qaDestinationHead -ne $qaTestedRevision) { throw 'Unexpected delivery destination revision.' }
git -C $qaDestination diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw 'Review existing staged changes before delivery.' }

foreach ($qaPath in $qaFiles) {
    if (-not (Test-Path -LiteralPath (Join-Path $qaSource $qaPath) -PathType Leaf)) {
        throw "Missing source file $qaPath"
    }
    git -C $qaDestination ls-files --error-unmatch -- $qaPath | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "Destination path is untracked: $qaPath" }
    git -C $qaDestination diff --quiet -- $qaPath
    if ($LASTEXITCODE -ne 0) { throw "Destination has edits at $qaPath" }
}

foreach ($qaPath in $qaFiles) {
    Copy-Item -LiteralPath (Join-Path $qaSource $qaPath) -Destination (Join-Path $qaDestination $qaPath) -ErrorAction Stop
}
git -C $qaDestination add -- @qaFiles
if ($LASTEXITCODE -ne 0) { throw 'Git staging failed.' }
git -C $qaDestination diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Review staged whitespace errors.' }
git -C $qaDestination diff --cached --name-status
git -C $qaDestination status --short --branch
```
