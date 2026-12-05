"""Authentication (OIDC / dev persona stub, callback, CSRF cookies), notifications inbox, and Long-Life API Tokens."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from html import escape
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Cookie, Depends, Form, Query, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user, get_identity_provider
from app.core.config import Settings
from app.core.database import get_db
from app.core.exceptions import (
    DomainValidationError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)
from app.core.rate_limit import enforce_rate_limit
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


def _set_auth_cookies(response: Response, token: str, settings: Settings) -> None:
    secure = settings.environment.lower() not in {"dev", "local", "test"}
    max_age = settings.jwt_expire_minutes * 60
    response.set_cookie(
        key="tre_session",
        value=token,
        httponly=True,
        samesite="lax",
        secure=secure,
        max_age=max_age,
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=secrets.token_urlsafe(32),
        httponly=False,
        samesite="lax",
        secure=secure,
        max_age=max_age,
    )


def _clear_auth_cookies(response: Response, settings: Settings) -> None:
    secure = settings.environment.lower() not in {"dev", "local", "test"}
    response.delete_cookie(key="tre_session", httponly=True, samesite="lax")
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=secrets.token_urlsafe(32),
        httponly=False,
        samesite="lax",
        secure=secure,
        max_age=settings.jwt_expire_minutes * 60,
    )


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
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    idp: TREIdentityProvider = Depends(get_identity_provider),
    settings: Settings = Depends(get_app_settings),
) -> TokenResponse:
    if settings.auth_mode != "dev_stub":
        raise ForbiddenError("Dev login is disabled outside dev_stub mode")
    enforce_rate_limit(request, settings, scope="auth_login")
    clean_email = body.email.strip().lower()
    user = db.scalar(select(User).where(User.email == clean_email))
    if user is None or not user.is_active:
        AuditService.record(
            db,
            action="auth_failed",
            actor_id=f"email:{clean_email or 'blank'}",
            actor_role="unknown",
            resource_type="session",
            outcome="failed",
            details={"auth_mode": settings.auth_mode, "flow": "dev_login"},
            commit=True,
        )
        raise UnauthorizedError("Unknown or inactive user email")

    token = idp.issue_dev_token(user)
    _set_auth_cookies(response, token, settings)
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


@router.post("/logout", status_code=204, response_class=Response, summary="Clear session & CSRF cookies")
def logout(
    tre_session: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
    idp: TREIdentityProvider = Depends(get_identity_provider),
    settings: Settings = Depends(get_app_settings),
) -> Response:
    if tre_session:
        try:
            principal = idp.verify(tre_session, db)
            AuditService.record(
                db,
                action="signed_out",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="session",
                commit=True,
            )
        except Exception:
            pass
    resp = Response(status_code=204)
    _clear_auth_cookies(resp, settings)
    return resp


def _pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


@router.get("/login", response_class=HTMLResponse, summary="Browser sign-in entry (dev persona picker or OIDC redirect)")
def browser_login_page(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> Response:
    if settings.auth_mode != "dev_stub":
        if not settings.oidc_issuer:
            raise ForbiddenError("Browser dev login is disabled outside dev_stub mode")
        state = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(48)
        params: dict[str, str] = {
            "response_type": "code",
            "scope": "openid profile email",
            "state": state,
            "code_challenge": _pkce_challenge(verifier),
            "code_challenge_method": "S256",
        }
        if settings.oidc_client_id:
            params["client_id"] = settings.oidc_client_id
        if settings.oidc_redirect_uri:
            params["redirect_uri"] = settings.oidc_redirect_uri
        redirect_url = settings.oidc_issuer.rstrip("/") + "/authorize?" + urlencode(params)
        secure_cookie = settings.environment.lower() not in {"dev", "local", "test"}
        resp = RedirectResponse(url=redirect_url, status_code=302)
        resp.set_cookie(
            key="tre_oidc_state",
            value=state,
            httponly=True,
            samesite="lax",
            secure=secure_cookie,
            max_age=600,
        )
        resp.set_cookie(
            key="tre_oidc_verifier",
            value=verifier,
            httponly=True,
            samesite="lax",
            secure=secure_cookie,
            max_age=600,
        )
        return resp

    users = db.scalars(
        select(User)
        .where(User.is_active.is_(True), User.role.in_(["coordinator", "researcher", "custodian"]))
        .order_by(User.role, User.name)
    ).all()
    buttons = "\n".join(
        f"""<form method="post" action="/api/v1/auth/login" style="margin:0 0 10px 0;">
          <input type="hidden" name="email" value="{escape(u.email)}" />
          <button type="submit" style="width:100%;text-align:left;padding:12px 14px;border:1px solid #cbd5e1;border-radius:8px;background:#fff;cursor:pointer;font-size:14px;">
            <strong style="color:#0f172a;">{escape(u.name)}</strong>
            <span style="float:right;background:#e0f2fe;color:#0369a1;padding:2px 8px;border-radius:999px;font-size:12px;text-transform:capitalize;">{escape(u.role)}</span><br/>
            <span style="color:#475569;font-size:12px;">{escape(u.email)}</span>
          </button>
        </form>"""
        for u in users
    )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Sign in — Global Health TRE</title></head>
<body style="font-family:system-ui,-apple-system,sans-serif;background:#f1f5f9;margin:0;padding:48px 16px;">
  <main style="max-width:440px;margin:0 auto;background:#fff;border-top:4px solid #0f766e;border-radius:10px;padding:28px;box-shadow:0 4px 18px rgba(15,23,42,.08);">
    <h1 style="margin:0 0 6px 0;font-size:22px;color:#0f172a;">Global Health TRE</h1>
    <p style="margin:0 0 20px 0;color:#475569;font-size:14px;">Development institutional sign-in (sets HttpOnly session cookie)</p>
    {buttons}
    <p style="margin:16px 0 0 0;font-size:12px;color:#64748b;"><a href="/" style="color:#0f766e;">← Back to TRE</a></p>
  </main>
</body></html>"""
    return HTMLResponse(content=html, status_code=200)


