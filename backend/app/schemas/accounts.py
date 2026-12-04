"""Account onboarding applications, verification, invitations, and user profile schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

AccountRole = Literal["Researcher", "Coordinator", "Custodian"]
AccountStatus = Literal[
    "PendingEmail",
    "PendingInstitutionalReview",
    "Approved",
    "Rejected",
    "Suspended",
]


class AccountApplicationCreate(BaseModel):
    requestedRole: AccountRole
    fullName: str
    email: str
    organization: str
    department: str
    position: str
    country: str
    affiliation: str
    interests: str | None = None
    orcid: str | None = None
    invitation: str | None = None
    consent: bool = False


class AccountApplicationOut(BaseModel):
    applicationId: str
    requestedRole: AccountRole
    assignedRole: AccountRole | None = None
    status: AccountStatus
    emailVerified: bool
    institutionVerified: bool
    reason: str | None = None


class AccountApplicationReview(BaseModel):
    decision: Literal["approve", "reject", "suspend"]
    reason: str | None = None
    assignedRole: AccountRole | None = None


class EmailVerificationRequest(BaseModel):
    token: str


class InvitationCheckRequest(BaseModel):
    invitation: str


class InvitationCheckOut(BaseModel):
    eligible: bool


class ProfileOut(BaseModel):
    fullName: str
    email: str
    organization: str
    department: str
    position: str
    assignedRole: AccountRole
    emailVerified: bool
    institutionVerified: bool


class ProfileUpdateRequest(BaseModel):
    department: str
    position: str
