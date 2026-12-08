"""Additional thorough tests for Soft-WORM S3/Local storage, Outbound Airlock edge cases, Cohort operators,
Charts (line/pie/sum/min/max), Workspace RBAC, OIDC/Cookie auth, Notifications resilience, OpenAPI & safe 500."""

from __future__ import annotations

import hashlib
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.exceptions import (
    DomainValidationError,
    ForbiddenError,
    NotFoundError,
    OverwriteRejectedError,
    UnauthorizedError,
)
from app.core.security import TREIdentityProvider, map_role
from app.main import create_app
from app.models.entities import UserRole
from app.services.analysis import FilterClause, apply_row_filters
from app.services.notifications import AsyncNotificationService
from app.services.processing import normalize_date, phq9_severity
from app.services.storage import InMemoryWormStorage, LocalWormStorage, S3WormStorage, build_storage
from app.services.translation import LocalClinicalTranslationService
from tests.conftest import KISUMU_RAW_CSV, prepare_dataset
from tests.test_sprint3_analysis_airlock import _setup_ready_approved_workspace


# -------------------- STORAGE (LOCAL + S3 + IN-MEMORY) --------------------


def test_local_and_inmemory_worm_storage_branches(tmp_path: Path):
    mem = InMemoryWormStorage()
    with pytest.raises(NotFoundError):
        mem.get("missing")
    with pytest.raises(NotFoundError):
        mem.sha256("missing")

    local = LocalWormStorage(tmp_path / "vault")
    assert not local.exists("origin/test.csv")
    stored = local.put_new("origin/test.csv", b"a,b\n1,2\n")
    assert local.exists("origin/test.csv")
    assert local.get("origin/test.csv") == b"a,b\n1,2\n"
    assert local.sha256("origin/test.csv") == stored.sha256

    # Soft WORM overwrite rejected
    with pytest.raises(OverwriteRejectedError):
        local.put_new("origin/test.csv", b"overwrite")

    # Missing key & path traversal blocked
    with pytest.raises(NotFoundError):
        local.get("origin/does-not-exist.csv")
    with pytest.raises(NotFoundError):
        local.sha256("origin/does-not-exist.csv")
    with pytest.raises(DomainValidationError):
        local.put_new("../../etc/passwd", b"x")


def test_s3_worm_storage_mocked_client():
    """Verify S3/MinIO Soft WORM: HeadObject check, IfNoneMatch='*', PreconditionFailed race, get, sha256."""
    s3_cfg = Settings(storage_backend="s3", s3_bucket="ghtre-vault", require_https_externals=False)
    mock_client = MagicMock()
    # 1) exists=True -> OverwriteRejectedError before put_object
    mock_client.head_object.return_value = {"ContentLength": 10}
    s3 = S3WormStorage(s3_cfg, client=mock_client)
    assert s3.exists("k1") is True
    with pytest.raises(OverwriteRejectedError):
        s3.put_new("k1", b"data")
    mock_client.put_object.assert_not_called()

    # HTTPS enforcement in prod/staging
    with pytest.raises(DomainValidationError):
        S3WormStorage(
            Settings(storage_backend="s3", s3_endpoint_url="http://minio:9000", require_https_externals=True),
            client=mock_client,
        )

    # 2) exists=False (404) -> put_object with IfNoneMatch="*"
    not_found_err = ClientError({"Error": {"Code": "404", "Message": "Not Found"}}, "HeadObject")
    mock_client.head_object.side_effect = not_found_err
    stored = s3.put_new("k2", b"hello")
    assert stored.object_id == "k2"
    assert stored.sha256 == hashlib.sha256(b"hello").hexdigest()
    _, kwargs = mock_client.put_object.call_args
    assert kwargs["IfNoneMatch"] == "*"

    # 3) Concurrent race condition -> PreconditionFailed -> OverwriteRejectedError
    precond_err = ClientError({"Error": {"Code": "PreconditionFailed", "Message": "Exists"}}, "PutObject")
    mock_client.put_object.side_effect = precond_err
    with pytest.raises(OverwriteRejectedError):
        s3.put_new("k3", b"race")

    # 4) get() + sha256() + NoSuchKey -> NotFoundError
    body_mock = MagicMock()
    body_mock.read.return_value = b"payload"
    mock_client.get_object.return_value = {"Body": body_mock}
    assert s3.get("k2") == b"payload"
    assert s3.sha256("k2") == hashlib.sha256(b"payload").hexdigest()

    no_key_err = ClientError({"Error": {"Code": "NoSuchKey", "Message": "Missing"}}, "GetObject")
    mock_client.get_object.side_effect = no_key_err
    with pytest.raises(NotFoundError):
        s3.get("missing")

    # build_storage factory branches & boto3 path-style (MinIO) vs IAM role (AWS S3)
    assert isinstance(build_storage(Settings(storage_backend="memory")), InMemoryWormStorage)
    assert isinstance(build_storage(Settings(storage_backend="local")), LocalWormStorage)

    with patch("boto3.client") as mock_boto:
        mock_boto.return_value = MagicMock()
        # MinIO custom endpoint -> path-style addressing + explicit credentials
        S3WormStorage(
            Settings(
                storage_backend="s3",
                s3_endpoint_url="http://tre-minio:9000",
                s3_access_key="treminio",
                s3_secret_key="secret",
                s3_force_path_style=True,
            )
        )
        _, kwargs = mock_boto.call_args
        assert kwargs["endpoint_url"] == "http://tre-minio:9000"
        assert kwargs["aws_access_key_id"] == "treminio"
        assert kwargs["config"].s3["addressing_style"] == "path"

        # Real Amazon S3 (no endpoint_url, no static keys -> uses EC2 IAM Role + auto addressing)
        S3WormStorage(
            Settings(
                storage_backend="s3",
                s3_endpoint_url="",
                s3_access_key="",
                s3_secret_key="",
                s3_region="us-east-1",
                require_https_externals=True,
            )
        )
        _, kwargs_aws = mock_boto.call_args
        assert "endpoint_url" not in kwargs_aws
        assert "aws_access_key_id" not in kwargs_aws
        assert kwargs_aws["config"].s3["addressing_style"] == "auto"


