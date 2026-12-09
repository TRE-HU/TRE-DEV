"""UC-10: custodians preview what a pending outbound airlock export would release before deciding."""

from __future__ import annotations

import json

from app.core.security import AuthenticatedPrincipal
from app.models.entities import AuditRecord, Dataset, User, UserRole
from app.services.airlock import OutboundAirlockService
from tests.test_sprint3_analysis_airlock import _setup_ready_approved_workspace


def _request_export(client, tokens, proj_id: str, ds_id: str, view_id: str | None = None) -> str:
    body = {"dataset_id": ds_id, "justification": "Summary for report", "export_format": "csv"}
    if view_id:
        body["view_id"] = view_id
    resp = client.post(f"/api/v1/projects/{proj_id}/airlock/exports", headers=tokens["researcher"], json=body)
    assert resp.status_code == 201, resp.text
    return resp.json()["export_id"]


def test_custodian_previews_whole_dataset_export(test_env, tokens):
    c = test_env["client"]
    ds_id, proj_id, _req, _ = _setup_ready_approved_workspace(c, tokens)
    export_id = _request_export(c, tokens, proj_id, ds_id)

    resp = c.get(f"/api/v1/airlock/exports/{export_id}/preview", headers=tokens["custodian"])
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["export_id"] == export_id and body["view_id"] is None
    assert body["total_rows"] == 5 and body["rows_shown"] == 5 and len(body["rows"]) == 5
    assert body["below_min_cohort"] is False
    # The preview comes from the de-identified analysis copy: identifier columns are gone
    assert "age" in body["columns"]
    assert "participant_name" not in body["columns"] and "phone_number" not in body["columns"]
    assert set(body["rows"][0]) == set(body["columns"])

    db = test_env["session_factory"]()
    try:
        audit = db.query(AuditRecord).filter(AuditRecord.action == "airlock_export_previewed").one()
        assert audit.resource_id == export_id
        assert json.loads(audit.details_json)["rows_shown"] == 5
    finally:
        db.close()


def test_preview_of_view_export_limits_and_cohort_flag(test_env, tokens):
    c = test_env["client"]
    ds_id, proj_id, _req, _ = _setup_ready_approved_workspace(c, tokens)
    view = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={"dataset_id": ds_id, "selected_columns": ["age", "sex"]},
    )
    assert view.status_code == 201
    export_id = _request_export(c, tokens, proj_id, ds_id, view_id=view.json()["view_id"])

    db = test_env["session_factory"]()
    try:
        db.get(Dataset, ds_id).min_cohort_size = 10
        db.commit()
    finally:
        db.close()

    body = c.get(f"/api/v1/airlock/exports/{export_id}/preview", headers=tokens["admin"]).json()
    assert body["columns"] == ["age", "sex"]
    assert all(set(r) == {"age", "sex"} for r in body["rows"])
    assert body["total_rows"] == 5 and body["min_cohort_size"] == 10 and body["below_min_cohort"] is True

    # The service caps the rows it returns
    db = test_env["session_factory"]()
    try:
        admin = db.query(User).filter(User.role == UserRole.ADMIN.value).first()
        principal = AuthenticatedPrincipal(admin.user_id, admin.email, "Admin", UserRole.ADMIN)
        capped = OutboundAirlockService(storage=test_env["storage"]).preview_outbound_export(
            db, principal, export_id, limit=2
        )
        assert capped["rows_shown"] == 2 and capped["total_rows"] == 5
    finally:
        db.close()


def test_preview_rules(test_env, tokens):
    c = test_env["client"]
    ds_id, proj_id, _req, _ = _setup_ready_approved_workspace(c, tokens)
    export_id = _request_export(c, tokens, proj_id, ds_id)
    url = f"/api/v1/airlock/exports/{export_id}/preview"

    # Only custodians and admins
    assert c.get(url, headers=tokens["researcher"]).status_code == 403
    assert c.get(url, headers=tokens["coordinator"]).status_code == 403
    assert c.get("/api/v1/airlock/exports/missing/preview", headers=tokens["custodian"]).status_code == 404

    # Only while pending
    assert c.post(
        f"/api/v1/airlock/exports/{export_id}/review",
        headers=tokens["custodian"],
        json={"decision": "approve", "reason": "Cleared"},
    ).status_code == 200
    assert c.get(url, headers=tokens["custodian"]).status_code == 409
