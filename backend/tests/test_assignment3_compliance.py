"""Supplemental assertions for gaps identified against Assignment 3, using synthetic fixtures."""

from unittest.mock import patch

import httpx
import pytest
from sqlalchemy import select

from app.core.exceptions import DomainValidationError
from app.models.entities import AccessRequest, AnalysisView, AuditRecord, ChartSpec, Dataset, DatasetStatus, User
from app.services.audit import AuditService
from app.services.intake import DatasetChecker
from tests.test_sprint3_analysis_airlock import _setup_ready_approved_workspace


CSV = b"patient_id,age,visit_date,score\nSYN-1,35,2025-01-01,20\nSYN-2,40,2025-01-02,30\n"


def test_intake_audit_and_retry_after_response_loss(test_env, tokens):
    client = test_env["client"]
    storage = test_env["storage"]
    headers = {**tokens["coordinator"], "Idempotency-Key": "assignment3-synthetic"}
    data = {"title": "Synthetic retry", "object_id": "origin/synthetic-retry.csv"}
    files = {"file": ("synthetic.csv", CSV, "text/csv")}
    path = "/api/v1/datasets/upload"

    smallest = DatasetChecker.check(b"patient_id,age,visit_date\nSYN-1,35,2025-01-01\n")
    assert smallest.status == DatasetStatus.CHECKED and smallest.row_count == 1 and not smallest.blocking_errors

    with test_env["session_factory"]() as db:
        coordinator = db.get(User, "user-kamau")
        expired = test_env["idp"].issue_dev_token(coordinator, expires_minutes=-5)
    with patch.object(storage, "put_new", wraps=storage.put_new) as put:
        for unauthenticated in ({}, {"Authorization": "Bearer invalid"}, {"Authorization": f"Bearer {expired}"}):
            assert client.post(path, headers=unauthenticated, data=data, files=files).status_code == 401
        assert client.post(path, headers=tokens["researcher"], data=data, files=files).status_code == 403
        put.assert_not_called()
    with test_env["session_factory"]() as db:
        assert db.scalars(select(Dataset)).first() is None
        assert db.scalars(select(AuditRecord).where(AuditRecord.action == "uploaded")).first() is None

    def upload_with_lost_response():
        response = client.post(path, headers=headers, data=data, files=files)
        assert response.status_code == 201
        raise httpx.ReadTimeout("Synthetic response loss after successful upload")

    with patch.object(storage, "put_new", wraps=storage.put_new) as put:
        with pytest.raises(httpx.ReadTimeout):
            upload_with_lost_response()
        retry = client.post(path, headers=headers, data=data, files=files)
        assert retry.status_code == 201
        repeated_object = client.post(path, headers=tokens["coordinator"], data=data, files=files)
        assert repeated_object.status_code == 409
        put.assert_called_once_with(data["object_id"], CSV)

    result = retry.json()
    assert result["status"] == "Checked"
    assert storage.get(result["origin_object_id"]) == CSV
    assert storage.sha256(result["origin_object_id"]) == result["origin_sha256"]
    with test_env["session_factory"]() as db:
        uploaded = db.scalars(select(AuditRecord).where(AuditRecord.action == "uploaded")).one()
        assert uploaded.resource_id == result["dataset_id"] and uploaded.file_name == "synthetic.csv"
        assert uploaded.actor_id == "user-kamau" and uploaded.at is not None
        assert db.scalars(select(Dataset)).one().dataset_id == result["dataset_id"]
        with pytest.raises(DomainValidationError):
            AuditService.record(db, action="uploaded", actor_id=None, file_name="synthetic.csv")
        db.flush()
        assert db.scalars(select(AuditRecord).where(AuditRecord.action == "uploaded")).one() == uploaded


