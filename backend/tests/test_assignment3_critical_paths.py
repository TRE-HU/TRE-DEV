"""Defensive acceptance tests for the remaining local Assignment 3 guard paths."""

import csv
import io
import json
import os
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import ClientError
from fastapi import Request
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.core.exceptions import DomainValidationError, OverwriteRejectedError, TooManyRequestsError
from app.core.rate_limit import SlidingWindowRateLimiter, client_ip
from app.core.security import TREIdentityProvider
from app.main import create_app
from app.models.entities import AccessRequest, AnalysisView, AuditRecord, Dataset, FieldDefinition, OutboundAirlockRequest, User
from app.services.audit import AuditService
from app.services.governance import GovernanceService
from app.services.intake import DatasetChecker
from app.services.storage import LocalWormStorage, S3WormStorage
from tests.conftest import prepare_dataset
from tests.test_assignment3_compliance import CSV
from tests.test_sprint3_analysis_airlock import _setup_ready_approved_workspace


def _upload(client, headers, data=CSV, filename="synthetic.csv"):
    response = client.post("/api/v1/datasets/upload", headers=headers, data={"title": "Synthetic dataset"},
                           files={"file": (filename, data, "text/csv")})
    assert response.status_code == 201
    return response.json()


def _project(client, headers):
    response = client.post("/api/v1/projects", headers=headers, json={"title": "Synthetic project"})
    assert response.status_code == 201
    return response.json()["project_id"]


def _audit(db, action, resource):
    return db.scalars(select(AuditRecord).where(AuditRecord.action == action,
                                               AuditRecord.resource_id == resource)).all()


def _assert_no_release(response, status):
    assert response.status_code == status
    assert set(response.json()) == {"error"}
    assert "content-disposition" not in response.headers and "x-audit-receipt" not in response.headers


def test_project_scope_and_failed_reviews_leave_request_undecided(test_env, tokens):
    client = test_env["client"]
    researcher, custodian = tokens["researcher"], tokens["custodian"]
    dataset = _upload(client, tokens["coordinator"])["dataset_id"]
    project = _project(client, researcher)
    project_path = f"/api/v1/projects/{project}"
    assert client.get("/api/v1/projects/synthetic-missing", headers=researcher).status_code == 404
    for role in ("researcher", "admin", "custodian"):
        result = client.get(project_path, headers=tokens[role])
        assert result.status_code == 200 and result.json()["project_id"] == project
    assert client.get(project_path, headers=tokens["researcher_b"]).status_code == 403

    request = client.post("/api/v1/access-requests", headers=researcher, json={
        "project_id": project, "dataset_id": dataset, "purpose": "Synthetic scope", "benefit": "QA",
    })
    assert request.status_code == 201
    request_id = request.json()["request_id"]
    path = f"/api/v1/access-requests/{request_id}"
    snapshot = client.get(path, headers=researcher).json()
    with patch.object(test_env["notifications"], "send_webhook_best_effort") as send:
        for role in ("researcher", "researcher_b"):
            denied = client.post(path + "/review", headers=tokens[role], json={"decision": "approve"})
            assert denied.status_code == 403
        missing = client.post("/api/v1/access-requests/synthetic-missing/review", headers=custodian,
                              json={"decision": "approve"})
        assert missing.status_code == 404
        rejected = client.post(path + "/review", headers=custodian,
                               json={"decision": "revoke", "reason": "Synthetic review"})
        assert rejected.status_code == 409
        assert "Only an Approved" in rejected.json()["error"]["message"]
        send.assert_not_called()
    assert client.get(path, headers=researcher).json() == snapshot
    with test_env["session_factory"]() as db:
        assert all(not _audit(db, action, request_id)
                   for action in ("access_approved", "access_denied", "access_revoked"))

    dispatched = []

    def read_audit_at_dispatch(notification_id, recipient, event_type, message):
        with test_env["session_factory"]() as db:
            rows = _audit(db, event_type, request_id)
            dispatched.append((recipient, len(rows), rows[0].actor_id if rows else None,
                               bool(rows and rows[0].at)))

    with patch.object(test_env["notifications"], "send_webhook_best_effort", side_effect=read_audit_at_dispatch):
        approved = client.post(path + "/review", headers=custodian, json={"decision": "approve"})
    assert approved.status_code == 200
    assert dispatched == [(snapshot["requester_id"], 1, "user-okoro", True)]
    with test_env["session_factory"]() as db:
        statement = select(AuditRecord.record_id).where(AuditRecord.resource_id == request_id)
        before = set(db.scalars(statement))
        with pytest.raises(DomainValidationError, match="action"):
            AuditService.record(db, action="  ", actor_id="user-okoro", resource_id=request_id)
        db.flush()
        assert set(db.scalars(statement)) == before


