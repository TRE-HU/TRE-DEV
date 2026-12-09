"""Outbound Airlock & Gated Download module (UC-10, TRE-14)."""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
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
    AnalysisView,
    Dataset,
    DatasetStatus,
    NotificationRecord,
    OutboundAirlockRequest,
    OutboundAirlockStatus,
    UserRole,
    utcnow,
)
from app.services.analysis import apply_row_filters, FilterClause
from app.services.audit import AuditService
from app.services.governance import GovernanceService
from app.services.notifications import AsyncNotificationService, NotificationDispatcher
from app.services.storage import ObjectStorage, compute_sha256


EXPORT_PREVIEW_ROWS = 20


@dataclass(frozen=True)
class DownloadPayload:
    file_name: str
    content_type: str
    data: bytes
    sha256: str
    object_id: str
    audit_receipt: str


def check_download_gate(access_request: AccessRequest | None) -> bool:
    """Pure unit-testable UC-10 / S3-UT-07..08 gate: requires BOTH Approved status and download_allowed."""
    if access_request is None:
        return False
    return (
        access_request.status == AccessRequestStatus.APPROVED.value
        and not access_request.access_expired
        and bool(access_request.download_allowed)
    )


class OutboundAirlockService:
    """Supports BOTH direct MVP gated downloads (Prototype S-12) AND Outbound Airlock review flow."""

    def __init__(
        self,
        storage: ObjectStorage,
        governance: GovernanceService | None = None,
        notifications: NotificationDispatcher | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.storage = storage
        self.notifications = notifications or AsyncNotificationService()
        self.governance = governance or GovernanceService(notifications=self.notifications)

    # ---------- Path A: Direct MVP Gated Download (UC-10 / Prototype S-12) ----------

    def download_gated_analysis_dataset(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        project_id: str,
        dataset_id: str,
    ) -> DownloadPayload:
        """Re-verifies membership, active Approved DAR, and download_allowed at request time (S3-SEC-05)."""
        self.governance.assert_project_data_access(db, principal, project_id)

        ds = db.get(Dataset, dataset_id)
        if ds is None:
            raise NotFoundError(f"Dataset '{dataset_id}' not found")

        approved_req = self.governance.get_approved_request(db, project_id=project_id, dataset_id=dataset_id)
        if not check_download_gate(approved_req):
            AuditService.record(
                db,
                action="download_denied",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="dataset",
                resource_id=dataset_id,
                file_name=ds.file_name,
                outcome="denied",
                details={"project_id": project_id, "reason": "No active approved AccessRequest with download_allowed"},
                commit=True,
            )
            raise ForbiddenError(
                "Download forbidden: no approved AccessRequest with download permission for this project and dataset"
            )

        try:
            self.governance.assert_data_use_accepted(db, principal, project_id, dataset_id, self.settings)
        except ForbiddenError:
            AuditService.record(
                db,
                action="download_denied",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="dataset",
                resource_id=dataset_id,
                file_name=ds.file_name,
                outcome="denied",
                details={"project_id": project_id, "reason": "Data-use terms not accepted"},
                commit=True,
            )
            raise

        if ds.status != DatasetStatus.ANALYSIS_READY.value or not ds.analysis_object_id:
            raise StateConflictError("Download unavailable: dataset is not AnalysisReady")

        if 0 < ds.row_count < ds.min_cohort_size:
            AuditService.record(
                db,
                action="download_denied",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="dataset",
                resource_id=dataset_id,
                file_name=ds.file_name,
                outcome="denied",
                details={"project_id": project_id, "reason": f"Row count below min_cohort_size ({ds.min_cohort_size})"},
                commit=True,
            )
            raise ForbiddenError(
                f"Download suppressed: dataset row count ({ds.row_count}) is below minimum threshold ({ds.min_cohort_size})"
            )

        # Strictly read ONLY analysis_object_id — NEVER origin_object_id!
        data = self.storage.get(ds.analysis_object_id)
        actual_sha = compute_sha256(data)
        if ds.analysis_sha256 and actual_sha != ds.analysis_sha256:
            raise DomainValidationError("Analysis object integrity check failed")

        audit_entry = AuditService.record(
            db,
            action="downloaded",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="dataset",
            resource_id=ds.dataset_id,
            file_name=f"analysis_{ds.file_name}",
            details={
                "project_id": project_id,
                "request_id": approved_req.request_id if approved_req else None,
                "analysis_object_id": ds.analysis_object_id,
                "sha256": actual_sha,
            },
            commit=True,
        )
        return DownloadPayload(
            file_name=f"analysis_{ds.file_name}",
            content_type="text/csv; charset=utf-8",
            data=data,
            sha256=actual_sha,
            object_id=ds.analysis_object_id,
            audit_receipt=audit_entry.record_id,
        )

    # ---------- Path B: Outbound Airlock Request / Review / Export ----------

    def request_outbound_export(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        project_id: str,
        dataset_id: str,
        justification: str,
        view_id: str | None = None,
        export_format: str = "csv",
    ) -> OutboundAirlockRequest:
        """Researcher submits an Outbound Airlock request; held until Custodian approves."""
        require_roles(principal, {UserRole.RESEARCHER, UserRole.ADMIN})
        self.governance.assert_project_member(db, principal, project_id)

        clean_just = (justification or "").strip()
        if not clean_just:
            raise DomainValidationError("Outbound airlock request requires a non-empty justification")

        fmt = (export_format or "csv").strip().lower()
        if fmt not in {"csv", "json"}:
            raise DomainValidationError("export_format must be 'csv' or 'json'")

        # Must have active approved project access to dataset
        approved_req = self.governance.get_approved_request(db, project_id=project_id, dataset_id=dataset_id)
        if approved_req is None:
            raise ForbiddenError("Cannot request outbound export without approved project access")
        self.governance.assert_data_use_accepted(db, principal, project_id, dataset_id, self.settings)

        ds = db.get(Dataset, dataset_id)
        if ds is None or ds.status != DatasetStatus.ANALYSIS_READY.value:
            raise StateConflictError("Dataset must be AnalysisReady for outbound airlock request")

        if view_id is not None:
            view = db.get(AnalysisView, view_id)
            if view is None or view.project_id != project_id or view.dataset_id != dataset_id:
                raise NotFoundError(f"AnalysisView '{view_id}' not found for this project and dataset")

        export_req = OutboundAirlockRequest(
            project_id=project_id,
            dataset_id=dataset_id,
            view_id=view_id,
            requested_by=principal.user_id,
            justification=clean_just,
            export_format=fmt,
            status=OutboundAirlockStatus.PENDING.value,
        )
        db.add(export_req)
        db.flush()

        AuditService.record(
            db,
            action="airlock_export_requested",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="outbound_airlock",
            resource_id=export_req.export_id,
            details={"project_id": project_id, "dataset_id": dataset_id, "view_id": view_id, "format": fmt},
        )
        db.commit()
        db.refresh(export_req)
        return export_req

    def list_outbound_exports(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        project_id: str | None = None,
        status: str | None = None,
    ) -> list[OutboundAirlockRequest]:
        stmt = select(OutboundAirlockRequest)
        if principal.role not in {UserRole.CUSTODIAN, UserRole.ADMIN}:
            if project_id:
                self.governance.assert_project_member(db, principal, project_id)
                stmt = stmt.where(OutboundAirlockRequest.project_id == project_id)
            else:
                stmt = stmt.where(OutboundAirlockRequest.requested_by == principal.user_id)
        elif project_id:
            stmt = stmt.where(OutboundAirlockRequest.project_id == project_id)

        if status:
            stmt = stmt.where(OutboundAirlockRequest.status == status)
        stmt = stmt.order_by(desc(OutboundAirlockRequest.created_at))
        return list(db.scalars(stmt).all())

    def preview_outbound_export(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        export_id: str,
        *,
        limit: int = EXPORT_PREVIEW_ROWS,
    ) -> dict:
        """Custodian/Admin sees what a pending export would release (columns, row count, first rows)."""
        require_roles(principal, {UserRole.CUSTODIAN, UserRole.ADMIN})

        export_req = db.get(OutboundAirlockRequest, export_id)
        if export_req is None:
            raise NotFoundError(f"OutboundAirlockRequest '{export_id}' not found")
        if export_req.status != OutboundAirlockStatus.PENDING.value:
            raise StateConflictError(f"Only pending exports can be previewed (this one is {export_req.status})")

        ds = db.get(Dataset, export_req.dataset_id)
        if ds is None or ds.status != DatasetStatus.ANALYSIS_READY.value or not ds.analysis_object_id:
            raise StateConflictError("Analysis object unavailable: dataset is not AnalysisReady (it may need re-processing)")

        reader = csv.DictReader(io.StringIO(self.storage.get(ds.analysis_object_id).decode("utf-8-sig")))
        rows = list(reader)
        columns = list(reader.fieldnames or [])
        if export_req.view_id:
            view = db.get(AnalysisView, export_req.view_id)
            assert view is not None
            columns = json.loads(view.selected_columns_json)
            raw_clauses = json.loads(view.row_filters_json)
            clauses = [FilterClause(field=c["field"], op=c["op"], value=c.get("value")) for c in raw_clauses]
            rows = apply_row_filters(rows, clauses, logic=view.filter_logic)

        sample = [{c: r.get(c, "") for c in columns} for r in rows[:limit]]
        AuditService.record(
            db,
            action="airlock_export_previewed",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="outbound_airlock",
            resource_id=export_req.export_id,
            details={
                "project_id": export_req.project_id,
                "dataset_id": export_req.dataset_id,
                "rows_shown": len(sample),
                "total_rows": len(rows),
            },
        )
        db.commit()
        return {
            "export_id": export_req.export_id,
            "project_id": export_req.project_id,
            "dataset_id": export_req.dataset_id,
            "view_id": export_req.view_id,
            "export_format": export_req.export_format,
            "columns": columns,
            "total_rows": len(rows),
            "min_cohort_size": ds.min_cohort_size,
            "below_min_cohort": 0 < len(rows) < ds.min_cohort_size,
            "rows_shown": len(sample),
            "rows": sample,
        }

    def review_outbound_export(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        export_id: str,
        *,
        decision: str,
        reason: str | None = None,
    ) -> tuple[OutboundAirlockRequest, NotificationRecord]:
        """Custodian/Admin approves, rejects, or revokes an Outbound Airlock export."""
        require_roles(principal, {UserRole.CUSTODIAN, UserRole.ADMIN})

        export_req = db.get(OutboundAirlockRequest, export_id)
        if export_req is None:
            raise NotFoundError(f"OutboundAirlockRequest '{export_id}' not found")

        norm = (decision or "").strip().lower()
        clean_reason = (reason or "").strip() or None
        if norm == "approve":
            if export_req.status != OutboundAirlockStatus.PENDING.value:
                raise StateConflictError(f"Export request is not Pending (current: '{export_req.status}')")
            export_req.status = OutboundAirlockStatus.APPROVED.value
            action = "airlock_export_approved"
        elif norm == "reject":
            if export_req.status != OutboundAirlockStatus.PENDING.value:
                raise StateConflictError(f"Export request is not Pending (current: '{export_req.status}')")
            if not clean_reason:
                raise DomainValidationError("Rejecting an outbound airlock request requires a reason")
            export_req.status = OutboundAirlockStatus.REJECTED.value
            action = "airlock_export_rejected"
        elif norm == "revoke":
            if export_req.status != OutboundAirlockStatus.APPROVED.value:
                raise StateConflictError("Only an Approved export request can be revoked")
            export_req.status = OutboundAirlockStatus.REVOKED.value
            action = "airlock_export_revoked"
        else:
            raise DomainValidationError("Decision must be approve, reject, or revoke")

        export_req.reviewed_by = principal.user_id
        export_req.decision_reason = clean_reason
        export_req.decided_at = utcnow()

        AuditService.record(
            db,
            action=action,
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="outbound_airlock",
            resource_id=export_req.export_id,
            details={"project_id": export_req.project_id, "dataset_id": export_req.dataset_id, "reason": clean_reason},
        )
        notif = self.notifications.notify(
            db,
            export_req.requested_by,
            action,
            f"Outbound airlock export {export_req.export_id} was {export_req.status}.",
        )
        db.commit()
        db.refresh(export_req)
        db.refresh(notif)
        return export_req, notif

    def download_outbound_export(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        export_id: str,
    ) -> DownloadPayload:
        """Download an approved Outbound Airlock artifact; re-verifies BOTH airlock and project DAR at request time."""
        export_req = db.get(OutboundAirlockRequest, export_id)
        if export_req is None:
            raise NotFoundError(f"OutboundAirlockRequest '{export_id}' not found")

        self.governance.assert_project_data_access(db, principal, export_req.project_id)

        # Re-check BOTH export approval AND underlying project access approval at download time!
        underlying_dar = self.governance.get_approved_request(
            db, project_id=export_req.project_id, dataset_id=export_req.dataset_id
        )
        if export_req.status != OutboundAirlockStatus.APPROVED.value or underlying_dar is None:
            AuditService.record(
                db,
                action="airlock_export_denied",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="outbound_airlock",
                resource_id=export_req.export_id,
                outcome="denied",
                details={"export_status": export_req.status, "has_active_dar": underlying_dar is not None},
                commit=True,
            )
            raise ForbiddenError("Outbound airlock download forbidden: approval missing or revoked")
        self.governance.assert_data_use_accepted(
            db, principal, export_req.project_id, export_req.dataset_id, self.settings
        )

        ds = db.get(Dataset, export_req.dataset_id)
        if ds is None or ds.status != DatasetStatus.ANALYSIS_READY.value or not ds.analysis_object_id:
            raise StateConflictError("Analysis object unavailable: dataset is not AnalysisReady (it may need re-processing)")

        # Read strictly from analysis_object_id (NEVER origin_object_id)
        raw_analysis = self.storage.get(ds.analysis_object_id)

        if export_req.view_id:
            view = db.get(AnalysisView, export_req.view_id)
            assert view is not None
            cols = json.loads(view.selected_columns_json)
            raw_clauses = json.loads(view.row_filters_json)
            clauses = [FilterClause(field=c["field"], op=c["op"], value=c.get("value")) for c in raw_clauses]
            reader = csv.DictReader(io.StringIO(raw_analysis.decode("utf-8-sig")))
            filtered = apply_row_filters(list(reader), clauses, logic=view.filter_logic)
            if 0 < len(filtered) < ds.min_cohort_size:
                AuditService.record(
                    db,
                    action="airlock_export_denied",
                    actor_id=principal.user_id,
                    actor_role=principal.role.value,
                    resource_type="outbound_airlock",
                    resource_id=export_req.export_id,
                    outcome="denied",
                    details={"reason": f"Cohort count ({len(filtered)}) below min_cohort_size ({ds.min_cohort_size})"},
                    commit=True,
                )
                raise ForbiddenError(
                    f"Outbound airlock export suppressed: cohort count ({len(filtered)}) is below minimum threshold ({ds.min_cohort_size})"
                )
            if export_req.export_format == "json":
                projected = [{c: r.get(c, "") for c in cols} for r in filtered]
                payload_bytes = json.dumps(projected, indent=2).encode("utf-8")
                ctype = "application/json"
                fname = f"airlock_{export_req.export_id}.json"
            else:
                buf = io.StringIO()
                writer = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
                writer.writeheader()
                for r in filtered:
                    writer.writerow({c: r.get(c, "") for c in cols})
                payload_bytes = buf.getvalue().encode("utf-8")
                ctype = "text/csv; charset=utf-8"
                fname = f"airlock_{export_req.export_id}.csv"
        else:
            if export_req.export_format == "json":
                reader = csv.DictReader(io.StringIO(raw_analysis.decode("utf-8-sig")))
                payload_bytes = json.dumps(list(reader), indent=2).encode("utf-8")
                ctype = "application/json"
                fname = f"airlock_{export_req.export_id}.json"
            else:
                payload_bytes = raw_analysis
                ctype = "text/csv; charset=utf-8"
                fname = f"airlock_{export_req.export_id}_{ds.file_name}"

        export_req.download_count += 1
        sha = compute_sha256(payload_bytes)
        audit_entry = AuditService.record(
            db,
            action="airlock_exported",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="outbound_airlock",
            resource_id=export_req.export_id,
            file_name=fname,
            details={
                "project_id": export_req.project_id,
                "dataset_id": export_req.dataset_id,
                "analysis_object_id": ds.analysis_object_id,
                "sha256": sha,
                "download_count": export_req.download_count,
            },
        )
        db.commit()
        return DownloadPayload(
            file_name=fname,
            content_type=ctype,
            data=payload_bytes,
            sha256=sha,
            object_id=ds.analysis_object_id,
            audit_receipt=audit_entry.record_id,
        )
