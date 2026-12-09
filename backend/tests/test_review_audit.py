"""S2-SEC-03 (A09:2025): a rejected unauthorized review is still audited with actor, target, decision and timestamp."""

from __future__ import annotations

import json

from app.models.entities import AuditRecord
from tests.conftest import KISUMU_RAW_CSV


def _submitted_request(client, tokens) -> str:
    up = client.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Review Audit Study"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    proj = client.post("/api/v1/projects", headers=tokens["researcher"], json={"title": "Review Audit Project"})
    dar = client.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={
            "project_id": proj.json()["project_id"],
            "dataset_id": up.json()["dataset_id"],
            "purpose": "Synthetic audit check",
            "benefit": "QA",
        },
    )
    assert dar.status_code == 201
    return dar.json()["request_id"]


def _rows(test_env, request_id: str, action: str) -> list[AuditRecord]:
    db = test_env["session_factory"]()
    try:
        return db.query(AuditRecord).filter_by(resource_id=request_id, action=action).all()
    finally:
        db.close()


def test_s2_sec_03_rejected_unauthorized_review_is_audited(test_env, tokens):
    c = test_env["client"]
    request_id = _submitted_request(c, tokens)
    path = f"/api/v1/access-requests/{request_id}"
    before = c.get(path, headers=tokens["researcher"]).json()

    attempts = [
        ("researcher", "/review", {"decision": "approve"}, "user-kang", "approve"),
        ("coordinator", "/review", {"decision": "deny", "reason": "Not mine to decide"}, "user-kamau", "deny"),
        ("researcher_b", "/start-review", None, "user-researcher-b", "start_review"),
    ]
    for role, suffix, body, _actor, _attempted in attempts:
        resp = c.post(path + suffix, headers=tokens[role], json=body) if body else c.post(path + suffix, headers=tokens[role])
        assert resp.status_code == 403, role

    rows = {row.actor_id: row for row in _rows(test_env, request_id, "access_review_rejected")}
    assert len(rows) == len(attempts)
    for _role, _suffix, _body, actor, attempted in attempts:
        row = rows[actor]
        assert row.resource_type == "access_request" and row.resource_id == request_id
        assert row.outcome == "denied"
        assert row.at is not None
        assert json.loads(row.details_json)["attempted"] == attempted

    # The request itself is untouched and no decision was recorded
    assert c.get(path, headers=tokens["researcher"]).json() == before
    for action in ("access_approved", "access_denied", "access_revoked", "access_review_started"):
        assert _rows(test_env, request_id, action) == []

    # An authorized review writes its normal decision audit and no rejection row
    ok = c.post(path + "/review", headers=tokens["custodian"], json={"decision": "approve"})
    assert ok.status_code == 200
    approved = _rows(test_env, request_id, "access_approved")
    assert len(approved) == 1 and approved[0].actor_id == "user-okoro"
    assert len(_rows(test_env, request_id, "access_review_rejected")) == len(attempts)
