"""Projects/Workspaces, Members, Data Access Requests (DAR), Transfer Receipts & Notifications schemas."""

from __future__ import annotations

from datetime import date, datetime
from pydantic import BaseModel, ConfigDict


class ProjectCreate(BaseModel):
    title: str
    description: str = ""


class ProjectMemberCreate(BaseModel):
    user_id: str
    workspace_role: str = "standard_user"


class ProjectMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    member_id: str
    project_id: str
    user_id: str
    workspace_role: str
    added_at: datetime


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    project_id: str
    title: str
    description: str
    owner_id: str
    status: str
    created_at: datetime


class AccessRequestCreate(BaseModel):
    project_id: str
    dataset_id: str
    purpose: str
    benefit: str
    download_requested: bool = False


class AccessReviewDecision(BaseModel):
    decision: str  # approve | deny | revoke
    reason: str | None = None
    download_allowed: bool = False
    # Optional last day of access (inclusive, UTC); only with "approve". Omit for no expiry.
    approved_until: date | None = None


class AccessRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    request_id: str
    project_id: str
    project_title: str | None = None
    dataset_id: str
    dataset_title: str | None = None
    requester_id: str
    requester_name: str | None = None
    requester_institution: str | None = None
    purpose: str
    benefit: str
    status: str
    download_requested: bool = False
    download_allowed: bool
    reviewed_by: str | None = None
    decision_reason: str | None = None
    decision_audit_reference: str | None = None
    decided_at: datetime | None = None
    approved_until: date | None = None
    access_expired: bool = False
    created_at: datetime


class TransferReceiptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    receipt_id: str
    request_id: str
    project_id: str
    dataset_id: str
    analysis_object_id: str
    analysis_sha256: str
    approved_by: str
    delivery_mode: str
    issued_at: datetime


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    notification_id: str
    user_id: str
    event_type: str
    message: str
    delivery_status: str
    created_at: datetime


class AccessReviewResponse(BaseModel):
    access_request: AccessRequestOut
    transfer_receipt: TransferReceiptOut | None = None
    notification: NotificationOut


class DataUseAgreementOut(BaseModel):
    project_id: str
    dataset_id: str
    required: bool
    terms_version: str
    terms: str
    accepted: bool
    accepted_at: datetime | None = None


class DataUseAcceptance(BaseModel):
    terms_version: str
