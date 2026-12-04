"""FastAPI dependency injection providers (DB, Soft-WORM Storage, IdentityProvider, Auth)."""

from __future__ import annotations

from functools import lru_cache

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.exceptions import UnauthorizedError
from app.core.security import AuthenticatedPrincipal, TREIdentityProvider
from app.services.notifications import AsyncNotificationService
from app.services.storage import ObjectStorage, build_storage
from app.services.translation import LocalClinicalTranslationService, TranslationProvider

bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Paste the access_token from /api/v1/auth/dev-login (or a tre_pat_ API token). Do not include 'Bearer '.",
)


@lru_cache
def get_identity_provider() -> TREIdentityProvider:
    return TREIdentityProvider(get_settings())


@lru_cache
def get_storage() -> ObjectStorage:
    return build_storage(get_settings())


@lru_cache
def get_notification_service() -> AsyncNotificationService:
    return AsyncNotificationService(get_settings())


@lru_cache
def get_translator() -> TranslationProvider:
    return LocalClinicalTranslationService(get_settings())


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    idp: TREIdentityProvider = Depends(get_identity_provider),
) -> AuthenticatedPrincipal:
    token: str | None = None
    if credentials and credentials.scheme.lower() == "bearer" and credentials.credentials:
        token = credentials.credentials.strip()
    elif request.cookies.get("tre_session"):
        token = request.cookies.get("tre_session")

    if not token:
        raise UnauthorizedError("Authentication required: provide Authorization: Bearer <token>")

    return idp.verify(token, db=db)


def get_app_settings() -> Settings:
    return get_settings()
