"""Identifier mark changes (PP-5 / UC-4 / UC-10): unmark needs a reason; a change after AnalysisReady forces a re-process."""

from __future__ import annotations

import json

from app.models.entities import AuditRecord
from tests.conftest import KISUMU_DICTIONARY_CSV, KISUMU_RAW_CSV, prepare_dataset
from tests.test_sprint3_analysis_airlock import _setup_ready_approved_workspace


def _upload_checked(client, tokens, title: str = "Identifier Marks Study") -> str:
    up = client.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": title},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    assert up.status_code == 201
    return up.json()["dataset_id"]


def _dataset(client, tokens, ds_id: str) -> dict:
    resp = client.get(f"/api/v1/datasets/{ds_id}", headers=tokens["coordinator"])
    assert resp.status_code == 200
    return resp.json()


def _audit_rows(test_env, ds_id: str, action: str) -> list[AuditRecord]:
    db = test_env["session_factory"]()
    try:
        return db.query(AuditRecord).filter_by(resource_id=ds_id, action=action).all()
    finally:
        db.close()


def test_unmarking_an_identifier_requires_an_audited_reason(test_env, tokens):
    c = test_env["client"]
    ds_id = _upload_checked(c, tokens)
    url = f"/api/v1/datasets/{ds_id}/dictionary/participant_name"

    # Auto-detected at upload
    fields = {f["field_name"]: f for f in _dataset(c, tokens, ds_id)["fields"]}
    assert fields["participant_name"]["is_identifier"] is True

    no_reason = c.patch(url, headers=tokens["coordinator"], json={"is_identifier": False})
    assert no_reason.status_code == 422
    short_reason = c.patch(url, headers=tokens["coordinator"], json={"is_identifier": False, "reason": "ok"})
    assert short_reason.status_code == 422
    fields = {f["field_name"]: f for f in _dataset(c, tokens, ds_id)["fields"]}
    assert fields["participant_name"]["is_identifier"] is True  # unchanged after refusals

    reason = "Column holds study codes, not real names (confirmed with site lead)"
    ok = c.patch(url, headers=tokens["coordinator"], json={"is_identifier": False, "reason": reason})
    assert ok.status_code == 200 and ok.json()["is_identifier"] is False

    rows = _audit_rows(test_env, ds_id, "identifier_unmarked")
    assert len(rows) == 1
    assert json.loads(rows[0].details_json)["reason"] == reason

    # Marking needs no reason
    remark = c.patch(url, headers=tokens["coordinator"], json={"is_identifier": True})
    assert remark.status_code == 200 and remark.json()["is_identifier"] is True
    assert len(_audit_rows(test_env, ds_id, "identifier_marked")) == 1


def test_marking_after_analysis_ready_forces_reprocess_and_blocks_access(test_env, tokens):
    c = test_env["client"]
    ds_id, proj_id, _req_id, ready = _setup_ready_approved_workspace(c, tokens, download_allowed=True)
    old_object_id = ready["analysis_object_id"]
    download_url = f"/api/v1/projects/{proj_id}/datasets/{ds_id}/download"
    assert c.get(download_url, headers=tokens["researcher"]).status_code == 200

    # A label change does not withdraw the analysis copy
    label = c.patch(
        f"/api/v1/datasets/{ds_id}/dictionary/cd4_count",
        headers=tokens["coordinator"],
        json={"label": "CD4 count (cells/mm3)"},
    )
    assert label.status_code == 200
    assert _dataset(c, tokens, ds_id)["status"] == "AnalysisReady"

    # Marking a new identifier after processing withdraws the analysis copy
    mark = c.patch(
        f"/api/v1/datasets/{ds_id}/dictionary/cd4_count",
        headers=tokens["coordinator"],
        json={"is_identifier": True},
    )
    assert mark.status_code == 200
    detail = _dataset(c, tokens, ds_id)
    assert detail["status"] == "Checked"
    assert not detail.get("analysis_object_id")
    assert _audit_rows(test_env, ds_id, "reprocess_required")

    # Researchers cannot download or explore the withdrawn copy
    assert c.get(download_url, headers=tokens["researcher"]).status_code == 409
    explore = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={"dataset_id": ds_id, "selected_columns": ["age"]},
    )
    assert explore.status_code == 409

    # The withdrawal also clears "prepared", so the coordinator prepares again, then re-processes
    assert detail["is_prepared"] is False
    reproc_unprepared = c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={})
    assert reproc_unprepared.status_code == 409
    prepare_dataset(c, tokens["coordinator"], ds_id)

    # Re-processing drops the newly marked column and restores access
    reproc = c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={})
    assert reproc.status_code == 200
    new_object_id = reproc.json()["analysis_object_id"]
    assert new_object_id and new_object_id != old_object_id
    header = test_env["storage"].get(new_object_id).decode("utf-8").splitlines()[0].split(",")
    assert "cd4_count" not in header
    downloaded = c.get(download_url, headers=tokens["researcher"])
    assert downloaded.status_code == 200
    assert "cd4_count" not in downloaded.text.splitlines()[0].split(",")


def test_dictionary_import_cannot_unmark_identifiers(test_env, tokens):
    c = test_env["client"]
    ds_id = _upload_checked(c, tokens)
    unmarking_csv = KISUMU_DICTIONARY_CSV.replace(
        b"participant_name,Participant name,Jina,string,true", b"participant_name,Participant name,Jina,string,false"
    )
    assert unmarking_csv != KISUMU_DICTIONARY_CSV
    imp = c.post(
        f"/api/v1/datasets/{ds_id}/dictionary/import",
        headers=tokens["coordinator"],
        files={"file": ("dict.csv", unmarking_csv, "text/csv")},
    )
    assert imp.status_code == 422
    assert "participant_name" in imp.json()["error"]["message"]
    fields = {f["field_name"]: f for f in _dataset(c, tokens, ds_id)["fields"]}
    assert fields["participant_name"]["is_identifier"] is True


def test_dictionary_import_marking_after_analysis_ready_forces_reprocess(test_env, tokens):
    c = test_env["client"]
    ds_id = _upload_checked(c, tokens)
    prepare_dataset(c, tokens["coordinator"], ds_id)
    assert c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={}).status_code == 200

    # Same marks as upload: no withdrawal
    same = c.post(
        f"/api/v1/datasets/{ds_id}/dictionary/import",
        headers=tokens["coordinator"],
        files={"file": ("dict.csv", KISUMU_DICTIONARY_CSV, "text/csv")},
    )
    assert same.status_code == 200
    assert _dataset(c, tokens, ds_id)["status"] == "AnalysisReady"

    # Marking patient_id as an identifier withdraws the analysis copy
    marking_csv = KISUMU_DICTIONARY_CSV.replace(
        b"patient_id,Study participant ID,PID,string,false", b"patient_id,Study participant ID,PID,string,true"
    )
    assert marking_csv != KISUMU_DICTIONARY_CSV
    mark = c.post(
        f"/api/v1/datasets/{ds_id}/dictionary/import",
        headers=tokens["coordinator"],
        files={"file": ("dict.csv", marking_csv, "text/csv")},
    )
    assert mark.status_code == 200
    detail = _dataset(c, tokens, ds_id)
    assert detail["status"] == "Checked"
    assert not detail.get("analysis_object_id")