def test_workspace_membership_and_review_transition_guards(test_env, tokens):
    client = test_env["client"]
    researcher, other = tokens["researcher"], tokens["researcher_b"]
    admin, custodian = tokens["admin"], tokens["custodian"]
    project = _project(client, researcher)
    base = f"/api/v1/projects/{project}"
    membership = {"user_id": "user-researcher-b", "workspace_role": "standard_user"}
    checks = (
        ("/api/v1/projects/synthetic-missing/members", researcher, membership, 404),
        (base + "/members", researcher, {**membership, "workspace_role": "invalid-role"}, 422),
        (base + "/members", researcher, {**membership, "user_id": "synthetic-missing"}, 404),
        (base + "/members", other, membership, 403),
    )
    for path, headers, body, status in checks:
        assert client.post(path, headers=headers, json=body).status_code == status
    assert client.get(base, headers=other).status_code == 403

    granted = client.post(base + "/members", headers=admin, json=membership)
    assert granted.status_code == 201 and client.get(base, headers=other).status_code == 200
    denied = client.post(base + "/members", headers=other, json={**membership, "workspace_role": "manager"})
    assert denied.status_code == 403
    narrowed = client.post(base + "/members", headers=researcher,
                           json={**membership, "workspace_role": "contributor"})
    assert narrowed.status_code == 201 and narrowed.json()["member_id"] == granted.json()["member_id"]
    assert client.get(base, headers=other).status_code == 403

    data = {"project_id": project, "dataset_id": "synthetic-missing", "purpose": "Synthetic test", "benefit": "QA"}
    assert client.post("/api/v1/access-requests", headers=researcher, json=data).status_code == 404
    assert client.get("/api/v1/access-requests", headers=custodian, params={"project_id": project}).json() == []
    data["dataset_id"] = _upload(client, tokens["coordinator"])["dataset_id"]
    request = client.post("/api/v1/access-requests", headers=researcher, json=data)
    assert request.status_code == 201
    request_id = request.json()["request_id"]
    path = f"/api/v1/access-requests/{request_id}/start-review"
    assert client.post("/api/v1/access-requests/synthetic-missing/start-review", headers=custodian).status_code == 404
    started = client.post(path, headers=custodian)
    assert started.status_code == 200 and started.json()["status"] == "InReview"
    assert client.post(path, headers=custodian).status_code == 409
    with test_env["session_factory"]() as db:
        events = _audit(db, "access_review_started", request_id)
        assert len(events) == 1 and events[0].actor_id == "user-okoro" and events[0].at


@pytest.mark.parametrize("already_removed", [False, True], ids=["adapter-cleans", "already-removed"])
def test_local_worm_write_failure_leaves_no_partial_object(tmp_path, already_removed):
    storage = LocalWormStorage(tmp_path / "vault")
    key = "origin/synthetic.csv"
    target = storage.root / key
    untouched = storage.put_new("origin/other.csv", CSV)
    open_descriptor = os.fdopen

    def fail_while_opening(fd, mode):
        with open_descriptor(fd, mode) as handle:
            handle.write(b"incomplete synthetic bytes")
        if already_removed:
            target.chmod(0o600)
            target.unlink()
        raise OSError("Simulated write failure")

    with patch("app.services.storage.os.fdopen", side_effect=fail_while_opening):
        with pytest.raises(OSError, match="Simulated write failure"):
            storage.put_new(key, CSV)
    assert not storage.exists(key)
    assert storage.sha256(untouched.object_id) == untouched.sha256
    result = storage.put_new(key, CSV)
    with pytest.raises(OverwriteRejectedError):
        storage.put_new(key, b"different synthetic data")
    assert storage.get(key) == CSV and storage.sha256(key) == result.sha256


