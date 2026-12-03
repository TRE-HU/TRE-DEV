"""OIDC IdentityProvider abstraction, JWT verification, RBAC role mapping, and long-life API tokens."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import DomainValidationError, ForbiddenError, UnauthorizedError
from app.models.entities import ApiToken, User, UserRole

VALID_ROLES = {r.value for r in UserRole}


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    user_id: str
    email: str
    name: str
    role: UserRole
    auth_method: str = "jwt"


def map_role(claims: dict[str, Any]) -> UserRole:
    """Map an OIDC/JWT claim payload to a valid TRE UserRole or raise UnauthorizedError (fail-closed)."""
    candidates: list[str] = []
    for key in ("role", "tre_role"):
        val = claims.get(key)
        if isinstance(val, str) and val.strip():
            candidates.append(val.strip().lower())
    for key in ("roles", "groups"):
        val = claims.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, str) and item.strip():
                    cleaned = item.strip().lower().removeprefix("tre_")
                    candidates.append(cleaned)

    if not candidates:
        raise UnauthorizedError("Missing role claim in identity token")
    for candidate in candidates:
        if candidate in VALID_ROLES:
            return UserRole(candidate)
    raise UnauthorizedError(f"Unsupported role claim: {candidates[0]}")


def hash_api_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class IdentityProvider(Protocol):
    """A5 IdentityProvider interface (verify(session) -> AuthenticatedPrincipal)."""

    def verify(self, token: str, db: Session | None = None) -> AuthenticatedPrincipal: ...


class TREIdentityProvider:
    """Verifies JWTs (dev_stub HS256 or OIDC JWKS RS256) and `tre_pat_` long-life API tokens."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self._jwks_client: jwt.PyJWKClient | None = None

    def issue_dev_token(self, user: User, expires_minutes: int | None = None) -> str:
        if self.settings.auth_mode != "dev_stub":
            raise ForbiddenError("Dev token issuance is disabled outside dev_stub auth mode")
        now = datetime.now(timezone.utc)
        ttl = expires_minutes if expires_minutes is not None else self.settings.jwt_expire_minutes
        payload = {
            "sub": user.user_id,
            "email": user.email,
            "name": user.name,
            "role": user.role,
            "aud": self.settings.oidc_audience,
            "iss": self.settings.oidc_issuer or "tre-dev-idp",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=ttl)).timestamp()),
        }
        return jwt.encode(payload, self.settings.jwt_secret, algorithm=self.settings.jwt_algorithm)

    def create_api_token(
        self, db: Session, user: User, name: str, expires_days: int | None = 30
    ) -> tuple[ApiToken, str]:
        clean_name = name.strip()
        if not clean_name:
            raise DomainValidationError("Token name must not be empty")
        raw_token = f"tre_pat_{secrets.token_urlsafe(32)}"
        expires_at = (
            datetime.now(timezone.utc) + timedelta(days=expires_days)
            if expires_days is not None
            else None
        )
        record = ApiToken(
            user_id=user.user_id,
            name=clean_name,
            token_hash=hash_api_token(raw_token),
            expires_at=expires_at,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record, raw_token

    def verify(self, token: str, db: Session | None = None) -> AuthenticatedPrincipal:
        if not token or not token.strip():
            raise UnauthorizedError("Missing authentication token")

        raw = token.strip()
        if raw.startswith("tre_pat_"):
            return self._verify_api_token(raw, db)
        return self._verify_jwt(raw, db)

    def _verify_api_token(self, raw_token: str, db: Session | None) -> AuthenticatedPrincipal:
        if db is None:
            raise UnauthorizedError("Database session required to verify API token")
        token_hash = hash_api_token(raw_token)
        rec = db.scalar(select(ApiToken).where(ApiToken.token_hash == token_hash))
        if rec is None or rec.is_revoked:
            raise UnauthorizedError("Invalid or revoked API token")
        if rec.expires_at is not None:
            exp = rec.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp <= datetime.now(timezone.utc):
                raise UnauthorizedError("API token has expired")
        user = db.get(User, rec.user_id)
        if user is None or not user.is_active:
            raise UnauthorizedError("Token owner is inactive or does not exist")
        return AuthenticatedPrincipal(
            user_id=user.user_id,
            email=user.email,
            name=user.name,
            role=UserRole(user.role),
            auth_method="api_token",
        )

    def _verify_jwt(self, raw_token: str, db: Session | None) -> AuthenticatedPrincipal:
        try:
            if self.settings.auth_mode == "oidc_jwks":
                if not self.settings.oidc_jwks_url:
                    raise UnauthorizedError("OIDC JWKS URL is not configured")
                if self.settings.require_https_externals and not self.settings.oidc_jwks_url.startswith("https://"):
                    raise UnauthorizedError("OIDC JWKS endpoint must use HTTPS")
                if self._jwks_client is None:
                    self._jwks_client = jwt.PyJWKClient(self.settings.oidc_jwks_url)
                signing_key = self._jwks_client.get_signing_key_from_jwt(raw_token)
                claims = jwt.decode(
                    raw_token,
                    signing_key.key,
                    algorithms=["RS256", "ES256"],
                    audience=self.settings.oidc_audience,
                    issuer=self.settings.oidc_issuer or None,
                )
            else:
                claims = jwt.decode(
                    raw_token,
                    self.settings.jwt_secret,
                    algorithms=[self.settings.jwt_algorithm],
                    audience=self.settings.oidc_audience,
                )
        except jwt.ExpiredSignatureError as exc:
            raise UnauthorizedError("Identity token has expired") from exc
        except jwt.InvalidTokenError as exc:
            raise UnauthorizedError("Invalid identity token") from exc

        sub = claims.get("sub")
        if not sub or not isinstance(sub, str):
            raise UnauthorizedError("Missing subject claim in identity token")
        role = map_role(claims)

        email = str(claims.get("email") or f"{sub}@tre.local")
        name = str(claims.get("name") or sub)

        # If backed by DB, verify user exists and is active
        if db is not None:
            user = db.get(User, sub)
            if user is not None:
                if not user.is_active:
                    raise UnauthorizedError("User account is disabled")
                role = UserRole(user.role)
                email = user.email
                name = user.name

        return AuthenticatedPrincipal(
            user_id=sub,
            email=email,
            name=name,
            role=role,
            auth_method="jwt",
        )


def require_roles(principal: AuthenticatedPrincipal, allowed: set[UserRole]) -> None:
    if principal.role not in allowed:
        raise ForbiddenError(
            f"Role '{principal.role.value}' is not authorized for this operation"
        )
