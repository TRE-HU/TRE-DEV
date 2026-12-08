"""DAR details for the custodian (PP-4 / UC-6 / UC-7): download_requested is saved, titles are listed, one request can be fetched."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from tests.conftest import KISUMU_RAW_CSV


def _submit_request(client, tokens, *, download_requested: bool) -> tuple[str, str, str]:
    up = client.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Kisumu Baseline 2025"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    ds_id = up.json()["dataset_id"]
    proj = client.post("/api/v1/projects", headers=tokens["researcher"], json={"title": "PHQ-9 and ART adherence"})
    proj_id = proj.json()["project_id"]
    dar = client.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={
            "project_id": proj_id,
            "dataset_id": ds_id,
            "purpose": "Compare PHQ-9 scores by ART adherence",
            "benefit": "Target mental health support at Kisumu clinics",
            "download_requested": download_requested,
        },
    )
    assert dar.status_code == 201
    return dar.json()["request_id"], proj_id, ds_id


def test_download_requested_is_saved_and_titles_are_listed(test_env, tokens):
    c = test_env["client"]
    req_id, proj_id, ds_id = _submit_request(c, tokens, download_requested=True)

    queue = c.get("/api/v1/access-requests/queue", headers=tokens["custodian"])
    assert queue.status_code == 200
    item = next(r for r in queue.json() if r["request_id"] == req_id)
    assert item["download_requested"] is True
    assert item["download_allowed"] is False  # the request alone grants nothing
    assert item["project_title"] == "PHQ-9 and ART adherence"
    assert item["dataset_title"] == "Kisumu Baseline 2025"
    assert item["project_id"] == proj_id and item["dataset_id"] == ds_id

    listed = c.get(f"/api/v1/access-requests?project_id={proj_id}", headers=tokens["researcher"])
    assert listed.status_code == 200
    assert listed.json()[0]["project_title"] == "PHQ-9 and ART adherence"


def test_download_requested_defaults_to_false(test_env, tokens):
    c = test_env["client"]
    req_id, _proj_id, _ds_id = _submit_request(c, tokens, download_requested=False)
    one = c.get(f"/api/v1/access-requests/{req_id}", headers=tokens["custodian"])
    assert one.status_code == 200
    assert one.json()["download_requested"] is False


def test_get_one_access_request_respects_project_membership(test_env, tokens):
    c = test_env["client"]
    req_id, _proj_id, _ds_id = _submit_request(c, tokens, download_requested=True)
    url = f"/api/v1/access-requests/{req_id}"

    for role in ("custodian", "admin", "researcher"):
        resp = c.get(url, headers=tokens[role])
        assert resp.status_code == 200, role
        assert resp.json()["request_id"] == req_id
        assert resp.json()["dataset_title"] == "Kisumu Baseline 2025"

    # A researcher outside the project cannot read it (IDOR)
    assert c.get(url, headers=tokens["researcher_b"]).status_code == 403
    assert c.get("/api/v1/access-requests/does-not-exist", headers=tokens["custodian"]).status_code == 404
    # The queue route is not shadowed by the new /{request_id} route
    assert c.get("/api/v1/access-requests/queue", headers=tokens["custodian"]).status_code == 200


def test_alembic_0004_upgrade_and_downgrade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from app.core.config import get_settings

    backend_dir = Path(__file__).resolve().parent.parent
    db_file = tmp_path / "alembic_0004.db"
    monkeypatch.setenv("TRE_DATABASE_URL", f"sqlite:///{db_file}")
    get_settings.cache_clear()
    try:
        cfg = Config(str(backend_dir / "alembic.ini"))
        cfg.set_main_option("script_location", str(backend_dir / "alembic"))

        command.upgrade(cfg, "head")
        eng = create_engine(f"sqlite:///{db_file}")
        assert "download_requested" in {col["name"] for col in inspect(eng).get_columns("access_requests")}
        eng.dispose()

        command.downgrade(cfg, "0003_answer_translations")
        eng2 = create_engine(f"sqlite:///{db_file}")
        assert "download_requested" not in {col["name"] for col in inspect(eng2).get_columns("access_requests")}
        eng2.dispose()

        command.upgrade(cfg, "head")
    finally:
        monkeypatch.delenv("TRE_DATABASE_URL", raising=False)
        get_settings.cache_clear()