def test_s3_provider_failure_keeps_conditional_write_and_propagates(test_env):
    client = Mock()
    client.head_object.side_effect = ClientError({"Error": {"Code": "404"}}, "HeadObject")
    failure = ClientError({"Error": {"Code": "ServiceUnavailable"}}, "PutObject")
    client.put_object.side_effect = failure
    storage = S3WormStorage(test_env["settings"], client=client)
    with pytest.raises(ClientError) as caught:
        storage.put_new("origin/synthetic.csv", CSV)
    assert caught.value is failure
    client.put_object.assert_called_once_with(Bucket=storage.bucket, Key="origin/synthetic.csv",
                                              Body=CSV, IfNoneMatch="*")
    client.put_object.reset_mock()
    denied = ClientError({"Error": {"Code": "AccessDenied"}}, "HeadObject")
    client.head_object.side_effect = denied
    with pytest.raises(ClientError) as caught:
        storage.put_new("origin/synthetic.csv", CSV)
    assert caught.value is denied
    client.put_object.assert_not_called()
    client.get_object.side_effect = denied
    with pytest.raises(ClientError) as caught:
        storage.get("origin/synthetic.csv")
    assert caught.value is denied


@pytest.mark.parametrize("region", ["us-east-1", "us-west-2"])
def test_s3_bucket_initialization_uses_region_and_handles_creation_race(test_env, region):
    sdk = Mock()
    sdk.head_bucket.side_effect = ClientError({"Error": {"Code": "404"}}, "HeadBucket")
    sdk.create_bucket.side_effect = ClientError({"Error": {"Code": "BucketAlreadyOwnedByYou"}}, "CreateBucket")
    settings = test_env["settings"].model_copy(update={"s3_region": region})
    adapter = S3WormStorage(settings, client=sdk)
    expected = {"Bucket": adapter.bucket}
    if region != "us-east-1":
        expected["CreateBucketConfiguration"] = {"LocationConstraint": region}
    sdk.create_bucket.assert_called_once_with(**expected)
    sdk.put_object.assert_not_called()

    denied = ClientError({"Error": {"Code": "AccessDenied"}}, "CreateBucket")
    sdk.create_bucket.side_effect = denied
    with pytest.raises(ClientError) as caught:
        S3WormStorage(settings, client=sdk)
    assert caught.value is denied
    sdk.put_object.assert_not_called()


def test_identifier_configuration_and_filters_fail_without_publication(test_env, tokens):
    client = test_env["client"]
    dataset, project, _, _ = _setup_ready_approved_workspace(client, tokens)
    base = f"/api/v1/datasets/{dataset}"
    field = base + "/dictionary/participant_name"
    coordinator, researcher = tokens["coordinator"], tokens["researcher"]
    setting = client.patch(field, headers=coordinator, json={"cohort_filter_enabled": True})
    assert setting.status_code == 422 and "identifier" in setting.json()["error"]["message"].lower()
    field_lookup = client.patch(base + "/dictionary/synthetic-missing", headers=coordinator, json={"label": "Absent"})
    assert field_lookup.status_code == 404
    result = client.post(f"/api/v1/projects/{project}/views", headers=researcher, json={
        "dataset_id": dataset, "selected_columns": ["age"],
        "row_filters": [{"field": "participant_name", "op": "eq", "value": "Synthetic value"}],
    })
    _assert_no_release(result, 422)
    assert "filter" in result.json()["error"]["message"].lower()
    listed = client.get(f"/api/v1/projects/{project}/views", headers=researcher)
    assert listed.status_code == 200 and listed.json() == []
    detail = client.get(base, headers=coordinator).json()
    stored = next(item for item in detail["fields"] if item["field_name"] == "participant_name")
    assert stored["is_identifier"] and not stored["cohort_filter_enabled"]


