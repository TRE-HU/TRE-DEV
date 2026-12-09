"""Governance module: Projects/Workspaces (TRE-09), Workspace RBAC, AccessRequests/DAR (UC-6 & UC-7), TransferReceipts."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import (
    DomainValidationError,
    ForbiddenError,
    NotFoundError,
    StateConflictError,
)
from app.core.security import AuthenticatedPrincipal, require_roles
from app.models.entities import (
    AccessRequest,
    AccessRequestStatus,
    AuditRecord,
    Dataset,
    DatasetStatus,
    NotificationRecord,
    Project,
    ProjectMember,
    TransferReceipt,
    User,
    UserRole,
    WorkspaceRole,
    utcnow,
)
from app.services.audit import AuditService
from app.services.notifications import AsyncNotificationService, NotificationDispatcher

VALID_WORKSPACE_ROLES = {r.value for r in WorkspaceRole}


def validate_access_request_input(purpose: str, benefit: str) -> tuple[str, str]:
    """Pure validator for UC-6 / S2-UT-04 / S2-UT-07."""
    clean_purpose = (purpose or "").strip()
    clean_benefit = (benefit or "").strip()
    if not clean_purpose:
        raise DomainValidationError("Request rejected: purpose is required")
    if not clean_benefit:
        raise DomainValidationError("Request rejected: expected benefit to contributing population is required")
    return clean_purpose, clean_benefit


def evaluate_review_decision(decision: str, reason: str | None) -> tuple[AccessRequestStatus, str | None]:
    """Pure validator for UC-7 / S2-UT-05 / S2-UT-08 (deny requires a non-empty reason)."""
    norm = (decision or "").strip().lower()
    clean_reason = (reason or "").strip() or None
    if norm == "approve":
        return AccessRequestStatus.APPROVED, clean_reason
    if norm == "deny":
        if not clean_reason:
            raise DomainValidationError("Denial rejected: reason is required. Status remains InReview.")
        return AccessRequestStatus.DENIED, clean_reason
    if norm == "revoke":
        if not clean_reason:
            raise DomainValidationError("Revocation requires a reason")
        return AccessRequestStatus.REVOKED, clean_reason
    raise DomainValidationError(f"Unsupported review decision '{decision}'; use approve, deny, or revoke")


class GovernanceService:
    """Handles Workspaces (Projects), DAR workflows, Transfer Receipts, and async notifications."""

    def __init__(self, notifications: NotificationDispatcher | None = None) -> None:
        self.notifications = notifications or AsyncNotificationService()

    # ---------- Projects / Workspaces ----------

    def create_project(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        title: str,
        description: str = "",
    ) -> Project:
        require_roles(principal, {UserRole.RESEARCHER, UserRole.ADMIN})
        clean_title = (title or "").strip()
        if not clean_title:
            raise DomainValidationError("Project title is required")

        project = Project(
            title=clean_title,
            description=(description or "").strip(),
            owner_id=principal.user_id,
        )
        db.add(project)
        db.flush()

        # Owner automatically receives Workspace Administrator privileges in this workspace
        db.add(
            ProjectMember(
                project_id=project.project_id,
                user_id=principal.user_id,
                workspace_role=WorkspaceRole.WORKSPACE_ADMIN.value,
            )
        )
        AuditService.record(
            db,
            action="project_created",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="project",
            resource_id=project.project_id,
            details={"title": clean_title},
        )
        db.commit()
        db.refresh(project)
        return project

    def _get_membership(self, db: Session, project_id: str, user_id: str) -> ProjectMember | None:
        return db.scalar(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id,
            )
        )

    def assert_project_member(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        project_id: str,
        *,
        allow_custodian_read: bool = False,
        disallow_contributor: bool = True,
    ) -> Project:
        project = db.get(Project, project_id)
        if project is None:
            raise NotFoundError(f"Project '{project_id}' not found")
        if principal.role == UserRole.ADMIN:
            return project
        if allow_custodian_read and principal.role == UserRole.CUSTODIAN:
            return project

        member = self._get_membership(db, project_id, principal.user_id)
        if member is None:
            raise ForbiddenError("You do not have access to this project workspace")
        if disallow_contributor and member.workspace_role == WorkspaceRole.CONTRIBUTOR.value:
            raise ForbiddenError("Contributor role cannot interactively access workspace contents")
        return project

    def assert_project_data_access(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        project_id: str,
    ) -> Project:
        """Explore, charts and downloads (UC-8 to UC-10): project members only.

        Data custodians decide who gets access (UC-7) and never open project data themselves, even if
        added to a project as a member. They keep request details, metadata, the dictionary and audit logs.
        """
        if principal.role == UserRole.CUSTODIAN:
            raise ForbiddenError(
                "Data custodians review access requests and cannot open project data (Explore, charts or downloads)"
            )
        return self.assert_project_member(db, principal, project_id)

    def list_projects(self, db: Session, principal: AuthenticatedPrincipal) -> list[Project]:
        if principal.role in {UserRole.ADMIN, UserRole.CUSTODIAN}:
            stmt = select(Project).order_by(desc(Project.created_at))
            return list(db.scalars(stmt).all())

        member_proj_ids = select(ProjectMember.project_id).where(ProjectMember.user_id == principal.user_id)
        stmt = select(Project).where(Project.project_id.in_(member_proj_ids)).order_by(desc(Project.created_at))
        return list(db.scalars(stmt).all())

    def add_project_member(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        project_id: str,
        *,
        user_id: str,
        workspace_role: str = WorkspaceRole.STANDARD_USER.value,
    ) -> ProjectMember:
        project = db.get(Project, project_id)
        if project is None:
            raise NotFoundError(f"Project '{project_id}' not found")
        if workspace_role not in VALID_WORKSPACE_ROLES:
            raise DomainValidationError(f"Invalid workspace_role '{workspace_role}'")

        if principal.role != UserRole.ADMIN:
            caller_mem = self._get_membership(db, project_id, principal.user_id)
            if caller_mem is None or caller_mem.workspace_role not in {
                WorkspaceRole.WORKSPACE_ADMIN.value,
                WorkspaceRole.MANAGER.value,
            }:
                raise ForbiddenError("Only workspace admins or managers may manage project membership")

        target_user = db.get(User, user_id)
        if target_user is None:
            raise NotFoundError(f"User '{user_id}' not found")

        existing = self._get_membership(db, project_id, user_id)
        previous_role = existing.workspace_role if existing is not None else None
        if existing is None:
            existing = ProjectMember(project_id=project_id, user_id=user_id, workspace_role=workspace_role)
            db.add(existing)
        else:
            existing.workspace_role = workspace_role

        AuditService.record(
            db,
            action="workspace_member_updated",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="project",
            resource_id=project_id,
            details={"target_user_id": user_id, "workspace_role": workspace_role},
        )

        # PP-4: access is approved per project, so a new member inherits it. Tell the approving custodian.
        gains_data_access = workspace_role != WorkspaceRole.CONTRIBUTOR.value and previous_role in {
            None,
            WorkspaceRole.CONTRIBUTOR.value,
        }
        if gains_data_access:
            self._notify_custodians_of_new_member(
                db, principal, project=project, member=target_user, workspace_role=workspace_role
            )

        db.commit()
        db.refresh(existing)
        return existing

    def _notify_custodians_of_new_member(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        project: Project,
        member: User,
        workspace_role: str,
    ) -> None:
        """Notify each custodian who approved a still-active request on this project, and audit it."""
        approved = list(
            db.scalars(
                select(AccessRequest).where(
                    AccessRequest.project_id == project.project_id,
                    AccessRequest.status == AccessRequestStatus.APPROVED.value,
                )
            ).all()
        )
        approved = [r for r in approved if not r.access_expired]
        if not approved:
            return

        reviewer_ids = sorted({r.reviewed_by for r in approved if r.reviewed_by})
        dataset_ids = sorted({r.dataset_id for r in approved})
        message = (
            f"{member.name} joined project '{project.title}' as {workspace_role}, added by "
            f"{principal.name}. They can now use the {len(dataset_ids)} dataset(s) you approved for this project."
        )
        for reviewer_id in reviewer_ids:
            self.notifications.notify(db, reviewer_id, "member_added_to_approved_project", message)

        AuditService.record(
            db,
            action="member_added_to_approved_project",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="project",
            resource_id=project.project_id,
            details={
                "member_user_id": member.user_id,
                "workspace_role": workspace_role,
                "dataset_ids": dataset_ids,
                "approved_request_ids": sorted(r.request_id for r in approved),
                "notified_user_ids": reviewer_ids,
            },
        )

    # ---------- Data Access Requests (DAR) ----------

    def submit_access_request(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        project_id: str,
        dataset_id: str,
        purpose: str,
        benefit: str,
        download_requested: bool = False,
    ) -> AccessRequest:
        """UC-6 Request project access (purpose + benefit required; failed attempts audited per A09)."""
        require_roles(principal, {UserRole.RESEARCHER, UserRole.ADMIN})
        self.assert_project_member(db, principal, project_id)

        dataset = db.get(Dataset, dataset_id)
        if dataset is None:
            raise NotFoundError(f"Dataset '{dataset_id}' not found")

        try:
            clean_purpose, clean_benefit = validate_access_request_input(purpose, benefit)
        except DomainValidationError as exc:
            AuditService.record(
                db,
                action="access_request_rejected_validation",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="access_request",
                resource_id=project_id,
                outcome="failed",
                details={"dataset_id": dataset_id, "reason": exc.detail},
                commit=True,
            )
            raise

        # An expired approval no longer counts as open, so the researcher can ask again
        existing_open = next(
            (
                r
                for r in db.scalars(
                    select(AccessRequest).where(
                        AccessRequest.project_id == project_id,
                        AccessRequest.dataset_id == dataset_id,
                        AccessRequest.status.in_(
                            [
                                AccessRequestStatus.SUBMITTED.value,
                                AccessRequestStatus.IN_REVIEW.value,
                                AccessRequestStatus.APPROVED.value,
                            ]
                        ),
                    )
                ).all()
                if not r.access_expired
            ),
            None,
        )
        if existing_open is not None:
            raise StateConflictError(
                f"An active or pending AccessRequest already exists for this project and dataset (status: '{existing_open.status}')"
            )

        req = AccessRequest(
            project_id=project_id,
            dataset_id=dataset_id,
            requester_id=principal.user_id,
            purpose=clean_purpose,
            benefit=clean_benefit,
            status=AccessRequestStatus.SUBMITTED.value,
            download_requested=bool(download_requested),
            download_allowed=False,  # Custodian must explicitly grant download permission
        )
        db.add(req)
        db.flush()

        AuditService.record(
            db,
            action="access_requested",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="access_request",
            resource_id=req.request_id,
            details={
                "project_id": project_id,
                "dataset_id": dataset_id,
                "download_requested": download_requested,
            },
        )
        db.commit()
        db.refresh(req)
        return req

    def list_access_requests(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        project_id: str | None = None,
        status: str | None = None,
    ) -> list[AccessRequest]:
        stmt = select(AccessRequest)
        if principal.role in {UserRole.CUSTODIAN, UserRole.ADMIN}:
            if project_id:
                stmt = stmt.where(AccessRequest.project_id == project_id)
        else:
            # Researchers see only requests for projects they belong to (blocks IDOR)
            member_proj_ids = select(ProjectMember.project_id).where(ProjectMember.user_id == principal.user_id)
            stmt = stmt.where(AccessRequest.project_id.in_(member_proj_ids))
            if project_id:
                self.assert_project_member(db, principal, project_id)
                stmt = stmt.where(AccessRequest.project_id == project_id)

        if status:
            stmt = stmt.where(AccessRequest.status == status)
        stmt = stmt.order_by(desc(AccessRequest.created_at))
        return list(db.scalars(stmt).all())

    def get_access_request(
        self, db: Session, principal: AuthenticatedPrincipal, request_id: str
    ) -> AccessRequest:
        """Single DAR detail: custodians and admins see any request; others only requests in their projects."""
        req = db.get(AccessRequest, request_id)
        if req is None:
            raise NotFoundError(f"AccessRequest '{request_id}' not found")
        if principal.role not in {UserRole.CUSTODIAN, UserRole.ADMIN}:
            # Same boundary as list_access_requests: project membership (blocks IDOR)
            self.assert_project_member(db, principal, req.project_id)
        return req

    def list_review_queue(self, db: Session, principal: AuthenticatedPrincipal) -> list[AccessRequest]:
        """Custodian-only queue of Submitted / InReview DARs (Prototype S-09)."""
        require_roles(principal, {UserRole.CUSTODIAN, UserRole.ADMIN})
        stmt = (
            select(AccessRequest)
            .where(
                AccessRequest.status.in_(
                    [AccessRequestStatus.SUBMITTED.value, AccessRequestStatus.IN_REVIEW.value]
                )
            )
            .order_by(AccessRequest.created_at.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def _require_reviewer(
        db: Session, principal: AuthenticatedPrincipal, request_id: str, attempted: str
    ) -> None:
        """Only custodians and admins review (A01). A rejected attempt is still audited (S2-SEC-03, A09)."""
        if principal.role in {UserRole.CUSTODIAN, UserRole.ADMIN}:
            return
        AuditService.record(
            db,
            action="access_review_rejected",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="access_request",
            resource_id=request_id,
            outcome="denied",
            details={"attempted": attempted, "reason": "role not authorized to review access requests"},
            commit=True,
        )
        require_roles(principal, {UserRole.CUSTODIAN, UserRole.ADMIN})

    def start_review(
        self, db: Session, principal: AuthenticatedPrincipal, request_id: str
    ) -> AccessRequest:
        self._require_reviewer(db, principal, request_id, "start_review")
        req = db.get(AccessRequest, request_id)
        if req is None:
            raise NotFoundError(f"AccessRequest '{request_id}' not found")
        if req.status != AccessRequestStatus.SUBMITTED.value:
            raise StateConflictError(f"Cannot start review from status '{req.status}'")
        req.status = AccessRequestStatus.IN_REVIEW.value
        req.reviewed_by = principal.user_id
        AuditService.record(
            db,
            action="access_review_started",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="access_request",
            resource_id=req.request_id,
        )
        db.commit()
        db.refresh(req)
        return req

    def review_access_request(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        request_id: str,
        *,
        decision: str,
        reason: str | None = None,
        download_allowed: bool = False,
        approved_until: date | None = None,
    ) -> tuple[AccessRequest, TransferReceipt | None, NotificationRecord]:
        """UC-7 Custodian approve/deny/revoke with Transfer Receipt on approval + async Notification."""
        # A01:2025 — strictly Custodian or Admin; researchers can NEVER approve their own request
        self._require_reviewer(db, principal, request_id, (decision or "").strip().lower()[:32] or "review")

        req = db.get(AccessRequest, request_id)
        if req is None:
            raise NotFoundError(f"AccessRequest '{request_id}' not found")

        # Validate decision; if deny has blank reason, keep/move to InReview and reject without deciding!
        try:
            new_status, clean_reason = evaluate_review_decision(decision, reason)
        except DomainValidationError:
            if req.status == AccessRequestStatus.SUBMITTED.value:
                req.status = AccessRequestStatus.IN_REVIEW.value
                req.reviewed_by = principal.user_id
                db.commit()
            raise

        if approved_until is not None:
            if new_status != AccessRequestStatus.APPROVED:
                raise DomainValidationError("approved_until can only be set when approving a request")
            if approved_until < utcnow().date():
                raise DomainValidationError("approved_until cannot be in the past")

        if new_status in {AccessRequestStatus.APPROVED, AccessRequestStatus.DENIED}:
            if req.status not in {AccessRequestStatus.SUBMITTED.value, AccessRequestStatus.IN_REVIEW.value}:
                raise StateConflictError(f"AccessRequest is already finalized with status '{req.status}'")
        elif new_status == AccessRequestStatus.REVOKED:
            if req.status != AccessRequestStatus.APPROVED.value:
                raise StateConflictError("Only an Approved access request can be revoked")

        req.status = new_status.value
        req.reviewed_by = principal.user_id
        req.decision_reason = clean_reason
        req.decided_at = utcnow()
        req.download_allowed = bool(download_allowed) if new_status == AccessRequestStatus.APPROVED else False
        if new_status == AccessRequestStatus.APPROVED:
            req.approved_until = approved_until

        receipt: TransferReceipt | None = None
        if new_status == AccessRequestStatus.APPROVED:
            ds = db.get(Dataset, req.dataset_id)
            if ds is not None and ds.status == DatasetStatus.ANALYSIS_READY.value and ds.analysis_object_id:
                existing_receipt = db.scalar(
                    select(TransferReceipt).where(TransferReceipt.request_id == req.request_id)
                )
                if existing_receipt is None:
                    receipt = TransferReceipt(
                        request_id=req.request_id,
                        project_id=req.project_id,
                        dataset_id=req.dataset_id,
                        analysis_object_id=ds.analysis_object_id,
                        analysis_sha256=ds.analysis_sha256 or "",
                        approved_by=principal.user_id,
                    )
                    db.add(receipt)
                    db.flush()
                else:
                    receipt = existing_receipt

        action_name = {
            AccessRequestStatus.APPROVED: "access_approved",
            AccessRequestStatus.DENIED: "access_denied",
            AccessRequestStatus.REVOKED: "access_revoked",
        }[new_status]

        AuditService.record(
            db,
            action=action_name,
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="access_request",
            resource_id=req.request_id,
            details={
                "project_id": req.project_id,
                "dataset_id": req.dataset_id,
                "requester_id": req.requester_id,
                "download_allowed": req.download_allowed,
                "approved_until": req.approved_until.isoformat() if req.approved_until else None,
                "reason": clean_reason,
                "transfer_receipt_id": receipt.receipt_id if receipt else None,
            },
        )

        # Async notification (A7 fork/join, TRE-18)
        msg = f"Access request {req.request_id} for dataset {req.dataset_id} was {new_status.value}."
        if new_status == AccessRequestStatus.APPROVED and req.approved_until:
            msg += f" Access ends after {req.approved_until.isoformat()} (UTC)."
        if clean_reason:
            msg += f" Note: {clean_reason}"
        notif = self.notifications.notify(db, req.requester_id, action_name, msg)

        db.commit()
        db.refresh(req)
        if receipt is not None:
            db.refresh(receipt)
        db.refresh(notif)
        return req, receipt, notif

    # ---------- Data-use agreement (accepted once per user, project, dataset and terms version) ----------

    @staticmethod
    def _data_use_acceptance(
        db: Session, user_id: str, project_id: str, dataset_id: str, version: str
    ) -> AuditRecord | None:
        rows = db.scalars(
            select(AuditRecord)
            .where(
                AuditRecord.action == "data_use_accepted",
                AuditRecord.actor_id == user_id,
                AuditRecord.resource_type == "dataset",
                AuditRecord.resource_id == dataset_id,
            )
            .order_by(desc(AuditRecord.at))
        ).all()
        for row in rows:
            details = json.loads(row.details_json or "{}")
            if details.get("project_id") == project_id and details.get("terms_version") == version:
                return row
        return None

    def data_use_status(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        project_id: str,
        dataset_id: str,
        settings: Settings,
    ) -> dict[str, Any]:
        """The current terms and whether this user has accepted them for this project and dataset."""
        self.assert_project_data_access(db, principal, project_id)
        accepted = self._data_use_acceptance(
            db, principal.user_id, project_id, dataset_id, settings.data_use_terms_version
        )
        return {
            "project_id": project_id,
            "dataset_id": dataset_id,
            "required": settings.require_data_use_agreement,
            "terms_version": settings.data_use_terms_version,
            "terms": settings.data_use_terms_text,
            "accepted": accepted is not None,
            "accepted_at": accepted.at if accepted is not None else None,
        }

    def accept_data_use(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        project_id: str,
        dataset_id: str,
        terms_version: str,
        settings: Settings,
    ) -> dict[str, Any]:
        """Record that this user accepts the current terms (once; repeating it changes nothing)."""
        self.assert_project_data_access(db, principal, project_id)
        if self.get_approved_request(db, project_id=project_id, dataset_id=dataset_id) is None:
            raise ForbiddenError("Data-use terms can only be accepted for a dataset your project is approved to use")
        if (terms_version or "").strip() != settings.data_use_terms_version:
            raise StateConflictError(
                f"The data-use terms have changed (current version {settings.data_use_terms_version}); "
                "read the current terms and accept them again"
            )
        if self._data_use_acceptance(db, principal.user_id, project_id, dataset_id, settings.data_use_terms_version) is None:
            AuditService.record(
                db,
                action="data_use_accepted",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="dataset",
                resource_id=dataset_id,
                details={"project_id": project_id, "terms_version": settings.data_use_terms_version},
            )
            db.commit()
        return self.data_use_status(db, principal, project_id, dataset_id, settings)

    def assert_data_use_accepted(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        project_id: str,
        dataset_id: str,
        settings: Settings,
    ) -> None:
        """When the agreement is switched on, Explore, charts, downloads and exports need accepted terms."""
        if not settings.require_data_use_agreement:
            return
        if self._data_use_acceptance(
            db, principal.user_id, project_id, dataset_id, settings.data_use_terms_version
        ) is None:
            raise ForbiddenError(
                "Accept the data-use terms for this project and dataset before using the data "
                f"(version {settings.data_use_terms_version})"
            )

    def get_approved_request(
        self,
        db: Session,
        *,
        project_id: str,
        dataset_id: str,
    ) -> AccessRequest | None:
        """Return the latest unexpired Approved AccessRequest for (project_id, dataset_id), or None.

        An approval past its approved_until date counts as no approval, so Explore, charts, the
        dictionary and downloads are refused exactly as if access had never been granted.
        """
        stmt = (
            select(AccessRequest)
            .where(
                AccessRequest.project_id == project_id,
                AccessRequest.dataset_id == dataset_id,
                AccessRequest.status == AccessRequestStatus.APPROVED.value,
            )
            .order_by(desc(AccessRequest.decided_at))
        )
        return next((r for r in db.scalars(stmt).all() if not r.access_expired), None)

    def list_transfer_receipts(
        self, db: Session, principal: AuthenticatedPrincipal, project_id: str
    ) -> list[TransferReceipt]:
        self.assert_project_member(db, principal, project_id, allow_custodian_read=True)
        stmt = (
            select(TransferReceipt)
            .where(TransferReceipt.project_id == project_id)
            .order_by(desc(TransferReceipt.issued_at))
        )
        return list(db.scalars(stmt).all())
