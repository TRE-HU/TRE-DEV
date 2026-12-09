"""Domain data model covering all 11 A5 UML classes plus Airlock, TransferReceipt & API tokens."""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class UserRole(str, enum.Enum):
    COORDINATOR = "coordinator"
    RESEARCHER = "researcher"
    CUSTODIAN = "custodian"
    ADMIN = "admin"


class WorkspaceRole(str, enum.Enum):
    """Per-workspace RBAC roles."""

    WORKSPACE_ADMIN = "workspace_admin"
    MANAGER = "manager"
    STANDARD_USER = "standard_user"
    CONTRIBUTOR = "contributor"


class DatasetStatus(str, enum.Enum):
    """Exact A6 state machine states."""

    UPLOADED = "Uploaded"
    CHECKED = "Checked"
    CHECK_FAILED = "CheckFailed"
    PROCESSING = "Processing"
    ANALYSIS_READY = "AnalysisReady"
    PROCESS_FAILED = "ProcessFailed"


class AccessRequestStatus(str, enum.Enum):
    SUBMITTED = "Submitted"
    IN_REVIEW = "InReview"
    APPROVED = "Approved"
    DENIED = "Denied"
    REVOKED = "Revoked"


class OutboundAirlockStatus(str, enum.Enum):
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    REVOKED = "Revoked"


class AccountApplicationStatus(str, enum.Enum):
    PENDING_EMAIL = "PendingEmail"
    PENDING_INSTITUTIONAL_REVIEW = "PendingInstitutionalReview"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    SUSPENDED = "Suspended"


class User(Base):
    """A5 User (generalized by Coordinator, Researcher, Custodian roles)."""

    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    role: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    site: Mapped[str | None] = mapped_column(String(120), nullable=True)
    organization: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    department: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    position: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    institution_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AccountApplication(Base):
    """Account onboarding application with email verification and institutional review."""

    __tablename__ = "account_applications"

    application_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    requested_role: Mapped[str] = mapped_column(String(32), nullable=False)
    assigned_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    status: Mapped[str] = mapped_column(
        String(40), default=AccountApplicationStatus.PENDING_EMAIL.value, nullable=False, index=True
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    organization: Mapped[str] = mapped_column(String(200), nullable=False)
    department: Mapped[str] = mapped_column(String(200), nullable=False)
    position: Mapped[str] = mapped_column(String(200), nullable=False)
    country: Mapped[str] = mapped_column(String(120), nullable=False)
    affiliation: Mapped[str] = mapped_column(Text, nullable=False)
    interests: Mapped[str | None] = mapped_column(Text, nullable=True)
    orcid: Mapped[str | None] = mapped_column(String(64), nullable=True)
    invitation_code_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    consent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    institution_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    verification_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, unique=True, index=True)
    verification_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class AccountInvitation(Base):
    """Role-scoped sponsor/governance invitation codes (stored only as SHA-256 hash)."""

    __tablename__ = "account_invitations"

    invitation_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    allowed_role: Mapped[str] = mapped_column(String(32), default="Custodian", nullable=False)
    organization: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ApiToken(Base):
    """Long-life personal API token (stored only as SHA-256 hash)."""

    __tablename__ = "api_tokens"

    token_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    is_revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Dataset(Base):
    """A5 Dataset + Metadata Catalogue entry with Soft WORM origin/analysis separation."""

    __tablename__ = "datasets"

    dataset_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    site: Mapped[str] = mapped_column(String(120), default="Kisumu", nullable=False)
    tags_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    data_model: Mapped[str] = mapped_column(String(64), default="CSV-Clinical", nullable=False)

    status: Mapped[str] = mapped_column(String(32), default=DatasetStatus.UPLOADED.value, nullable=False, index=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True, unique=True, index=True)

    # Soft WORM separation: origin_object_id is write-once and NEVER overwritten
    origin_object_id: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    origin_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    origin_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    # Populated ONLY by read-only de-identification process (UC-4)
    analysis_object_id: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)
    analysis_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    column_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Check report, answer translations & Cohort Builder governance controls
    check_report_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    answer_translations_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    cohort_builder_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    min_cohort_size: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_prepared: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    uploaded_by: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    fields: Mapped[list[FieldDefinition]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan", order_by="FieldDefinition.field_id"
    )
    local_terms: Mapped[list[LocalTerm]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan", order_by="LocalTerm.term"
    )


class FieldDefinition(Base):
    """A5 FieldDefinition — FAIR dataset dictionary row (composition under Dataset)."""

    __tablename__ = "field_definitions"
    __table_args__ = (UniqueConstraint("dataset_id", "field_name", name="uq_dataset_field_name"),)

    field_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    dataset_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("datasets.dataset_id", ondelete="CASCADE"), nullable=False, index=True
    )
    field_name: Mapped[str] = mapped_column(String(128), nullable=False)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    source_label: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    data_type: Mapped[str] = mapped_column(String(64), default="string", nullable=False)
    is_identifier: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    allowed_values: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    # UC-5 / TRE-08 translation acceptance
    suggested_translation: Mapped[str | None] = mapped_column(Text, nullable=True)
    accepted_translation: Mapped[str | None] = mapped_column(Text, nullable=True)
    translation_accepted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Cohort Builder field-visibility control
    cohort_filter_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    dataset: Mapped[Dataset] = relationship(back_populates="fields")


