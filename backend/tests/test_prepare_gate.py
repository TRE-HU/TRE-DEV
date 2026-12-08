"""UC-5 Prepare gate: the coordinator prepares before processing; researchers cannot prepare."""

from __future__ import annotations

from tests.conftest import KISUMU_RAW_CSV, prepare_dataset


def _upload(client, tokens) -> str:
    up = client.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Prepare Gate Study"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    assert up.status_code == 201
    return up.json()["dataset_id"]


def test_processing_requires_prepare_first(test_env, tokens):
    c = test_env["client"]
    ds_id = _upload(c, tokens)

    blocked = c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={})
    assert blocked.status_code == 409
    assert "prepare" in blocked.json()["error"]["message"].lower()
    detail = c.get(f"/api/v1/datasets/{ds_id}", headers=tokens["coordinator"]).json()
    assert detail["status"] == "Checked" and detail["is_prepared"] is False

    prepare_dataset(c, tokens["coordinator"], ds_id)
    ok = c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={})
    assert ok.status_code == 200
    assert ok.json()["status"] == "AnalysisReady"


def test_only_owning_coordinator_or_admin_can_prepare(test_env, tokens):
    c = test_env["client"]
    ds_id = _upload(c, tokens)
    url = f"/api/v1/datasets/{ds_id}/prepare"

    # Researchers cannot prepare, with or without project access
    assert c.post(url, headers=tokens["researcher"]).status_code == 403
    assert c.post(url, headers=tokens["researcher_b"]).status_code == 403
    assert c.post(url, headers=tokens["custodian"]).status_code == 403
    detail = c.get(f"/api/v1/datasets/{ds_id}", headers=tokens["coordinator"]).json()
    assert detail["is_prepared"] is False

    # An admin can prepare on the coordinator's behalf
    prepared = c.post(url, headers=tokens["admin"])
    assert prepared.status_code == 200
    assert prepared.json()["is_prepared"] is True