def test_scoped_request_boundaries_and_decision_audit(test_env, tokens):
    client = test_env["client"]
    dataset, _, _, _ = _setup_ready_approved_workspace(client, tokens)
    notifications = test_env["notifications"]
    notify = notifications.notify
    expected = []

    def notify_after_audit(db, user_id, event_type, message):
        if event_type in {"access_approved", "access_denied"}:
            request_id, project_id, reason = expected.pop(0)
            event = db.scalars(select(AuditRecord).where(AuditRecord.resource_id == request_id,
                                                        AuditRecord.action == event_type)).one()
            assert event.actor_id == "user-okoro" and event.at is not None
            assert project_id in event.details_json and reason in event.details_json
        return notify(db, user_id, event_type, message)

    for decision in ("approve", "deny"):
        project = client.post("/api/v1/projects", headers=tokens["researcher"], json={"title": decision})
        assert project.status_code == 201
        project_id = project.json()["project_id"]
        request_path = "/api/v1/access-requests"
        body = {"project_id": project_id, "dataset_id": dataset, "purpose": "x", "benefit": "x"}
        for field in ("purpose", "benefit"):
            assert client.post(request_path, headers=tokens["researcher"], json={**body, field: " "}).status_code == 422
        assert client.get(request_path, headers=tokens["researcher"], params={"project_id": project_id}).json() == []

        submitted = client.post(request_path, headers=tokens["researcher"], json=body)
        assert submitted.status_code == 201 and submitted.json()["status"] == "Submitted"
        request_id = submitted.json()["request_id"]
        detail_path = request_path + "/" + request_id
        if decision == "deny":
            blank = client.post(detail_path + "/review", headers=tokens["custodian"], json={"decision": "deny", "reason": " "})
            assert blank.status_code == 422 and "reason" in blank.json()["error"]["message"].lower()
            pending = client.get(detail_path, headers=tokens["researcher"]).json()
            assert pending["status"] == "InReview" and pending["decided_at"] is None

        reason = "Synthetic decision reason"
        expected.append((request_id, project_id, reason))
        with patch.object(notifications, "notify", side_effect=notify_after_audit) as spy:
            review = client.post(detail_path + "/review", headers=tokens["custodian"], json={"decision": decision, "reason": reason})
            spy.assert_called_once()
        assert review.status_code == 200
        assert not expected
        visible = client.get(detail_path, headers=tokens["researcher"]).json()
        assert visible["status"] == {"approve": "Approved", "deny": "Denied"}[decision]
        assert visible["project_id"] == project_id and visible["dataset_id"] == dataset
        assert visible["purpose"] == "x" and visible["benefit"] == "x"
        assert visible["reviewed_by"] == "user-okoro" and visible["decided_at"]
        assert visible["decision_reason"] == reason and visible["decision_audit_reference"]
        assert review.json()["notification"]["user_id"] == visible["requester_id"]
        with test_env["session_factory"]() as db:
            assert db.scalars(select(AccessRequest).where(AccessRequest.project_id == project_id)).one().request_id == request_id
            submitted_audit = db.scalars(select(AuditRecord).where(AuditRecord.resource_id == request_id,
                                                                   AuditRecord.action == "access_requested")).one()
            assert submitted_audit.actor_id == visible["requester_id"] and submitted_audit.at