# -------------------- PROCESSING & TRANSLATION HELPERS --------------------


def test_processing_normalization_and_translation_helpers():
    assert normalize_date("2025-06-21") == "2025-06-21"
    assert normalize_date("18/04/2025") == "2025-04-18"
    assert normalize_date("17-Feb-74") == "1974-02-17"
    assert normalize_date("06-Dec-22") == "2022-12-06"
    assert normalize_date("not-a-date") == "not-a-date"
    assert normalize_date("") == ""

    assert phq9_severity(0) == "None-minimal"
    assert phq9_severity(7) == "Mild"
    assert phq9_severity(12) == "Moderate"
    assert phq9_severity(17) == "Moderately severe"
    assert phq9_severity(22) == "Severe"

    svc = LocalClinicalTranslationService()
    assert svc.suggest("Jinsia", "sex") == "Sex (Female / Male)"
    assert svc.suggest("UnknownHeader", "unknown_header").startswith("Suggested English label")
    assert svc.suggest("", "my_field") == "My Field"


# -------------------- COHORT FILTER OPERATORS & ALL CHART TYPES --------------------


def test_cohort_filter_operators_and_charts_api(test_env, tokens):
    rows = [
        {"name": "Alpha Clinic", "age": "25", "score": "5"},
        {"name": "Beta Clinic", "age": "40", "score": "15"},
        {"name": "Gamma", "age": "bad", "score": ""},
    ]
    assert len(apply_row_filters(rows, [FilterClause("name", "ne", "Gamma")])) == 2
    assert len(apply_row_filters(rows, [FilterClause("score", "is_empty")])) == 1
    assert len(apply_row_filters(rows, [FilterClause("score", "not_empty")])) == 2
    assert len(apply_row_filters(rows, [FilterClause("age", "lt", 30)])) == 1
    assert len(apply_row_filters(rows, [FilterClause("age", "lte", 40)])) == 2
    assert len(apply_row_filters(rows, [FilterClause("age", "gt", 30)])) == 1
    assert len(apply_row_filters(rows, [FilterClause("name", "in", ["Alpha Clinic", "Gamma"])])) == 2
    assert len(apply_row_filters(rows, [FilterClause("name", "contains", "clinic")])) == 2
    assert len(apply_row_filters(rows, [FilterClause("age", "gt", "not-num")])) == 0
    with pytest.raises(DomainValidationError):
        apply_row_filters(rows, [FilterClause("name", "regex_eval", ".*")])

    c = test_env["client"]
    ds_id, proj_id, _req_id, _ = _setup_ready_approved_workspace(c, tokens, download_allowed=False)

    # Public visibility rejected (TRE cohorts can only be 'private' or 'internal')
    bad_vis = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={"dataset_id": ds_id, "visibility": "public", "selected_columns": ["age"]},
    )
    assert bad_vis.status_code == 422

    # Create a view and test line + pie charts + sum/min/max/count aggregations + list views/charts
    v = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={
            "dataset_id": ds_id,
            "name": "All Analysis View",
            "visibility": "private",
            "selected_columns": ["patient_id", "sex", "age", "visit_date", "phq9_total", "phq9_severity"],
        },
    )
    assert v.status_code == 201
    view_id = v.json()["view_id"]

    # List views
    vlist = c.get(f"/api/v1/projects/{proj_id}/views", headers=tokens["researcher"])
    assert vlist.status_code == 200 and len(vlist.json()) == 1

    # Line chart with sum, pie chart with count, bar with min and max
    for payload in [
        {"chart_type": "line", "x_field": "visit_date", "y_field": "phq9_total", "aggregation": "sum"},
        {"chart_type": "pie", "x_field": "sex", "aggregation": "count"},
        {"chart_type": "bar", "x_field": "sex", "y_field": "age", "aggregation": "min"},
        {"chart_type": "bar", "x_field": "sex", "y_field": "age", "aggregation": "max"},
    ]:
        r = c.post(f"/api/v1/projects/{proj_id}/views/{view_id}/charts", headers=tokens["researcher"], json=payload)
        assert r.status_code == 201, r.text

    charts = c.get(f"/api/v1/projects/{proj_id}/views/{view_id}/charts", headers=tokens["researcher"])
    assert charts.status_code == 200 and len(charts.json()) == 4

    # S3-IT-08: download_allowed=False -> direct download returns 403!
    denied_dl = c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/download", headers=tokens["researcher"])
    assert denied_dl.status_code == 403