def test_processing_uses_stored_ids_and_current_identifier_classification(test_env, tokens):
    client, storage = test_env["client"], test_env["storage"]
    coordinator, researcher = tokens["coordinator"], tokens["researcher"]
    raw = b"patient_id,age,visit_date,participant_name\nSYN-1,35,2025-01-01,Synthetic person\n"
    initial = _upload(client, coordinator, raw)
    dataset = initial["dataset_id"]
    base = f"/api/v1/datasets/{dataset}"
    field = base + "/dictionary/participant_name"
    changed = client.patch(field, headers=researcher, json={"is_identifier": False})
    _assert_no_release(changed, 403)
    prepare_dataset(client, coordinator, dataset)

    for _ in range(2):
        with patch.object(storage, "get", wraps=storage.get) as read:
            response = client.post(base + "/process", headers=coordinator, json={
                "origin_object_id": "origin/unused-synthetic.csv",
                "analysis_object_id": "analysis/unused-synthetic.csv",
            })
            read.assert_called_once_with(initial["origin_object_id"])
        assert response.status_code == 200
        ready = response.json()
        assert ready["status"] == "AnalysisReady"
        assert ready["origin_object_id"] == initial["origin_object_id"]
        assert ready["analysis_object_id"] not in {initial["origin_object_id"], "analysis/unused-synthetic.csv"}
        output = storage.get(ready["analysis_object_id"]).decode("utf-8")
        projection = csv.DictReader(io.StringIO(output))
        assert "participant_name" not in projection.fieldnames
        assert [row["age"] for row in projection] == ["35"]
        assert "Synthetic person" not in output

    assert storage.get(initial["origin_object_id"]) == raw
    assert storage.sha256(initial["origin_object_id"]) == initial["origin_sha256"]
    assert not storage.exists("analysis/unused-synthetic.csv")
    with test_env["session_factory"]() as db:
        audits = _audit(db, "deidentified", dataset)
        assert len(audits) == 2
        assert all(row.at and row.actor_id == "user-kamau" for row in audits)
        assert db.get(Dataset, dataset).analysis_object_id == ready["analysis_object_id"]


def test_reclassified_field_stays_out_of_analysis_with_prior_answer_translation(test_env, tokens):
    client, storage = test_env["client"], test_env["storage"]
    coordinator = tokens["coordinator"]
    raw = b"patient_id,age,visit_date,site_answer\nSYN-1,35,2025-01-01,Ndiyo\n"
    initial = _upload(client, coordinator, raw)
    dataset = initial["dataset_id"]
    base = f"/api/v1/datasets/{dataset}"
    confirmed = client.post(base + "/answer-translations", headers=coordinator, json={"items": [{
        "value": "Ndiyo", "language": "sw", "columns": {"site_answer": 1}, "total": 1, "answer": "Yes",
    }]})
    assert confirmed.status_code == 200 and confirmed.json()["items"][0]["answer"] == "Yes"
    marked = client.patch(base + "/dictionary/site_answer", headers=coordinator, json={"is_identifier": True})
    assert marked.status_code == 200 and marked.json()["is_identifier"]
    prepare_dataset(client, coordinator, dataset)
    processed = client.post(base + "/process", headers=coordinator)
    assert processed.status_code == 200 and processed.json()["status"] == "AnalysisReady"
    result = processed.json()
    rows = csv.DictReader(io.StringIO(storage.get(result["analysis_object_id"]).decode("utf-8")))
    assert rows.fieldnames == ["patient_id", "age", "visit_date"]
    assert list(rows) == [{"patient_id": "SYN-1", "age": "35", "visit_date": "2025-01-01"}]
    dictionary = next(field for field in result["fields"] if field["field_name"] == "site_answer")
    assert dictionary["is_identifier"] and dictionary["data_type"] == marked.json()["data_type"]
    assert storage.get(initial["origin_object_id"]) == raw