def test_explore_boundaries_and_all_chart_types(test_env, tokens):
    client = test_env["client"]
    dataset, project, _, detail = _setup_ready_approved_workspace(client, tokens)
    headers = tokens["researcher"]
    view_path = f"/api/v1/projects/{project}/views"
    request = {"dataset_id": dataset, "selected_columns": ["age", "sex", "visit_date"]}
    with patch.object(test_env["storage"], "get", wraps=test_env["storage"].get) as read:
        view = client.post(view_path, headers=headers, json=request)
        read.assert_called_once_with(detail["analysis_object_id"])
    assert view.status_code == 201
    view_id = view.json()["view_id"]
    with test_env["session_factory"]() as db:
        stored = db.get(AnalysisView, view_id)
        assert stored.project_id == project and stored.dataset_id == dataset
        assert db.scalars(select(AuditRecord).where(AuditRecord.resource_id == view_id,
                                                    AuditRecord.action == "explored")).one().actor_id == "user-kang"

    for age, expected_rows in ((200, 0), (62, 1)):
        result = client.post(view_path, headers=headers, json={**request, "row_filters": [
            {"field": "age", "op": "eq", "value": age},
        ]})
        assert result.status_code == 201
        assert result.json()["matched_row_count"] == len(result.json()["rows"]) == expected_rows

    for chart_type, axis, measure in (
        ("bar", "sex", None), ("line", "visit_date", None), ("scatter", "age", "age"), ("pie", "sex", None),
    ):
        chart = client.post(f"{view_path}/{view_id}/charts", headers=headers,
                            json={"chart_type": chart_type, "x_field": axis, "y_field": measure})
        assert chart.status_code == 201
        spec = chart.json()["spec"]
        assert spec["view_id"] == view_id and spec["chart_type"] == chart_type and spec["x_field"] == axis
        assert chart.json()["data"]
    unsupported = client.post(f"{view_path}/{view_id}/charts", headers=headers,
                              json={"chart_type": "heatmap", "x_field": "sex"})
    assert unsupported.status_code == 422
    disallowed_field = client.post(f"{view_path}/{view_id}/charts", headers=headers,
                                   json={"chart_type": "bar", "x_field": "age", "y_field": "score"})
    assert disallowed_field.status_code == 422
    other_project = client.post("/api/v1/projects", headers=headers, json={"title": "Another synthetic project"})
    assert other_project.status_code == 201
    wrong_scope = client.post(f"/api/v1/projects/{other_project.json()['project_id']}/views/{view_id}/charts",
                              headers=headers, json={"chart_type": "bar", "x_field": "age"})
    assert wrong_scope.status_code == 404
    assert test_env["storage"].sha256(detail["origin_object_id"]) == detail["origin_sha256"]
    assert detail["analysis_object_id"] != detail["origin_object_id"]
    with test_env["session_factory"]() as db:
        assert len(db.scalars(select(ChartSpec).where(ChartSpec.view_id == view_id)).all()) == 4
        assert db.scalars(select(AuditRecord).where(AuditRecord.resource_id == dataset,
                                                    AuditRecord.action == "deidentified")).one().actor_id == "user-kamau"


def test_explore_requires_approval_readiness_and_safe_projection(test_env, tokens):
    client = test_env["client"]
    storage = test_env["storage"]
    headers = tokens["researcher"]
    dataset, approved_project, _, detail = _setup_ready_approved_workspace(client, tokens)
    project = client.post("/api/v1/projects", headers=headers, json={"title": "Synthetic pending project"})
    assert project.status_code == 201
    pending_project = project.json()["project_id"]
    pending_path = f"/api/v1/projects/{pending_project}/views"
    approved_path = f"/api/v1/projects/{approved_project}/views"
    payload = {"dataset_id": dataset, "selected_columns": ["age"]}
    with patch.object(storage, "get", wraps=storage.get) as read:
        assert client.post(pending_path, headers=headers, json=payload).status_code == 403
        request = client.post("/api/v1/access-requests", headers=headers, json={
            "project_id": pending_project, "dataset_id": dataset, "purpose": "Synthetic project", "benefit": "QA",
        })
        assert request.status_code == 201
        assert client.post(pending_path, headers=headers, json=payload).status_code == 403
        denied = client.post(f"/api/v1/access-requests/{request.json()['request_id']}/review",
                             headers=tokens["custodian"], json={"decision": "deny", "reason": "Synthetic review"})
        assert denied.status_code == 200
        assert client.post(pending_path, headers=headers, json=payload).status_code == 403
        read.assert_not_called()
        rejected = client.post(approved_path, headers=headers,
                               json={**payload, "selected_columns": ["participant_name"]})
        assert rejected.status_code == 422 and "identifier" in rejected.json()["error"]["message"].lower()
        assert all(call.args == (detail["analysis_object_id"],) for call in read.call_args_list)
        read.reset_mock()
        for state in (DatasetStatus.CHECKED, DatasetStatus.PROCESSING, DatasetStatus.PROCESS_FAILED):
            with test_env["session_factory"]() as db:
                db.get(Dataset, dataset).status = state.value
                db.commit()
            not_ready = client.post(approved_path, headers=headers, json=payload)
            assert not_ready.status_code == 409 and "view_id" not in not_ready.json()
        read.assert_not_called()
    with test_env["session_factory"]() as db:
        assert db.scalars(select(AnalysisView)).first() is None