# -------------------- OUTBOUND AIRLOCK REJECT / REVOKE / JSON EXPORT --------------------


def test_outbound_airlock_reject_revoke_and_json_export(test_env, tokens):
    c = test_env["client"]
    ds_id, proj_id, _req_id, _ = _setup_ready_approved_workspace(c, tokens, download_allowed=True)

    # Request export 1 (JSON format) -> Custodian rejects (blank reason -> 422, valid reason -> Rejected)
    e1 = c.post(
        f"/api/v1/projects/{proj_id}/airlock/exports",
        headers=tokens["researcher"],
        json={"dataset_id": ds_id, "justification": "JSON summary", "export_format": "json"},
    )
    assert e1.status_code == 201
    e1_id = e1.json()["export_id"]

    # Pending queue visible to Custodian; Researcher sees only own project exports
    q = c.get("/api/v1/airlock/exports", params={"status": "Pending"}, headers=tokens["custodian"])
    assert q.status_code == 200 and any(x["export_id"] == e1_id for x in q.json())

    # Project exports list
    pe = c.get("/api/v1/airlock/exports", params={"project_id": proj_id}, headers=tokens["researcher"])
    assert pe.status_code == 200 and len(pe.json()) == 1
    # Non-member cannot list project exports
    assert c.get("/api/v1/airlock/exports", params={"project_id": proj_id}, headers=tokens["researcher_b"]).status_code == 403

    # Reject requires reason
    assert (
        c.post(
            f"/api/v1/airlock/exports/{e1_id}/review",
            headers=tokens["custodian"],
            json={"decision": "reject", "reason": "  "},
        ).status_code
        == 422
    )
    rej = c.post(
        f"/api/v1/airlock/exports/{e1_id}/review",
        headers=tokens["custodian"],
        json={"decision": "reject", "reason": "Cell counts too small"},
    )
    assert rej.status_code == 200 and rej.json()["export_request"]["status"] == "Rejected"

    # Request export 2 (JSON) -> approve -> download JSON -> revoke export -> download 403
    e2 = c.post(
        f"/api/v1/projects/{proj_id}/airlock/exports",
        headers=tokens["researcher"],
        json={"dataset_id": ds_id, "justification": "Approved JSON", "export_format": "json"},
    )
    e2_id = e2.json()["export_id"]
    c.post(
        f"/api/v1/airlock/exports/{e2_id}/review",
        headers=tokens["custodian"],
        json={"decision": "approve", "reason": "Cleared"},
    )
    dl_json = c.get(f"/api/v1/airlock/exports/{e2_id}/download", headers=tokens["researcher"])
    assert dl_json.status_code == 200
    assert dl_json.headers["content-type"].startswith("application/json")
    assert len(dl_json.json()) == 5

    # Revoke export specifically -> 403 on replay
    rev = c.post(
        f"/api/v1/airlock/exports/{e2_id}/review",
        headers=tokens["custodian"],
        json={"decision": "revoke", "reason": "Expired"},
    )
    assert rev.status_code == 200 and rev.json()["export_request"]["status"] == "Revoked"
    assert c.get(f"/api/v1/airlock/exports/{e2_id}/download", headers=tokens["researcher"]).status_code == 403


