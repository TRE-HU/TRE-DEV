"""FastAPI application entrypoint — OpenAPI v3 at /api/docs (non-prod), OWASP/CSRF hardening & optional same-origin SPA."""

from __future__ import annotations

import hmac
import logging
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.api.deps import get_app_settings
from app.api.v1 import api_router
from app.core.config import DEFAULT_DEV_JWT_SECRET, Settings, get_settings
from app.core.database import SessionLocal, init_db
from app.core.exceptions import TREError
from app.services.seed import seed_demo_users

logger = logging.getLogger(__name__)

MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
CSRF_EXEMPT_PATHS = {"/api/v1/auth/login", "/api/v1/auth/dev-login"}
DOCS_PATHS = {"/api/docs", "/api/redoc", "/api/openapi.json"}

SPA_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


def _origin_of(url_value: str | None) -> str | None:
    if not url_value:
        return None
    parts = urlsplit(url_value.strip())
    if not parts.scheme or not parts.netloc:
        return None
    return f"{parts.scheme.lower()}://{parts.netloc.lower()}"


def _resolve_frontend_dist(dist_dir: str) -> Path | None:
    raw = (dist_dir or "").strip()
    if not raw:
        return None
    candidate = Path(raw).resolve()
    if candidate.is_dir() and (candidate / "index.html").is_file():
        return candidate
    return None


def _validate_production_config(cfg: Settings) -> None:
    """Fail fast on insecure defaults when running in production (OWASP A02/A05)."""
    if cfg.environment.strip().lower() not in {"prod", "production"}:
        return
    if cfg.auth_mode == "dev_stub":
        raise RuntimeError("Insecure production configuration: TRE_AUTH_MODE=dev_stub is prohibited in production")
    if cfg.jwt_secret == DEFAULT_DEV_JWT_SECRET or len(cfg.jwt_secret) < 32:
        raise RuntimeError("Insecure production configuration: TRE_JWT_SECRET must be a strong >=32-byte secret")
    if "*" in cfg.cors_origin_list:
        raise RuntimeError("Insecure production configuration: wildcard TRE_CORS_ORIGINS='*' is prohibited in production")
    if cfg.translation_api_url.strip() and not cfg.translation_api_url.strip().startswith("https://"):
        raise RuntimeError("Insecure production configuration: TRE_TRANSLATION_API_URL must use HTTPS in production")