def test_failed_processing_preserves_origin_and_rejects_retries(test_env, tokens):
    client = test_env["client"]
    storage = test_env["storage"]
    headers = tokens["coordinator"]
    upload = client.post("/api/v1/datasets/upload", headers=headers, data={"title": "Synthetic processing failure"},
                         files={"file": ("synthetic.csv", CSV, "text/csv")})
    assert upload.status_code == 201
    initial = upload.json()
    path = f"/api/v1/datasets/{initial['dataset_id']}"
    assert client.post(path + "/prepare", headers=headers).status_code == 200
    with patch.object(storage, "get", side_effect=OSError("Synthetic storage read failure")):
        assert client.post(path + "/process", headers=headers).status_code == 422
    failed = client.get(path, headers=headers).json()
    assert failed["status"] == "ProcessFailed" and not failed["analysis_object_id"]
    assert storage.sha256(initial["origin_object_id"]) == initial["origin_sha256"]
    for action in ("prepare", "process"):
        assert client.post(path + "/" + action, headers=headers).status_code == 409


def test_download_permissions_and_revocation_audit(test_env, tokens):
    client = test_env["client"]
    storage = test_env["storage"]
    dataset, project, request_id, detail = _setup_ready_approved_workspace(client, tokens)
    researcher = tokens["researcher"]
    custodian = tokens["custodian"]
    download = f"/api/v1/projects/{project}/datasets/{dataset}/download"
    requests = "/api/v1/access-requests"
    analysis = storage.get(detail["analysis_object_id"])
    with patch.object(storage, "get", wraps=storage.get) as read:
        result = client.get(download, headers=researcher)
        assert result.status_code == 200 and result.content == analysis
        assert result.headers.get("X-Audit-Receipt")
        read.assert_called_once_with(detail["analysis_object_id"])
    revoke = client.post(f"{requests}/{request_id}/review", headers=custodian,
                         json={"decision": "revoke", "reason": "Synthetic expiry"})
    assert revoke.status_code == 200

    with patch.object(storage, "get", wraps=storage.get) as read:
        for _ in range(2):
            rejected = client.get(download, headers=researcher)
            assert rejected.status_code == 403 and "content-disposition" not in rejected.headers
        for decision in ("deny", "approve"):
            submitted = client.post(requests, headers=researcher, json={
                "project_id": project, "dataset_id": dataset, "purpose": "Synthetic review", "benefit": "QA",
            })
            assert submitted.status_code == 201
            assert client.get(download, headers=researcher).status_code == 403
            reviewed = client.post(f"{requests}/{submitted.json()['request_id']}/review", headers=custodian,
                                   json={"decision": decision, "reason": "No export", "download_allowed": False})
            assert reviewed.status_code == 200
            rejected = client.get(download, headers=researcher)
            assert rejected.status_code == 403 and rejected.headers["content-type"].startswith("application/json")
            assert "content-disposition" not in rejected.headers
        read.assert_not_called()
    with test_env["session_factory"]() as db:
        successes = db.scalars(select(AuditRecord).where(AuditRecord.resource_id == dataset,
                                                        AuditRecord.action == "downloaded")).all()
        denials = db.scalars(select(AuditRecord).where(AuditRecord.resource_id == dataset,
                                                     AuditRecord.action == "download_denied")).all()
        assert len(successes) == 1 and successes[0].record_id == result.headers["X-Audit-Receipt"]
        assert len(denials) == 6 and all(row.actor_id == "user-kang" and row.at for row in denials)


def test_prepare_and_process_require_an_existing_dataset(test_env, tokens):
    client = test_env["client"]
    for action in ("prepare", "process"):
        response = client.post(f"/api/v1/datasets/synthetic-missing/{action}", headers=tokens["coordinator"])
        assert response.status_code == 404