# -------------------- GOVERNANCE, HASH DE-ID, AUTH COOKIES, OPENAPI & SAFE 500 --------------------


def test_governance_edge_cases_deid_mode_and_auth_endpoints(test_env, tokens):
    c = test_env["client"]

    # OpenAPI v3 + Swagger UI at /api/docs (non-prod) + root banner, and disabled in prod
    root_resp = c.get("/")
    assert root_resp.status_code == 200 and root_resp.json()["docs"] == "/api/docs"
    assert c.get("/api/openapi.json").status_code == 200
    assert c.get("/api/docs").status_code == 200

    prod_app = create_app(
        settings=Settings(
            environment="prod",
            auth_mode="oidc_jwks",
            jwt_secret="prod-only-verified-32-byte-secret-key!",
            cors_origins="https://tre.example.org",
        ),
        seed_on_startup=False,
    )
    prod_client = TestClient(prod_app)
    assert prod_client.get("/api/docs").status_code == 404
    assert prod_client.get("/api/openapi.json").status_code == 404
    assert prod_client.get("/").json()["docs"] is None

    # Cookie-based auth + browser /login + /personas + /logout + /tokens list + /notifications
    assert c.get("/api/v1/auth/personas").status_code == 200
    assert c.post("/api/v1/auth/dev-login", json={"email": "nobody@example.org"}).status_code == 401
    login_html = c.get("/api/v1/auth/login")
    assert login_html.status_code == 200 and "amina.kamau@hospital.ke" in login_html.text
    browser_post = c.post("/api/v1/auth/login", data={"email": "ezer.kang@howard.edu"}, follow_redirects=False)
    assert browser_post.status_code == 303 and browser_post.headers["location"] == "/"
    assert c.get("/api/v1/auth/me").status_code == 200  # authenticates via tre_session cookie!
    c.post("/api/v1/auth/logout")
    assert c.get("/api/v1/auth/me").status_code == 401
    login = c.post("/api/v1/auth/dev-login", json={"email": "ezer.kang@howard.edu"})
    assert login.status_code == 200
    assert c.get("/api/v1/auth/me").status_code == 200
    c.post("/api/v1/auth/logout")
    assert c.get("/api/v1/auth/me").status_code == 401
    assert c.get("/api/v1/auth/tokens", headers=tokens["researcher"]).status_code == 200
    assert c.delete("/api/v1/auth/tokens/does-not-exist", headers=tokens["researcher"]).status_code == 404
    assert c.get("/api/v1/auth/notifications", headers=tokens["researcher"]).status_code == 200

    # Hash mode rejected + dataset listing + update field accept_suggestion + dictionary list
    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Identifier Drop Study"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    ds_id = up.json()["dataset_id"]
    assert c.get("/api/v1/datasets", headers=tokens["coordinator"]).status_code == 200
    detail = c.get(f"/api/v1/datasets/{ds_id}", headers=tokens["coordinator"])
    assert detail.status_code == 200
    assert detail.json()["check_report"]["passed"] is True

    upd = c.patch(
        f"/api/v1/datasets/{ds_id}/dictionary/sex",
        headers=tokens["coordinator"],
        json={"suggested_translation": "Sex", "translation_accepted": True, "cohort_filter_enabled": True},
    )
    assert upd.status_code == 200 and upd.json()["translation_accepted"] is True

    # Hash mode was removed: it is rejected up front and the dataset stays Checked (not ProcessFailed)
    proc_hash = c.post(
        f"/api/v1/datasets/{ds_id}/process",
        headers=tokens["coordinator"],
        json={"identifier_mode": "hash"},
    )
    assert proc_hash.status_code == 422
    assert c.get(f"/api/v1/datasets/{ds_id}", headers=tokens["coordinator"]).json()["status"] == "Checked"
    prepare_dataset(c, tokens["coordinator"], ds_id)
    proc_drop = c.post(
        f"/api/v1/datasets/{ds_id}/process",
        headers=tokens["coordinator"],
        json={"identifier_mode": "drop"},
    )
    assert proc_drop.status_code == 200
    dropped_csv = test_env["storage"].get(proc_drop.json()["analysis_object_id"]).decode("utf-8")
    assert "Wanjiku Oloo" not in dropped_csv
    assert "participant_name" not in dropped_csv.splitlines()[0]  # identifier column dropped

    # Project listing, detail, member authorization, duplicate DAR -> 409, deny DAR -> Denied, re-review -> 409
    proj = c.post("/api/v1/projects", headers=tokens["researcher"], json={"title": "P2"})
    proj_id = proj.json()["project_id"]
    assert c.get("/api/v1/projects", headers=tokens["researcher"]).status_code == 200
    assert c.get("/api/v1/projects", headers=tokens["custodian"]).status_code == 200
    assert c.get(f"/api/v1/projects/{proj_id}", headers=tokens["researcher"]).status_code == 200
    assert c.get(f"/api/v1/projects/{proj_id}", headers=tokens["researcher_b"]).status_code == 403

    dar1 = c.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={"project_id": proj_id, "dataset_id": ds_id, "purpose": "P", "benefit": "B"},
    )
    assert dar1.status_code == 201
    req_id = dar1.json()["request_id"]
    # Duplicate pending DAR -> 409
    dar_dup = c.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={"project_id": proj_id, "dataset_id": ds_id, "purpose": "P2", "benefit": "B2"},
    )
    assert dar_dup.status_code == 409

    # Deny with reason -> Denied; reviewing again -> 409
    den = c.post(
        f"/api/v1/access-requests/{req_id}/review",
        headers=tokens["custodian"],
        json={"decision": "deny", "reason": "Scope mismatch"},
    )
    assert den.status_code == 200 and den.json()["access_request"]["status"] == "Denied"
    re_rev = c.post(
        f"/api/v1/access-requests/{req_id}/review",
        headers=tokens["custodian"],
        json={"decision": "approve"},
    )
    assert re_rev.status_code == 409

    # Notifications webhook best-effort failure resilience (never raises)
    notif_svc = AsyncNotificationService(
        Settings(notification_webhook_url="https://hooks.example/tre", require_https_externals=True)
    )
    with patch("app.services.notifications.httpx.post") as mock_post:
        db = test_env["session_factory"]()
        try:
            rec = notif_svc.notify(db, "user-kang", "test", "Hello")
            db.commit()
            notif_svc.send_webhook_best_effort(rec.notification_id, "user-kang", "test", "Hello")
            mock_post.assert_called_once()
        finally:
            db.close()

    # Non-HTTPS webhook skipped when require_https_externals=True
    notif_http = AsyncNotificationService(
        Settings(notification_webhook_url="http://insecure.example/hook", require_https_externals=True)
    )
    with patch("app.services.notifications.httpx.post") as mock_http_post:
        notif_http.send_webhook_best_effort("n1", "user-kang", "test", "Skipped")
        mock_http_post.assert_not_called()

    # Role mapping groups/roles claims coverage
    assert map_role({"roles": ["Custodian"]}) == UserRole.CUSTODIAN
    assert map_role({"groups": ["tre_admin"]}) == UserRole.ADMIN
    assert map_role({"tre_role": "researcher"}) == UserRole.RESEARCHER

    # Safe 500 handler never leaks internal exception details (OWASP A10:2025)
    app_500 = create_app(settings=test_env["settings"], seed_on_startup=False)

    @app_500.get("/_boom_test")
    def _boom():
        raise RuntimeError("secret-db-password-leak")

    c500 = TestClient(app_500, raise_server_exceptions=False)
    r500 = c500.get("/_boom_test")
    assert r500.status_code == 500
    assert "secret-db-password-leak" not in r500.text
    assert r500.json()["error"]["code"] == "internal_server_error"