def create_app(settings: Settings | None = None, *, seed_on_startup: bool = True) -> FastAPI:
    cfg = settings or get_settings()
    _validate_production_config(cfg)
    spa_root = _resolve_frontend_dist(cfg.frontend_dist_dir)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        init_db()
        if seed_on_startup and cfg.auth_mode == "dev_stub":
            db = SessionLocal()
            try:
                seed_demo_users(db)
            finally:
                db.close()
        yield

    docs_enabled = cfg.docs_enabled
    app = FastAPI(
        title=cfg.app_title,
        version=cfg.app_version,
        description=(
            "Global Health Trusted Research Environment (TRE) modular-monolith backend: "
            "Metadata Catalogue, Inbound/Outbound Airlocks, Data Access Request Governance, "
            "Workspace RBAC, Cohort Builder & Charts, Account Onboarding, and Append-Only Audit Ledger."
        ),
        docs_url="/api/docs" if docs_enabled else None,
        redoc_url="/api/redoc" if docs_enabled else None,
        openapi_url="/api/openapi.json" if docs_enabled else None,
        lifespan=lifespan,
    )

    origins = cfg.cors_origin_list
    allowed_origin_set = {o.lower() for o in origins}
    strict_csrf = cfg.enforce_csrf_token or cfg.environment.strip().lower() in {"prod", "production", "staging"}

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=(origins != ["*"]),
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-CSRF-Token"],
        expose_headers=["Content-Disposition", "X-TRE-Object-SHA256", "X-Audit-Receipt"],
    )

    @app.middleware("http")
    async def enforce_cookie_csrf(request: Request, call_next):
        if (
            request.method in MUTATING_METHODS
            and request.url.path not in CSRF_EXEMPT_PATHS
            and request.cookies.get("tre_session")
            and not request.headers.get("authorization")
        ):
            req_origin = _origin_of(request.headers.get("origin")) or _origin_of(request.headers.get("referer"))
            expected_origin = f"{request.url.scheme.lower()}://{request.url.netloc.lower()}"
            if req_origin is not None and req_origin != expected_origin and req_origin not in allowed_origin_set:
                return JSONResponse(
                    status_code=403,
                    content={"error": {"code": "csrf_failed", "message": "Cross-origin cookie request rejected."}},
                )

            header_token = request.headers.get("x-csrf-token")
            cookie_token = request.cookies.get(cfg.csrf_cookie_name)
            if strict_csrf or header_token is not None:
                if not header_token or not cookie_token or not hmac.compare_digest(cookie_token, header_token):
                    return JSONResponse(
                        status_code=403,
                        content={"error": {"code": "csrf_failed", "message": "Invalid or missing CSRF verification token."}},
                    )
        return await call_next(request)

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        if request.url.path.startswith("/api/v1/"):
            response.headers.setdefault("Cache-Control", "no-store")
        if cfg.environment.strip().lower() not in {"dev", "local", "test"}:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        if request.url.path not in DOCS_PATHS:
            response.headers.setdefault("Content-Security-Policy", SPA_CSP)
        return response

    @app.exception_handler(TREError)
    async def handle_tre_error(_request: Request, exc: TREError):
        payload: dict[str, object] = {"error": {"code": exc.code, "message": exc.detail}}
        if exc.field_errors:
            payload["fieldErrors"] = exc.field_errors
        return JSONResponse(
            status_code=exc.status_code,
            content=payload,
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception):
        # A10:2025 — log internally, never expose stack traces or SQL errors to clients
        logger.exception("Unhandled server exception: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_server_error",
                    "message": "An unexpected internal error occurred. Please contact support.",
                }
            },
        )

    def _service_banner() -> dict[str, str | None]:
        return {
            "service": cfg.app_title,
            "version": cfg.app_version,
            "environment": cfg.environment,
            "git_sha": cfg.git_sha,
            "health": "/health",
            "docs": "/api/docs" if docs_enabled else None,
        }

    @app.get("/api/info", tags=["Health & Metrics"], summary="Service banner")
    def api_info() -> dict[str, str | None]:
        return _service_banner()

    app.include_router(api_router)
    if settings is not None:
        app.dependency_overrides[get_app_settings] = lambda: cfg

    if spa_root is not None:
        index_html = spa_root / "index.html"

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str, request: Request):
            # Never swallow missing /api/* routes with SPA index.html (DEPLOYMENT_HANDOFF.md)
            normalized = full_path.lstrip("/")
            if normalized == "api" or normalized.startswith("api/"):
                return JSONResponse(
                    status_code=404,
                    content={"error": {"code": "not_found", "message": "API endpoint not found."}},
                )

            if normalized:
                candidate = (spa_root / normalized).resolve()
                if candidate.is_relative_to(spa_root) and candidate.is_file():
                    headers = (
                        {"Cache-Control": "public, max-age=31536000, immutable"}
                        if normalized.startswith("assets/")
                        else {"Cache-Control": "no-cache"}
                    )
                    return FileResponse(candidate, headers=headers)

            resp = FileResponse(index_html, headers={"Cache-Control": "no-cache"})
            if not request.cookies.get(cfg.csrf_cookie_name):
                resp.set_cookie(
                    key=cfg.csrf_cookie_name,
                    value=secrets.token_urlsafe(32),
                    httponly=False,
                    samesite="lax",
                    secure=cfg.environment.lower() not in {"dev", "local", "test"},
                    max_age=cfg.jwt_expire_minutes * 60,
                )
            return resp
    else:

        @app.get("/", tags=["Health & Metrics"], summary="Service banner")
        def root() -> dict[str, str | None]:
            return _service_banner()

    return app


app = create_app()