def test_explicit_dictionary_translation_requires_text(test_env, tokens):
    client = test_env["client"]
    coordinator = tokens["coordinator"]
    dataset = _upload(client, coordinator)["dataset_id"]
    path = f"/api/v1/datasets/{dataset}/dictionary/age"
    blank = client.patch(path, headers=coordinator, json={"accepted_translation": "  "})
    assert blank.status_code == 422 and "blank" in blank.json()["error"]["message"]
    missing = client.patch(path, headers=coordinator, json={"translation_accepted": True})
    assert missing.status_code == 422 and "without" in missing.json()["error"]["message"]
    accepted = client.patch(path, headers=coordinator, json={"accepted_translation": "Age in years"})
    assert accepted.status_code == 200
    assert accepted.json()["translation_accepted"] and accepted.json()["accepted_translation"] == "Age in years"
    with test_env["session_factory"]() as db:
        assert len(_audit(db, "field_definition_updated", dataset)) == 1


@pytest.mark.parametrize("raw, issue", [
    (b" , , \nSYN-1,35,2025-01-01\n", "0 columns"),
    (b"patient_id,age,,visit_date\nSYN-1,35,unused,2025-01-01\nSYN-2,40\n", "row width mismatch"),
], ids=["empty-header", "truncated-row"])
def test_structural_intake_failure_retains_origin_and_declines_processing(test_env, tokens, raw, issue):
    client, storage = test_env["client"], test_env["storage"]
    coordinator = tokens["coordinator"]
    result = _upload(client, coordinator, raw)
    dataset = result["dataset_id"]
    assert result["status"] == "CheckFailed"
    assert any(issue in entry for entry in result["check_report"]["blocking_errors"])
    assert storage.get(result["origin_object_id"]) == raw
    assert storage.sha256(result["origin_object_id"]) == result["origin_sha256"]
    assert client.post(f"/api/v1/datasets/{dataset}/process", headers=coordinator).status_code == 409
    with test_env["session_factory"]() as db:
        failed = _audit(db, "checkFailed", dataset)
        assert len(failed) == 1 and failed[0].actor_id == "user-kamau" and failed[0].at
        assert db.get(Dataset, dataset).analysis_object_id is None


def test_dataset_checker_rejects_duplicate_headers():
    result = DatasetChecker.check(b"patient_id,age,age,visit_date\nSYN-1,35,40,2025-01-01\n")
    assert not result.passed
    assert "CSV header contains duplicate column names" in result.blocking_errors


def test_rate_limit_expires_slots_and_uses_peer_if_forwarding_header_is_blank():
    observed_time = Mock(side_effect=[0.0, 0.1, 1.0])
    limiter = SlidingWindowRateLimiter()
    request = Request({"type": "http", "headers": [(b"x-forwarded-for", b" ")],
                       "client": ("127.0.0.1", 30000)})
    peer = client_ip(request)
    assert peer == "127.0.0.1"
    with patch("app.core.rate_limit.time", SimpleNamespace(monotonic=observed_time)):
        limiter.check(peer, max_requests=1, window_seconds=1)
        with pytest.raises(TooManyRequestsError):
            limiter.check(peer, max_requests=1, window_seconds=1)
        limiter.check(peer, max_requests=1, window_seconds=1)
    assert client_ip(Request({"type": "http", "headers": [], "client": None})) == "unknown"


def test_rate_limit_uses_first_address_from_proxy_forwarded_list():
    request = Request({"type": "http", "headers": [(b"x-forwarded-for", b" 192.0.2.4, 198.51.100.5")],
                       "client": ("127.0.0.1", 30000)})
    assert client_ip(request) == "192.0.2.4"


