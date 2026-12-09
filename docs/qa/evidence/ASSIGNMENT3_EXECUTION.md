# Assignment 3 local execution evidence

December 8, 2026 · application revision `9aeb9b195633f94b1e97995aeb8949a6916c4b24` · Windows Python 3.13.4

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
