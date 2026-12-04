"""FastAPI application entrypoint — OpenAPI v3 at /api/docs (non-prod) + OWASP hardening."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.core.config import Settings, get_settings
from app.core.database import SessionLocal, init_db
from app.core.exceptions import TREError
from app.services.seed import seed_demo_users

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None, *, seed_on_startup: bool = True) -> FastAPI:
    cfg = settings or get_settings()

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
            "Workspace RBAC, Cohort Builder & Charts, and Append-Only Audit Ledger."
        ),
        docs_url="/api/docs" if docs_enabled else None,
        redoc_url="/api/redoc" if docs_enabled else None,
        openapi_url="/api/openapi.json" if docs_enabled else None,
        lifespan=lifespan,
    )

    origins = cfg.cors_origin_list
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=(origins != ["*"]),
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        if request.url.path.startswith("/api/v1/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.exception_handler(TREError)
    async def handle_tre_error(_request: Request, exc: TREError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.detail}},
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

    @app.get("/", tags=["Health & Metrics"], summary="Service banner")
    def root() -> dict[str, str | None]:
        return {
            "service": cfg.app_title,
            "version": cfg.app_version,
            "environment": cfg.environment,
            "git_sha": cfg.git_sha,
            "health": "/health",
            "docs": "/api/docs" if docs_enabled else None,
        }

    app.include_router(api_router)
    return app


app = create_app()