@router.post("/login", summary="Complete browser sign-in, set HttpOnly session cookie, and redirect to SPA")
def browser_login_submit(
    request: Request,
    email: str = Form(...),
    db: Session = Depends(get_db),
    idp: TREIdentityProvider = Depends(get_identity_provider),
    settings: Settings = Depends(get_app_settings),
) -> Response:
    if settings.auth_mode != "dev_stub":
        raise ForbiddenError("Browser dev login is disabled outside dev_stub mode")
    enforce_rate_limit(request, settings, scope="auth_login")
    clean_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == clean_email))
    if user is None or not user.is_active:
        AuditService.record(
            db,
            action="auth_failed",
            actor_id=f"email:{clean_email or 'blank'}",
            actor_role="unknown",
            resource_type="session",
            outcome="failed",
            details={"auth_mode": settings.auth_mode, "flow": "browser_login"},
            commit=True,
        )
        raise UnauthorizedError("Unknown or inactive user email")

    token = idp.issue_dev_token(user)
    resp = RedirectResponse(url="/", status_code=303)
    _set_auth_cookies(resp, token, settings)
    AuditService.record(
        db,
        action="signed_in",
        actor_id=user.user_id,
        actor_role=user.role,
        resource_type="session",
        details={"auth_mode": settings.auth_mode, "flow": "browser_login"},
        commit=True,
    )
    return resp


@router.get("/callback", summary="OIDC authorization-code callback (exchanges code with PKCE, verifies JWT/JWKS, sets session cookie)")
def oidc_callback(
    code: str = Query(...),
    state: str = Query(...),
    tre_oidc_state: str | None = Cookie(default=None),
    tre_oidc_verifier: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
    idp: TREIdentityProvider = Depends(get_identity_provider),
    settings: Settings = Depends(get_app_settings),
) -> Response:
    if settings.auth_mode != "oidc_jwks":
        raise ForbiddenError("OIDC callback is only enabled in oidc_jwks mode")
    if not tre_oidc_state or not hmac.compare_digest(tre_oidc_state, state):
        raise UnauthorizedError("Invalid or expired OIDC state parameter")

    token_url = settings.oidc_token_url or (
        settings.oidc_issuer.rstrip("/") + "/oauth/token" if settings.oidc_issuer else ""
    )
    if not token_url or not settings.oidc_client_id:
        raise DomainValidationError("OIDC token endpoint or client_id is not configured")
    if settings.require_https_externals and not token_url.startswith("https://"):
        raise UnauthorizedError("OIDC token endpoint must use HTTPS")

    form_data = {
        "grant_type": "authorization_code",
        "code": code,
        "client_id": settings.oidc_client_id,
    }
    if tre_oidc_verifier:
        form_data["code_verifier"] = tre_oidc_verifier
    if settings.oidc_client_secret:
        form_data["client_secret"] = settings.oidc_client_secret
    if settings.oidc_redirect_uri:
        form_data["redirect_uri"] = settings.oidc_redirect_uri

    try:
        token_resp = httpx.post(token_url, data=form_data, timeout=10.0)
        token_resp.raise_for_status()
        payload = token_resp.json()
    except Exception as exc:
        raise UnauthorizedError(f"OIDC token exchange failed: {exc}") from exc

    raw_jwt = payload.get("id_token") or payload.get("access_token")
    if not isinstance(raw_jwt, str) or not raw_jwt:
        raise UnauthorizedError("OIDC provider did not return an ID or access token")

    principal = idp.verify(raw_jwt, db)
    resp = RedirectResponse(url="/", status_code=303)
    _set_auth_cookies(resp, raw_jwt, settings)
    resp.delete_cookie(key="tre_oidc_state", httponly=True, samesite="lax")
    resp.delete_cookie(key="tre_oidc_verifier", httponly=True, samesite="lax")
    AuditService.record(
        db,
        action="signed_in",
        actor_id=principal.user_id,
        actor_role=principal.role.value,
        resource_type="session",
        details={"auth_mode": settings.auth_mode, "flow": "oidc_callback"},
        commit=True,
    )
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
