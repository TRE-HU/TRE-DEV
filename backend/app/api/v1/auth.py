"""Authentication (OIDC / dev persona stub), notifications inbox, and Long-Life API Tokens."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user, get_identity_provider
from app.core.config import Settings
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import AuthenticatedPrincipal, TREIdentityProvider
from app.models.entities import ApiToken, User
from app.schemas.auth import (
    ApiTokenCreatedOut,
    ApiTokenCreateRequest,
    ApiTokenOut,
    DevLoginRequest,
    TokenResponse,
    UserOut,
)
from app.schemas.governance import NotificationOut
from app.services.audit import AuditService
from app.services.notifications import AsyncNotificationService

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & Roles"])


@router.get("/personas", response_model=list[UserOut], summary="List seeded dev/staging personas (S-00)")
def list_personas(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> list[UserOut]:
    if settings.auth_mode != "dev_stub":
        raise ForbiddenError("Demo persona listing is disabled outside dev_stub mode")
    users = db.scalars(select(User).where(User.is_active.is_(True)).order_by(User.role, User.name)).all()
    return [UserOut.model_validate(u) for u in users]


@router.post("/dev-login", response_model=TokenResponse, summary="Issue a dev/staging OIDC stub JWT for a persona")
def dev_login(
    body: DevLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    idp: TREIdentityProvider = Depends(get_identity_provider),
    settings: Settings = Depends(get_app_settings),
) -> TokenResponse:
    if settings.auth_mode != "dev_stub":
        raise ForbiddenError("Dev login is disabled outside dev_stub mode")
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user is None or not user.is_active:
        raise UnauthorizedError("Unknown or inactive user email")

    token = idp.issue_dev_token(user)
    response.set_cookie(
        key="tre_session",
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.environment not in {"dev", "local", "test"},
        max_age=settings.jwt_expire_minutes * 60,
    )
    AuditService.record(
        db,
        action="signed_in",
        actor_id=user.user_id,
        actor_role=user.role,
        resource_type="session",
        details={"auth_mode": settings.auth_mode},
        commit=True,
    )
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/logout", status_code=204, response_class=Response, summary="Clear session cookie")
def logout() -> Response:
    resp = Response(status_code=204)
    resp.delete_cookie(key="tre_session", httponly=True, samesite="lax")
    return resp


@router.get("/me", response_model=UserOut, summary="Verify session and return current role")
def me(
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    user = db.get(User, principal.user_id)
    if user is not None:
        return UserOut.model_validate(user)
    return UserOut(
        user_id=principal.user_id,
        name=principal.name,
        email=principal.email,
        role=principal.role.value,
    )


@router.post("/tokens", response_model=ApiTokenCreatedOut, status_code=201, summary="Create a Long-Life API Token")
def create_api_token(
    body: ApiTokenCreateRequest,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    idp: TREIdentityProvider = Depends(get_identity_provider),
) -> ApiTokenCreatedOut:
    user = db.get(User, principal.user_id)
    if user is None:
        raise NotFoundError("Authenticated user profile not found")
    rec, raw_token = idp.create_api_token(db, user, name=body.name, expires_days=body.expires_days)
    AuditService.record(
        db,
        action="api_token_created",
        actor_id=principal.user_id,
        actor_role=principal.role.value,
        resource_type="api_token",
        resource_id=rec.token_id,
        details={"name": rec.name},
        commit=True,
    )
    return ApiTokenCreatedOut(
        token_id=rec.token_id,
        name=rec.name,
        is_revoked=rec.is_revoked,
        expires_at=rec.expires_at,
        created_at=rec.created_at,
        raw_token=raw_token,
    )


@router.get("/tokens", response_model=list[ApiTokenOut], summary="List your API tokens")
def list_api_tokens(
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ApiTokenOut]:
    tokens = db.scalars(
        select(ApiToken).where(ApiToken.user_id == principal.user_id).order_by(desc(ApiToken.created_at))
    ).all()
    return [ApiTokenOut.model_validate(t) for t in tokens]


@router.delete("/tokens/{token_id}", status_code=204, response_class=Response, summary="Revoke an API token")
def revoke_api_token(
    token_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    rec = db.get(ApiToken, token_id)
    if rec is None or rec.user_id != principal.user_id:
        raise NotFoundError("API token not found")
    rec.is_revoked = True
    AuditService.record(
        db,
        action="api_token_revoked",
        actor_id=principal.user_id,
        actor_role=principal.role.value,
        resource_type="api_token",
        resource_id=token_id,
        commit=True,
    )
    return Response(status_code=204)


@router.get("/notifications", response_model=list[NotificationOut], summary="View current user's notifications")
def list_my_notifications(
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[NotificationOut]:
    recs = AsyncNotificationService.list_for_user(db, principal.user_id)
    return [NotificationOut.model_validate(n) for n in recs]