def test_oidc_mode_hides_dev_login_and_verification_token_headers(test_env):
    client = test_env["client"]
    test_env["settings"].auth_mode = "oidc_jwks"
    test_env["settings"].oidc_issuer = ""
    email = "synthetic-applicant@example.org"
    auth = "/api/v1/auth"
    assert client.get(auth + "/personas").status_code == 403
    assert client.post(auth + "/dev-login", json={"email": email}).status_code == 403
    assert client.post(auth + "/login", data={"email": email}).status_code == 403
    assert client.get(auth + "/login").status_code == 403

    path = "/api/v1/account-applications"
    application = client.post(path, json={
        "requestedRole": "Researcher", "fullName": "Synthetic Applicant", "email": email,
        "organization": "Synthetic University", "department": "Research", "position": "Analyst",
        "country": "USA", "affiliation": "Synthetic University", "consent": True,
    })
    assert application.status_code == 201 and application.json()["status"] == "PendingEmail"
    assert "X-TRE-Dev-Verification-Token" not in application.headers
    application_path = f"{path}/{application.json()['applicationId']}"
    resend = client.post(application_path + "/resend")
    assert resend.status_code == 204 and not resend.content
    assert "X-TRE-Dev-Verification-Token" not in resend.headers
    assert client.get(application_path).json()["emailVerified"] is False


def test_browser_login_rejects_unknown_account_without_issuing_session(test_env):
    client = test_env["client"]
    email = "unknown-synthetic@example.org"
    response = client.post("/api/v1/auth/login", data={"email": email}, follow_redirects=False)
    assert response.status_code == 401 and "set-cookie" not in response.headers
    with test_env["session_factory"]() as db:
        event = db.scalars(select(AuditRecord).where(AuditRecord.actor_id == f"email:{email}",
                                                     AuditRecord.action == "auth_failed")).one()
        assert event.outcome == "failed" and json.loads(event.details_json)["flow"] == "browser_login"


def test_explore_rejects_dataset_removed_after_approval_lookup(test_env, tokens):
    client, storage = test_env["client"], test_env["storage"]
    dataset, project, request_id, detail = _setup_ready_approved_workspace(client, tokens)
    get_approved_request = GovernanceService.get_approved_request

    def commit_removal_after_lookup(service, db, *, project_id, dataset_id):
        approved = get_approved_request(service, db, project_id=project_id, dataset_id=dataset_id)
        assert approved is not None and approved.request_id == request_id
        # Interleave a committed maintenance transaction between the real approval and Dataset reads.
        with test_env["session_factory"]() as writer:
            connection = writer.connection()
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
            writer.execute(delete(Dataset).where(Dataset.dataset_id == dataset))
            writer.commit()
        return approved

    with patch.object(GovernanceService, "get_approved_request", commit_removal_after_lookup):
        with patch.object(storage, "get", wraps=storage.get) as read:
            response = client.post(f"/api/v1/projects/{project}/views", headers=tokens["researcher"],
                                   json={"dataset_id": dataset, "selected_columns": ["age"]})
            read.assert_not_called()
    _assert_no_release(response, 404)
    assert response.json()["error"]["message"] == f"Dataset '{dataset}' not found"
    with test_env["session_factory"]() as db:
        assert db.get(Dataset, dataset) is None and db.get(AccessRequest, request_id) is None
        assert db.scalars(select(AnalysisView).where(AnalysisView.project_id == project)).first() is None
        assert db.scalars(select(AuditRecord).where(AuditRecord.action == "explored")).first() is None
    assert storage.exists(detail["origin_object_id"]) and storage.exists(detail["analysis_object_id"])


def test_explicit_docs_disable_hides_openapi_routes(test_env):
    settings = test_env["settings"].model_copy(update={"enable_docs": False})
    app = create_app(settings=settings, seed_on_startup=False)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/api/docs").status_code == 404
        assert client.get("/api/openapi.json").status_code == 404


