"""Access scope (PP-4 / UC-7 to UC-10): custodians cannot open project data; approving custodians hear about new members."""

from __future__ import annotations

import json

from app.models.entities import AuditRecord
from tests.test_sprint3_analysis_airlock import _setup_ready_approved_workspace

EVENT = "member_added_to_approved_project"


def _custodian_notifications(client, tokens) -> list[dict]:
    resp = client.get("/api/v1/auth/notifications", headers=tokens["custodian"])
    assert resp.status_code == 200
    return [n for n in resp.json() if n["event_type"] == EVENT]


def _member_audit_rows(test_env, proj_id: str) -> list[AuditRecord]:
    db = test_env["session_factory"]()
    try:
        return db.query(AuditRecord).filter_by(resource_id=proj_id, action=EVENT).all()
    finally:
        db.close()


def test_custodian_cannot_explore_chart_or_download(test_env, tokens):
    c = test_env["client"]
    ds_id, proj_id, _req_id, _ = _setup_ready_approved_workspace(c, tokens, download_allowed=True)
    base = f"/api/v1/projects/{proj_id}"

    view = c.post(f"{base}/views", headers=tokens["researcher"], json={"dataset_id": ds_id, "selected_columns": ["age"]})
    assert view.status_code == 201, view.text
    view_id = view.json()["view_id"]
    chart_body = {"chart_type": "bar", "x_field": "age", "aggregation": "count"}

    custodian = tokens["custodian"]
    assert c.post(f"{base}/views", headers=custodian, json={"dataset_id": ds_id, "selected_columns": ["age"]}).status_code == 403
    assert c.get(f"{base}/views", headers=custodian).status_code == 403
    assert c.get(f"{base}/views/{view_id}/rows", headers=custodian).status_code == 403
    assert c.post(f"{base}/views/{view_id}/charts", headers=custodian, json=chart_body).status_code == 403
    assert c.get(f"{base}/views/{view_id}/charts", headers=custodian).status_code == 403
    denied = c.get(f"{base}/datasets/{ds_id}/download", headers=custodian)
    assert denied.status_code == 403
    assert "custodian" in denied.json()["error"]["message"].lower()

    # They keep metadata: the project, the safe dictionary and the request queue
    assert c.get(base, headers=custodian).status_code == 200
    assert c.get(f"{base}/datasets/{ds_id}/dictionary", headers=custodian).status_code == 200
    assert c.get("/api/v1/access-requests/queue", headers=custodian).status_code == 200

    # The approved researcher is unaffected
    assert c.get(f"{base}/views/{view_id}/rows", headers=tokens["researcher"]).status_code == 200
    assert c.get(f"{base}/datasets/{ds_id}/download", headers=tokens["researcher"]).status_code == 200


def test_custodian_added_as_member_still_cannot_open_data(test_env, tokens):
    c = test_env["client"]
    ds_id, proj_id, _req_id, _ = _setup_ready_approved_workspace(c, tokens)
    added = c.post(
        f"/api/v1/projects/{proj_id}/members",
        headers=tokens["researcher"],
        json={"user_id": "user-okoro", "workspace_role": "standard_user"},
    )
    assert added.status_code == 201
    explore = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["custodian"],
        json={"dataset_id": ds_id, "selected_columns": ["age"]},
    )
    assert explore.status_code == 403


def test_new_member_on_approved_project_notifies_approving_custodian(test_env, tokens):
    c = test_env["client"]
    ds_id, proj_id, req_id, _ = _setup_ready_approved_workspace(c, tokens)
    assert _custodian_notifications(c, tokens) == []

    added = c.post(
        f"/api/v1/projects/{proj_id}/members",
        headers=tokens["researcher"],
        json={"user_id": "user-researcher-b", "workspace_role": "standard_user"},
    )
    assert added.status_code == 201

    notes = _custodian_notifications(c, tokens)
    assert len(notes) == 1
    assert "Kang Workspace" in notes[0]["message"]

    rows = _member_audit_rows(test_env, proj_id)
    assert len(rows) == 1
    details = json.loads(rows[0].details_json)
    assert details["member_user_id"] == "user-researcher-b"
    assert details["dataset_ids"] == [ds_id]
    assert details["approved_request_ids"] == [req_id]
    assert details["notified_user_ids"] == ["user-okoro"]

    # A role change between roles that already have data access is not a new joiner
    c.post(
        f"/api/v1/projects/{proj_id}/members",
        headers=tokens["researcher"],
        json={"user_id": "user-researcher-b", "workspace_role": "manager"},
    )
    assert len(_custodian_notifications(c, tokens)) == 1


def test_contributor_is_not_reported_until_promoted(test_env, tokens):
    c = test_env["client"]
    _ds_id, proj_id, _req_id, _ = _setup_ready_approved_workspace(c, tokens)
    members = f"/api/v1/projects/{proj_id}/members"

    # Contributors cannot open data, so adding one is not reported
    c.post(members, headers=tokens["researcher"], json={"user_id": "user-researcher-b", "workspace_role": "contributor"})
    assert _custodian_notifications(c, tokens) == []

    # Promoting them gives data access, so it is reported
    c.post(members, headers=tokens["researcher"], json={"user_id": "user-researcher-b", "workspace_role": "standard_user"})
    assert len(_custodian_notifications(c, tokens)) == 1
    assert len(_member_audit_rows(test_env, proj_id)) == 1


def test_no_notification_for_project_without_approved_requests(test_env, tokens):
    c = test_env["client"]
    proj = c.post("/api/v1/projects", headers=tokens["researcher"], json={"title": "No Approvals Yet"})
    proj_id = proj.json()["project_id"]
    added = c.post(
        f"/api/v1/projects/{proj_id}/members",
        headers=tokens["researcher"],
        json={"user_id": "user-researcher-b", "workspace_role": "standard_user"},
    )
    assert added.status_code == 201
    assert _custodian_notifications(c, tokens) == []
    assert _member_audit_rows(test_env, proj_id) == []
