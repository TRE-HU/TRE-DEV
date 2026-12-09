"""Access expiry (PP-4 / UC-7): a custodian may set an optional last day of access when approving."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.models.entities import AccessRequest, AccessRequestStatus, AuditRecord
from app.services.airlock import check_download_gate
from tests.conftest import KISUMU_RAW_CSV, prepare_dataset

TODAY = datetime.now(timezone.utc).date()  # the server checks expiry in UTC


def _ready_request(client, tokens) -> tuple[str, str, str]:
    up = client.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Expiry Study"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    ds_id = up.json()["dataset_id"]
    prepare_dataset(client, tokens["coordinator"], ds_id)
    assert client.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={}).status_code == 200
    proj_id = client.post("/api/v1/projects", headers=tokens["researcher"], json={"title": "Expiry Project"}).json()[
        "project_id"
    ]
    dar = client.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={"project_id": proj_id, "dataset_id": ds_id, "purpose": "Expiry check", "benefit": "QA",
              "download_requested": True},
    )
    assert dar.status_code == 201
    return dar.json()["request_id"], proj_id, ds_id


def _expire(test_env, request_id: str) -> None:
    """Simulate time passing: move approved_until to yesterday."""
    db = test_env["session_factory"]()
    try:
        db.get(AccessRequest, request_id).approved_until = TODAY - timedelta(days=1)
        db.commit()
    finally:
        db.close()


def test_expiry_validation(test_env, tokens):
    c = test_env["client"]
    req_id, _proj, _ds = _ready_request(c, tokens)
    review = f"/api/v1/access-requests/{req_id}/review"
    past = (TODAY - timedelta(days=1)).isoformat()

    in_past = c.post(review, headers=tokens["custodian"], json={"decision": "approve", "approved_until": past})
    assert in_past.status_code == 422
    with_deny = c.post(
        review,
        headers=tokens["custodian"],
        json={"decision": "deny", "reason": "Not needed", "approved_until": TODAY.isoformat()},
    )
    assert with_deny.status_code == 422
    assert c.get(f"/api/v1/access-requests/{req_id}", headers=tokens["custodian"]).json()["status"] != "Denied"


def test_access_works_until_expiry_then_stops(test_env, tokens):
    c = test_env["client"]
    req_id, proj_id, ds_id = _ready_request(c, tokens)
    until = (TODAY + timedelta(days=30)).isoformat()
    approved = c.post(
        f"/api/v1/access-requests/{req_id}/review",
        headers=tokens["custodian"],
        json={"decision": "approve", "download_allowed": True, "approved_until": until},
    )
    assert approved.status_code == 200
    body = approved.json()["access_request"]
    assert body["approved_until"] == until and body["access_expired"] is False

    base = f"/api/v1/projects/{proj_id}"
    explore_body = {"dataset_id": ds_id, "selected_columns": ["age"]}
    assert c.post(f"{base}/views", headers=tokens["researcher"], json=explore_body).status_code == 201
    assert c.get(f"{base}/datasets/{ds_id}/download", headers=tokens["researcher"]).status_code == 200

    _expire(test_env, req_id)

    detail = c.get(f"/api/v1/access-requests/{req_id}", headers=tokens["researcher"]).json()
    assert detail["status"] == "Approved" and detail["access_expired"] is True
    assert c.post(f"{base}/views", headers=tokens["researcher"], json=explore_body).status_code == 403
    assert c.get(f"{base}/datasets/{ds_id}/dictionary", headers=tokens["researcher"]).status_code == 403
    denied = c.get(f"{base}/datasets/{ds_id}/download", headers=tokens["researcher"])
    assert denied.status_code == 403
    db = test_env["session_factory"]()
    try:
        assert db.query(AuditRecord).filter_by(resource_id=ds_id, action="download_denied").count() >= 1
    finally:
        db.close()

    # The researcher can ask again once access has expired
    again = c.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={"project_id": proj_id, "dataset_id": ds_id, "purpose": "Continue analysis", "benefit": "QA"},
    )
    assert again.status_code == 201


def test_no_expiry_by_default_and_open_request_still_blocks(test_env, tokens):
    c = test_env["client"]
    req_id, proj_id, ds_id = _ready_request(c, tokens)
    ok = c.post(f"/api/v1/access-requests/{req_id}/review", headers=tokens["custodian"], json={"decision": "approve"})
    assert ok.status_code == 200
    body = ok.json()["access_request"]
    assert body["approved_until"] is None and body["access_expired"] is False

    # An unexpired approval still blocks a duplicate request
    dup = c.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={"project_id": proj_id, "dataset_id": ds_id, "purpose": "Duplicate", "benefit": "QA"},
    )
    assert dup.status_code == 409


def test_download_gate_unit_respects_expiry():
    yesterday = TODAY - timedelta(days=1)
    approved = dict(status=AccessRequestStatus.APPROVED.value, download_allowed=True)
    assert check_download_gate(AccessRequest(**approved, approved_until=TODAY))
    assert check_download_gate(AccessRequest(**approved, approved_until=None))
    assert not check_download_gate(AccessRequest(**approved, approved_until=yesterday))


def test_alembic_0005_upgrade_and_downgrade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from app.core.config import get_settings

    backend_dir = Path(__file__).resolve().parent.parent
    db_file = tmp_path / "alembic_0005.db"
    monkeypatch.setenv("TRE_DATABASE_URL", f"sqlite:///{db_file}")
    get_settings.cache_clear()
    try:
        cfg = Config(str(backend_dir / "alembic.ini"))
        cfg.set_main_option("script_location", str(backend_dir / "alembic"))
        command.upgrade(cfg, "head")
        eng = create_engine(f"sqlite:///{db_file}")
        assert "approved_until" in {col["name"] for col in inspect(eng).get_columns("access_requests")}
        eng.dispose()
        command.downgrade(cfg, "0004_dar_download_requested")
        eng2 = create_engine(f"sqlite:///{db_file}")
        assert "approved_until" not in {col["name"] for col in inspect(eng2).get_columns("access_requests")}
        eng2.dispose()
        command.upgrade(cfg, "head")
    finally:
        get_settings.cache_clear()
