"""Tests for same-origin React SPA serving, immutable asset caching, CSP, and API 404 isolation."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def _make_dist(tmp_path: Path) -> Path:
    dist = tmp_path / "dist"
    assets = dist / "assets"
    assets.mkdir(parents=True)
    (dist / "index.html").write_text(
        "<!doctype html><html><head><title>Global Health TRE</title></head><body><div id='root'></div></body></html>",
        encoding="utf-8",
    )
    (dist / "tre-mark.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'></svg>", encoding="utf-8")
    (assets / "index-abc123.js").write_text("console.log('tre');", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("do-not-expose", encoding="utf-8")
    return dist


def test_spa_serving_and_api_isolation(tmp_path: Path):
    dist = _make_dist(tmp_path)
    cfg = Settings(
        environment="dev",
        database_url=f"sqlite:///{tmp_path / 'spa.db'}",
        storage_backend="local",
        local_storage_dir=str(tmp_path / "vault"),
        frontend_dist_dir=str(dist),
        git_sha="spa-test-sha",
    )
    app = create_app(cfg, seed_on_startup=False)
    with TestClient(app) as client:
        # Root and deep client routes serve index.html with no-cache and strict CSP
        root_resp = client.get("/")
        assert root_resp.status_code == 200
        assert "text/html" in root_resp.headers["content-type"]
        assert "Global Health TRE" in root_resp.text
        assert root_resp.headers["cache-control"] == "no-cache"
        assert root_resp.cookies.get("tre_csrf")
        assert "default-src 'self'" in root_resp.headers["content-security-policy"]
        assert "frame-ancestors 'none'" in root_resp.headers["content-security-policy"]

        deep_resp = client.get("/projects/proj-123/datasets/ds-456")
        assert deep_resp.status_code == 200
        assert "Global Health TRE" in deep_resp.text
        assert deep_resp.headers["cache-control"] == "no-cache"

        # Content-hashed Vite assets are cached immutably
        asset_resp = client.get("/assets/index-abc123.js")
        assert asset_resp.status_code == 200
        assert "immutable" in asset_resp.headers["cache-control"]
        assert "max-age=31536000" in asset_resp.headers["cache-control"]

        # Non-asset static files in dist/ are served with no-cache
        icon_resp = client.get("/tre-mark.svg")
        assert icon_resp.status_code == 200
        assert "<svg" in icon_resp.text
        assert icon_resp.headers["cache-control"] == "no-cache"

        # Path traversal outside dist/ must never read sibling files
        trav_resp = client.get("/%2e%2e/secret.txt")
        assert trav_resp.status_code == 200
        assert "do-not-expose" not in trav_resp.text
        assert "Global Health TRE" in trav_resp.text

        # Missing /api/* routes MUST return JSON 404, NEVER index.html 200
        api_404 = client.get("/api/v1/does-not-exist")
        assert api_404.status_code == 404
        assert api_404.json()["error"]["code"] == "not_found"

        api_root_404 = client.get("/api")
        assert api_root_404.status_code == 404
        assert api_root_404.json()["error"]["code"] == "not_found"

        # Real API & health routes remain reachable and never shadowed by SPA fallback
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["git_sha"] == "spa-test-sha"

        info = client.get("/api/info")
        assert info.status_code == 200
        assert info.json()["git_sha"] == "spa-test-sha"

        me = client.get("/api/v1/auth/me")
        assert me.status_code == 401

        # /api/docs omits strict SPA CSP so Swagger UI CDN assets remain usable in non-prod
        docs = client.get("/api/docs")
        assert docs.status_code == 200
        assert "content-security-policy" not in docs.headers


def test_default_api_only_mode_keeps_json_root_banner(tmp_path: Path):
    cfg = Settings(
        environment="dev",
        database_url=f"sqlite:///{tmp_path / 'api_only.db'}",
        storage_backend="local",
        local_storage_dir=str(tmp_path / "vault"),
        frontend_dist_dir="",
        git_sha="api-only-sha",
    )
    app = create_app(cfg, seed_on_startup=False)
    with TestClient(app) as client:
        root = client.get("/")
        assert root.status_code == 200
        assert root.json()["git_sha"] == "api-only-sha"
        assert root.json()["health"] == "/health"

        info = client.get("/api/info")
        assert info.status_code == 200
        assert info.json() == root.json()


def test_missing_frontend_dist_dir_falls_back_cleanly_to_api_mode(tmp_path: Path):
    cfg = Settings(
        environment="dev",
        database_url=f"sqlite:///{tmp_path / 'missing_dist.db'}",
        storage_backend="local",
        local_storage_dir=str(tmp_path / "vault"),
        frontend_dist_dir=str(tmp_path / "does-not-exist"),
    )
    app = create_app(cfg, seed_on_startup=False)
    with TestClient(app) as client:
        root = client.get("/")
        assert root.status_code == 200
        assert root.json()["health"] == "/health"
