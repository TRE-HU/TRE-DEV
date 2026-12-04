"""Auth & Long-Life API Token schemas."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    name: str
    email: str
    role: str
    site: str | None = None


class DevLoginRequest(BaseModel):
    email: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ApiTokenCreateRequest(BaseModel):
    name: str
    expires_days: int | None = 30


class ApiTokenOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    token_id: str
    name: str
    is_revoked: bool
    expires_at: datetime | None
    created_at: datetime


class ApiTokenCreatedOut(ApiTokenOut):
    raw_token: str
