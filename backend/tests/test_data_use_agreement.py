"""Data-use agreement: researchers accept the terms once per project, dataset and terms version.

Switched off by default (TRE_REQUIRE_DATA_USE_AGREEMENT=false). Acceptance is kept as an audit record.
"""

from __future__ import annotations

import json

from app.models.entities import AuditRecord
from tests.conftest import KISUMU_RAW_CSV, prepare_dataset


def _approved_workspace(client, tokens) -> tuple[str, str]:
    up = client.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "DUA Study"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    ds_id = up.json()["dataset_id"]
    prepare_dataset(client, tokens["coordinator"], ds_id)
    assert client.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={}).status_code == 200
    proj_id = client.post("/api/v1/projects", headers=tokens["researcher"], json={"title": "DUA Project"}).json()[
        "project_id"
    ]
    dar = client.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={"project_id": proj_id, "dataset_id": ds_id, "purpose": "DUA check", "benefit": "QA",
              "download_requested": True},
    )
    assert dar.status_code == 201
    approved = client.post(
        f"/api/v1/access-requests/{dar.json()['request_id']}/review",
        headers=tokens["custodian"],
        json={"decision": "approve", "download_allowed": True},
    )
    assert approved.status_code == 200
    return proj_id, ds_id


def _dua_url(proj_id: str, ds_id: str) -> str:
    return f"/api/v1/projects/{proj_id}/datasets/{ds_id}/data-use-agreement"


def test_flag_off_changes_nothing(test_env, tokens):
    c = test_env["client"]
    proj_id, ds_id = _approved_workspace(c, tokens)
    status = c.get(_dua_url(proj_id, ds_id), headers=tokens["researcher"])
    assert status.status_code == 200
    body = status.json()
    assert body["required"] is False and body["accepted"] is False and body["accepted_at"] is None
    assert body["terms_version"] == test_env["settings"].data_use_terms_version and "re-identify" in body["terms"]

    base = f"/api/v1/projects/{proj_id}"
    assert c.post(f"{base}/views", headers=tokens["researcher"], json={"dataset_id": ds_id, "selected_columns": ["age"]}).status_code == 201
    assert c.get(f"{base}/datasets/{ds_id}/download", headers=tokens["researcher"]).status_code == 200


def test_flag_on_blocks_until_accepted(test_env, tokens):
    c = test_env["client"]
    settings = test_env["settings"]
    proj_id, ds_id = _approved_workspace(c, tokens)
    base = f"/api/v1/projects/{proj_id}"
    r = tokens["researcher"]

    # A view, a chart's view and an approved export made before the agreement was switched on
    view = c.post(f"{base}/views", headers=r, json={"dataset_id": ds_id, "selected_columns": ["age"]})
    view_id = view.json()["view_id"]
    export = c.post(f"{base}/airlock/exports", headers=r,
                    json={"dataset_id": ds_id, "justification": "Before DUA", "export_format": "csv"})
    export_id = export.json()["export_id"]
    assert c.post(f"/api/v1/airlock/exports/{export_id}/review", headers=tokens["custodian"],
                  json={"decision": "approve", "reason": "Cleared"}).status_code == 200

    settings.require_data_use_agreement = True

    assert c.post(f"{base}/views", headers=r, json={"dataset_id": ds_id, "selected_columns": ["age"]}).status_code == 403
    assert c.get(f"{base}/views/{view_id}/rows", headers=r).status_code == 403
    assert c.post(f"{base}/views/{view_id}/charts", headers=r,
                  json={"chart_type": "bar", "x_field": "age"}).status_code == 403
    assert c.get(f"{base}/datasets/{ds_id}/download", headers=r).status_code == 403
    assert c.post(f"{base}/airlock/exports", headers=r,
                  json={"dataset_id": ds_id, "justification": "Blocked", "export_format": "csv"}).status_code == 403
    assert c.get(f"/api/v1/airlock/exports/{export_id}/download", headers=r).status_code == 403

    db = test_env["session_factory"]()
    try:
        denied = db.query(AuditRecord).filter(AuditRecord.action == "download_denied").all()
        assert any(json.loads(a.details_json)["reason"] == "Data-use terms not accepted" for a in denied)
    finally:
        db.close()

    # Wrong version -> 409; current version -> accepted
    stale = c.post(_dua_url(proj_id, ds_id), headers=r, json={"terms_version": "2020-01"})
    assert stale.status_code == 409
    ok = c.post(_dua_url(proj_id, ds_id), headers=r, json={"terms_version": settings.data_use_terms_version})
    assert ok.status_code == 200
    assert ok.json()["required"] is True and ok.json()["accepted"] is True and ok.json()["accepted_at"]
    # Accepting again changes nothing
    assert c.post(_dua_url(proj_id, ds_id), headers=r, json={"terms_version": settings.data_use_terms_version}).status_code == 200

    assert c.post(f"{base}/views", headers=r, json={"dataset_id": ds_id, "selected_columns": ["age"]}).status_code == 201
    assert c.get(f"{base}/views/{view_id}/rows", headers=r).status_code == 200
    assert c.post(f"{base}/views/{view_id}/charts", headers=r,
                  json={"chart_type": "bar", "x_field": "age"}).status_code == 201
    assert c.get(f"{base}/datasets/{ds_id}/download", headers=r).status_code == 200
    assert c.post(f"{base}/airlock/exports", headers=r,
                  json={"dataset_id": ds_id, "justification": "After DUA", "export_format": "csv"}).status_code == 201
    assert c.get(f"/api/v1/airlock/exports/{export_id}/download", headers=r).status_code == 200

    db = test_env["session_factory"]()
    try:
        accepted = db.query(AuditRecord).filter(AuditRecord.action == "data_use_accepted").all()
        assert len(accepted) == 1
        assert json.loads(accepted[0].details_json) == {
            "project_id": proj_id,
            "terms_version": settings.data_use_terms_version,
        }
    finally:
        db.close()

    # New terms version -> must accept again
    settings.data_use_terms_version = "2027-01"
    assert c.get(_dua_url(proj_id, ds_id), headers=r).json()["accepted"] is False
    assert c.post(f"{base}/views", headers=r, json={"dataset_id": ds_id, "selected_columns": ["age"]}).status_code == 403


def test_who_can_accept(test_env, tokens):
    c = test_env["client"]
    test_env["settings"].require_data_use_agreement = True
    proj_id, ds_id = _approved_workspace(c, tokens)
    version = {"terms_version": test_env["settings"].data_use_terms_version}

    # Custodians and non-members have no data access, so they cannot see or accept the terms
    assert c.get(_dua_url(proj_id, ds_id), headers=tokens["custodian"]).status_code == 403
    assert c.post(_dua_url(proj_id, ds_id), headers=tokens["custodian"], json=version).status_code == 403
    assert c.post(_dua_url(proj_id, ds_id), headers=tokens["researcher_b"], json=version).status_code == 403

    # A dataset the project is not approved for cannot be accepted
    other = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Unapproved"},
        files={"file": ("raw2.csv", KISUMU_RAW_CSV, "text/csv")},
    ).json()["dataset_id"]
    assert c.post(_dua_url(proj_id, other), headers=tokens["researcher"], json=version).status_code == 403
