"""Small QA follow-ups: test isolation (D05) and the upload OpenAPI contract (D04)."""

from __future__ import annotations

from pathlib import Path


def test_d05_default_engine_never_uses_developer_state():
    """A TestClient started without the test_env fixture must not touch ./tre_local.db or ./.tre_vault."""
    from app.core import database
    from app.core.config import get_settings

    settings = get_settings()
    assert "tre_local.db" not in settings.database_url
    assert Path(settings.local_storage_dir).name != ".tre_vault"
    assert "tre_local.db" not in str(database._engine.url)


def test_d04_upload_openapi_documents_409_and_413(test_env):
    schema = test_env["client"].app.openapi()
    for path in ("/api/v1/datasets/upload", "/api/v1/airlock/inbound/upload"):
        responses = schema["paths"][path]["post"]["responses"]
        assert "201" in responses
        assert "409" in responses and "Idempotency-Key" in responses["409"]["description"]
        assert "413" in responses
