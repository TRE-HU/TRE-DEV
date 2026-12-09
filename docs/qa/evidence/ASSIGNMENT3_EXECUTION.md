# Assignment 3 local execution evidence

December 8, 2026 · baseline application revision `9aeb9b195633f94b1e97995aeb8949a6916c4b24` · Windows Python 3.13.4

The [Ade fix retest](#ade-fix-retest) records the later TRE-DEV/main run.

The integrated application sources were tested with the seven new case-driven tests in the uncommitted test file. The isolated run reused the existing virtual environment. It used explicit temporary SQLite and local vault paths, pytest fixture/cache directories and a unique coverage file. Test fixtures and credentials were synthetic. [Test-only additions](../../../backend/tests/test_assignment3_compliance.py) · [Baseline transcripts](PYTEST_AND_COVERAGE.md)

From `backend/`, after setting the temporary paths as in the baseline method, the coverage run used the following command. `$qaRoot` was unique to each run and the coverage JSON was retained as counts and source arcs. [Baseline isolation method](../QA_TEST_RESULTS.md#backend-execution) · [Branch evidence](ASSIGNMENT3_BRANCH_ARCS.json)

```powershell
$qaCoverageJson = Join-Path $qaRoot 'coverage.json'
& 'C:/Users/manus/.venvs/tre-backend/Scripts/python.exe' -m pytest --cov=app --cov-branch --cov-report=term-missing --cov-report ("json:" + $qaCoverageJson) --basetemp (Join-Path $qaRoot 'fixtures') -o ('cache_dir=' + (Join-Path $qaRoot 'cache')) -vv
```

Selected terminal output from the accepted run, excluding host paths and other test lines.

```text
collecting ... collected 62 items
tests/test_assignment3_compliance.py::test_intake_audit_and_retry_after_response_loss PASSED [ 12%]
tests/test_assignment3_compliance.py::test_scoped_request_boundaries_and_decision_audit PASSED [ 14%]
tests/test_assignment3_compliance.py::test_explore_boundaries_and_all_chart_types PASSED [ 16%]
tests/test_assignment3_compliance.py::test_explore_requires_approval_readiness_and_safe_projection PASSED [ 17%]
tests/test_assignment3_compliance.py::test_failed_processing_preserves_origin_and_rejects_retries PASSED [ 19%]
tests/test_assignment3_compliance.py::test_download_permissions_and_revocation_audit PASSED [ 20%]
tests/test_assignment3_compliance.py::test_prepare_and_process_require_an_existing_dataset PASSED [ 22%]
TOTAL                            3800    231   1108    193    91%
Required test coverage of 85.0% reached. Total coverage: 90.79%
======================= 62 passed, 1 warning in 40.06s ========================
```

The warning was the same upstream Starlette/AnyIO deprecation. An earlier draft run exposed an overbroad assertion in the new Explore test. Approval and readiness denials precede storage reads. For an approved researcher, projection validation can occur after reading the existing de-identified object. The final test asserts these boundaries separately and verifies no view persisted from the rejected identifier selection. Existing assertions were preserved.

## Confirmed differences from the original plan

A separate disposable TestClient probe exited 0 and observed the following. Its observations are outside the 62-test total. The first probe produced the same observations before Windows reported a temporary SQLite teardown error. The repeated probe closed the client and completed the fixture teardown.

```text
OBSERVED S2-UT-06 / S2-IT-05: persisted unaccepted draft; Prepare 200, is_prepared=true, age reported as hidden.
OBSERVED S2-SEC-03: review denied (403), request remained Submitted and no audit event was added.
```

## Cross-project Explore scope

An isolated TestClient probe verified the existing authorized view as a positive control, then checked the list, stored view rows and creation boundaries for the separate synthetic role. All denied responses contained only the error envelope. The probe exited 0 and is outside the pytest and branch counts.

```text
PASS S3-SEC-01: project listing, view reads and view creation denied (403/404); error-only responses and only the authorized view persisted.
```

## Local closeout

Twenty local test cases in the closeout module supplemented the 62-test assignment run. The full suite used the command above with fresh temporary SQLite, vault, pytest cache, pytest fixture and coverage paths. It collected and passed 82 tests, exited 0, and reached 93.85% combined coverage. Coverage.py JSON recorded 950 of 1,108 branches, or 85.74%, with 158 missing. The sole warning was the prior Starlette/AnyIO deprecation. [Closeout test source](../../../backend/tests/test_assignment3_critical_paths.py) · [Sanitized full run](ASSIGNMENT3_CLOSEOUT_PYTEST.txt) · [Arc data](ASSIGNMENT3_BRANCH_ARCS.json)

### Reproduce the known acceptance failures

Use the isolated backend fixtures and their synthetic roles. Keep the observations below separate from the passing suite. The earlier disposable probe recorded both outcomes. The closeout left the application source at the same revision.

| Original case | Minimal fixture and operation | Original expected result | Recorded result |
|---|---|---|---|
| S2-UT-06 and S2-IT-05 | Upload a synthetic valid Checked CSV. As its coordinator, save an unaccepted draft suggestion on the non-identifier `age` field. Call Prepare and read its response. | Unaccepted required translation blocks readiness. The unit case expects the blocking term or field to be identified. | Prepare returned 200 with `is_prepared=true` and `age` reported as hidden. |
| S2-SEC-03 | In a disposable project with a synthetic Submitted request, snapshot audit record IDs. As the requesting researcher, submit a review through the normal API and compare the request status and audit IDs. | The denied review is recorded with actor, target, action and time. | Review returned 403, the request stayed Submitted and the audit ID set stayed unchanged. |

The passing local role test checks that rejected reviews have no decision audit and trigger no notification. The original plan's separate denial-event requirement remains failed. [Original execution matrix](../ORIGINAL_TEST_PLAN_EXECUTION_MATRIX.md) · [Recorded probe](#confirmed-differences-from-the-original-plan)

## Final delivery rerun

Four bounded additions to the existing closeout test module passed in a focused run. The full isolated run used the same command and temporary paths documented above. It collected **86** items and passed all 86, with one upstream Starlette/AnyIO deprecation warning in 70.72 seconds. The configured combined gate remained 85%. Combined coverage reached **94.23%**. Branch coverage reached **961/1,108 (86.73%)**, with 147 missed arcs. [Supplemental test file](../../../backend/tests/test_assignment3_critical_paths.py) · [Sanitized 82- and 86-test outputs](ASSIGNMENT3_CLOSEOUT_PYTEST.txt) · [Coverage JSON](ASSIGNMENT3_BRANCH_ARCS.json)

The dataset-disappearance test interleaves a real second SQLite transaction after the successful approval query. The transaction deletes the synthetic dataset with foreign keys enabled, and the request is removed by cascade. The API returns 404 without reading either stored object, creating a view or recording Explore. This uses intact approval and dataset lookup decisions. The other tests cover OIDC-mode development endpoint and verification-header suppression, auditable login rejection, and forwarded-address selection. The original three acceptance failures and all staging limitations remain in effect. [Critical decision evidence](../BRANCH_COVERAGE_VERIFICATION.md#delivery-review-of-the-two-closeout-gaps)

## Ade fix retest

The fetched TRE-DEV/main revision was `e6eb1b183c8422a96e6ead0c12876a31904c4b8c`. A detached checkout ran the combined suite using the temporary SQLite, local vault, cache, fixtures and coverage settings above. Both supplemental test files were already tracked in the fetched revision. The suite had 86 existing cases and six newly merged cases. The targeted API and browser checks ran separately.

Selected sanitized pytest output follows.

```text
collecting ... collected 92 items
tests/test_review_audit.py::test_s2_sec_03_rejected_unauthorized_review_is_audited PASSED [ 71%]
Required test coverage of 85.0% reached. Total coverage: 94.27%
================== 92 passed, 1 warning in 132.11s (0:02:12) ==================
```

Coverage.py JSON reported 3,688/3,824 statements and **971/1,118 branch arcs (86.85%)**, with 147 missing arcs. The existing dataset-disappearance test still covered `analysis.py:260 → 261`. In governance, `486 → 487` was covered and the fallback `486 → 490` remained missing. The single warning was the Starlette/AnyIO deprecation. [Branch assessment](../BRANCH_COVERAGE_VERIFICATION.md)

### Prepare acceptance cases

| Case or control | Observed result |
|---|---|
| S2-UT-06, undefined flagged local term | Prepare returned 422 naming the synthetic term, with no Prepare audit entry. |
| S2-UT-06, pending `age` field suggestion in `Checked` | Prepare returned 200, set `is_prepared=true`, listed `age` as hidden and wrote a Prepare audit event. **Failed.** |
| S2-IT-05, accepted field-label control | Prepare returned 200 with the accepted label before processing. Processing reached `AnalysisReady`. Preparing again returned 200 with no hidden fields or dictionary mismatches. |
| S2-IT-05, pending `age` field suggestion in `AnalysisReady` | After the coordinator cleared acceptance through the normal dictionary API, Prepare returned 200 and kept the dataset prepared. It listed `age` as hidden and added a Prepare audit event. **Failed.** |

### Rejected-review audit

S2-SEC-03 **passed** locally. The original submission, approval and denial assertions and the new rejected-review regression ran in the same suite. The new test used a synthetic submitted request and checked three non-reviewer attempts. Each returned 403 and added a persisted `access_review_rejected` record with actor, request target, attempted action, denied outcome and timestamp. The submitted request stayed unchanged and the rejected attempts added no normal decision event. The custodian control still produced its approved decision and audit. [Merged regression test](../../../backend/tests/test_review_audit.py) · [Local governance assertions](../../../backend/tests/test_assignment3_compliance.py)

### Coordinator browser check

The isolated revision built in the FastAPI production bundle profile using the unchanged lockfile. Chrome connected to real FastAPI on loopback with development personas, strict CSRF, temporary SQLite and local vault. The local server reported the tested SHA. No online translator was used.

1. The coordinator uploaded a synthetic CSV, selected **Yes** for `Ndiyo` in the UI and saved. The browser POST returned 200, and a separate GET confirmed the saved answer.
2. The setup used the normal coordinator dictionary API to seed an unaccepted `age` field-label suggestion. Check report, Local terms and Preparation showed a dash in the **Accepted translation** cell and offered no control to accept that suggestion. **Prepare dictionary** returned 200, listed `age` as hidden and left the suggestion unaccepted.

This was a targeted browser check. The earlier full-stack browser smoke, Playwright and visual runs retain their historical scope.