class LocalTerm(Base):
    """A5 LocalTerm — site terminology that must be defined before preparation (UC-3)."""

    __tablename__ = "local_terms"
    __table_args__ = (UniqueConstraint("dataset_id", "term", name="uq_dataset_local_term"),)

    term_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    dataset_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("datasets.dataset_id", ondelete="CASCADE"), nullable=False, index=True
    )
    site: Mapped[str] = mapped_column(String(120), default="Kisumu", nullable=False)
    term: Mapped[str] = mapped_column(String(128), nullable=False)
    definition: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_flagged: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    defined_by: Mapped[str | None] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    dataset: Mapped[Dataset] = relationship(back_populates="local_terms")


class Project(Base):
    """A5 Project / Workspace — isolated governance scope for research collaboration."""

    __tablename__ = "projects"

    project_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    owner_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default="Active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    members: Mapped[list[ProjectMember]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class ProjectMember(Base):
    """Per-workspace RBAC assignment."""

    __tablename__ = "project_members"
    __table_args__ = (UniqueConstraint("project_id", "user_id", name="uq_project_member"),)

    member_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=False, index=True)
    workspace_role: Mapped[str] = mapped_column(
        String(32), default=WorkspaceRole.STANDARD_USER.value, nullable=False
    )
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    project: Mapped[Project] = relationship(back_populates="members")


class AccessRequest(Base):
    """A5 AccessRequest / DAR — project-scoped access governance (UC-6 & UC-7)."""

    __tablename__ = "access_requests"

    request_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("datasets.dataset_id", ondelete="CASCADE"), nullable=False, index=True
    )
    requester_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=False, index=True)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    benefit: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default=AccessRequestStatus.SUBMITTED.value, nullable=False, index=True
    )
    # What the researcher asked for at submission (UC-6); download_allowed is what the custodian granted (UC-7)
    download_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, server_default=false())
    download_allowed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reviewed_by: Mapped[str | None] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Optional last day of access (inclusive, UTC) set by the custodian on approval; None = no expiry
    approved_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    @property
    def access_expired(self) -> bool:
        """True once an Approved request is past its approved_until date (UTC)."""
        return (
            self.status == AccessRequestStatus.APPROVED.value
            and self.approved_until is not None
            and utcnow().date() > self.approved_until
        )


class TransferReceipt(Base):
    """Data Transfer Receipt — immutable proof that analysisObjectId was delivered to a Workspace."""

    __tablename__ = "transfer_receipts"

    receipt_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    request_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("access_requests.request_id", ondelete="CASCADE"), nullable=False, unique=True
    )
    project_id: Mapped[str] = mapped_column(String(64), ForeignKey("projects.project_id"), nullable=False, index=True)
    dataset_id: Mapped[str] = mapped_column(String(64), ForeignKey("datasets.dataset_id"), nullable=False)
    analysis_object_id: Mapped[str] = mapped_column(String(255), nullable=False)
    analysis_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    approved_by: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=False)
    delivery_mode: Mapped[str] = mapped_column(String(32), default="deidentified_analysis", nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AnalysisView(Base):
    """A5 AnalysisView + Saved Cohort (UC-8)."""

    __tablename__ = "analysis_views"

    view_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("datasets.dataset_id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=False)
    name: Mapped[str] = mapped_column(String(200), default="Explore view", nullable=False)
    visibility: Mapped[str] = mapped_column(String(32), default="private", nullable=False)  # private | internal
    selected_columns_json: Mapped[str] = mapped_column(Text, nullable=False)
    row_filters_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    filter_logic: Mapped[str] = mapped_column(String(8), default="AND", nullable=False)
    matched_row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ChartSpec(Base):
    """A5 AnalysisView.createChart output — bound to an authoritative AnalysisView (UC-9)."""

    __tablename__ = "chart_specs"

    chart_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    view_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("analysis_views.view_id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id: Mapped[str] = mapped_column(String(64), ForeignKey("projects.project_id"), nullable=False, index=True)
    created_by: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=False)
    chart_type: Mapped[str] = mapped_column(String(32), nullable=False)  # bar | line | scatter | pie
    x_field: Mapped[str] = mapped_column(String(128), nullable=False)
    y_field: Mapped[str | None] = mapped_column(String(128), nullable=True)
    aggregation: Mapped[str] = mapped_column(String(32), default="count", nullable=False)
    title: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class OutboundAirlockRequest(Base):
    """Outbound Airlock export request — requires custodian review before files leave workspace (UC-10)."""

    __tablename__ = "outbound_airlock_requests"

    export_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("projects.project_id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("datasets.dataset_id", ondelete="CASCADE"), nullable=False
    )
    view_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("analysis_views.view_id"), nullable=True)
    requested_by: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=False)
    justification: Mapped[str] = mapped_column(Text, nullable=False)
    export_format: Mapped[str] = mapped_column(String(16), default="csv", nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default=OutboundAirlockStatus.PENDING.value, nullable=False, index=True
    )
    reviewed_by: Mapped[str | None] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    download_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditRecord(Base):
    """A5 AuditRecord — append-only ledger for every governance & data action."""

    __tablename__ = "audit_records"

    record_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor_role: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), default="system", nullable=False, index=True)
    resource_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    outcome: Mapped[str] = mapped_column(String(32), default="success", nullable=False)
    details_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class NotificationRecord(Base):
    """Async notification outbox / log (A4/A7 NotificationService)."""

    __tablename__ = "notifications"

    notification_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    delivery_status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