def test_processing_rejects_origin_checksum_mismatch_without_analysis_write(test_env, tokens):
    client, storage = test_env["client"], test_env["storage"]
    coordinator = tokens["coordinator"]
    initial = _upload(client, coordinator)
    dataset = initial["dataset_id"]
    path = f"/api/v1/datasets/{dataset}"
    prepare_dataset(client, coordinator, dataset)
    with patch.object(storage, "get", return_value=b"different synthetic bytes") as read:
        with patch.object(storage, "put_new", wraps=storage.put_new) as write:
            response = client.post(path + "/process", headers=coordinator)
            write.assert_not_called()
        read.assert_called_once_with(initial["origin_object_id"])
    assert response.status_code == 422 and "integrity" in response.json()["error"]["message"].lower()
    detail = client.get(path, headers=coordinator).json()
    assert detail["status"] == "ProcessFailed" and detail["analysis_object_id"] is None
    assert storage.sha256(initial["origin_object_id"]) == initial["origin_sha256"]


def test_preparation_rechecks_dictionary_against_existing_analysis(test_env, tokens):
    client, storage = test_env["client"], test_env["storage"]
    coordinator = tokens["coordinator"]
    initial = _upload(client, coordinator)
    dataset = initial["dataset_id"]
    base = f"/api/v1/datasets/{dataset}"
    prepare_dataset(client, coordinator, dataset)
    processed = client.post(base + "/process", headers=coordinator)
    assert processed.status_code == 200
    analysis_key = processed.json()["analysis_object_id"]
    original_analysis = storage.get(analysis_key)
    compatible = client.post(base + "/prepare", headers=coordinator)
    assert compatible.status_code == 200 and compatible.json()["validation_mismatches"] == []

    # Model legacy dictionary drift without modifying either vaulted object.
    with test_env["session_factory"]() as db:
        field = db.scalars(select(FieldDefinition).where(FieldDefinition.dataset_id == dataset,
                                                        FieldDefinition.field_name == "score")).one()
        db.delete(field)
        db.commit()
    drift = client.post(base + "/prepare", headers=coordinator)
    assert drift.status_code == 200
    assert drift.json()["validation_mismatches"] == ["Field(s) in analysis data missing from dictionary: score"]
    assert storage.get(analysis_key) == original_analysis
    with test_env["session_factory"]() as db:
        assert any(json.loads(row.details_json)["dictionary_mismatches"] for row in _audit(db, "prepared", dataset))

    # Model incomplete legacy metadata for a distinct, still-Checked dataset.
    unchecked = _upload(client, coordinator)["dataset_id"]
    with test_env["session_factory"]() as db:
        for entry in db.scalars(select(FieldDefinition).where(FieldDefinition.dataset_id == unchecked)):
            db.delete(entry)
        db.commit()
    not_prepared = client.post(f"/api/v1/datasets/{unchecked}/prepare", headers=coordinator)
    assert not_prepared.status_code == 422 and "dictionary" in not_prepared.json()["error"]["message"].lower()
    with test_env["session_factory"]() as db:
        assert not db.get(Dataset, unchecked).is_prepared
        assert not _audit(db, "prepared", unchecked)


def test_download_and_export_reject_missing_stale_or_invalid_resources(test_env, tokens):
    client, storage = test_env["client"], test_env["storage"]
    dataset, project, _, detail = _setup_ready_approved_workspace(client, tokens)
    researcher, custodian = tokens["researcher"], tokens["custodian"]
    path = f"/api/v1/projects/{project}"
    export_path = path + "/airlock/exports"
    export_body = {"dataset_id": dataset, "justification": "Synthetic test export"}
    missing_download = client.get(path + "/datasets/synthetic-missing/download", headers=researcher)
    _assert_no_release(missing_download, 404)
    with patch.object(storage, "get", return_value=b"unexpected synthetic bytes") as read:
        mismatch = client.get(f"{path}/datasets/{dataset}/download", headers=researcher)
        read.assert_called_once_with(detail["analysis_object_id"])
    _assert_no_release(mismatch, 422)
    assert "integrity" in mismatch.json()["error"]["message"].lower()

    other = _project(client, researcher)
    with patch.object(storage, "get", wraps=storage.get) as read:
        no_approval = client.post(f"/api/v1/projects/{other}/airlock/exports", headers=researcher, json=export_body)
        _assert_no_release(no_approval, 403)
        wrong_view = client.post(export_path, headers=researcher, json={**export_body, "view_id": "missing-view"})
        _assert_no_release(wrong_view, 404)
        blank_reason = client.post(export_path, headers=researcher, json={**export_body, "justification": "   "})
        _assert_no_release(blank_reason, 422)
        bad_format = client.post(export_path, headers=researcher, json={**export_body, "export_format": "txt"})
        _assert_no_release(bad_format, 422)
        _assert_no_release(client.get("/api/v1/airlock/exports/synthetic-missing/download", headers=researcher), 404)
        assert client.post("/api/v1/airlock/exports/synthetic-missing/review", headers=custodian,
                           json={"decision": "approve"}).status_code == 404
        read.assert_not_called()

    with test_env["session_factory"]() as db:
        assert not _audit(db, "downloaded", dataset)
        assert db.scalars(select(OutboundAirlockRequest)).first() is None
    created = client.post(export_path, headers=researcher, json=export_body)
    assert created.status_code == 201
    export_id = created.json()["export_id"]
    export = f"/api/v1/airlock/exports/{export_id}"
    premature_revoke = client.post(export + "/review", headers=custodian, json={"decision": "revoke"})
    assert premature_revoke.status_code == 409
    assert client.post(export + "/review", headers=custodian, json={"decision": "approve"}).status_code == 200
    assert client.post(export + "/review", headers=custodian, json={"decision": "approve"}).status_code == 409
    late_reject = client.post(export + "/review", headers=custodian,
                              json={"decision": "reject", "reason": "Synthetic late decision"})
    assert late_reject.status_code == 409

    mark = client.patch(f"/api/v1/datasets/{dataset}/dictionary/age", headers=tokens["coordinator"],
                        json={"is_identifier": True})
    assert mark.status_code == 200
    with patch.object(storage, "get", wraps=storage.get) as read:
        _assert_no_release(client.post(export_path, headers=researcher, json=export_body), 409)
        _assert_no_release(client.get(export + "/download", headers=researcher), 409)
        read.assert_not_called()
    with test_env["session_factory"]() as db:
        assert db.scalars(select(OutboundAirlockRequest)).one().download_count == 0
        assert not _audit(db, "airlock_exported", export_id)
    assert storage.sha256(detail["origin_object_id"]) == detail["origin_sha256"]


def test_upload_boundary_rejects_other_signature_and_keeps_safe_filename(test_env, tokens):
    client, storage = test_env["client"], test_env["storage"]
    coordinator = tokens["coordinator"]
    unrelated_provider = TREIdentityProvider(test_env["settings"].model_copy(
        update={"jwt_secret": "synthetic-alternate-signing-fixture-not-a-real-secret"},
    ))
    with test_env["session_factory"]() as db:
        other_token = unrelated_provider.issue_dev_token(db.get(User, "user-kamau"))
    with patch.object(storage, "put_new", wraps=storage.put_new) as write:
        denied = client.post("/api/v1/datasets/upload", headers={"Authorization": f"Bearer {other_token}"},
                             data={"title": "Synthetic upload"}, files={"file": ("safe.csv", CSV, "text/csv")})
        _assert_no_release(denied, 401)
        write.assert_not_called()
    with test_env["session_factory"]() as db:
        assert db.scalars(select(Dataset)).first() is None
        assert db.scalars(select(AuditRecord).where(AuditRecord.action == "uploaded")).first() is None

    filename = "sample<b>&'name.csv"
    result = _upload(client, coordinator, filename=filename)
    assert not any(character in result["file_name"] for character in "<>&'")
    empty = client.post("/api/v1/datasets/upload", headers=coordinator, data={"title": "Synthetic empty file"},
                        files={"file": (filename, b"", "text/csv")})
    assert empty.status_code == 422 and empty.headers["content-type"].startswith("application/json")
    assert filename not in empty.text and "Traceback" not in empty.text
    with test_env["session_factory"]() as db:
        audit = _audit(db, "uploaded", result["dataset_id"])
        assert len(audit) == 1 and audit[0].file_name == result["file_name"] and audit[0].at
