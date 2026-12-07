"""Append-only AuditRecord service + scoped activity feeds, receipt verification & CSV export."""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Literal

from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from app.core.exceptions import DomainValidationError, ForbiddenError, NotFoundError
from app.core.security import AuthenticatedPrincipal
from app.models.entities import (
    AccessRequest,
    AuditRecord,
    Dataset,
    Project,
    ProjectMember,
    User,
    UserRole,
)

SORTABLE_COLUMNS = {
    "at": AuditRecord.at,
    "action": AuditRecord.action,
    "resource_type": AuditRecord.resource_type,
    "outcome": AuditRecord.outcome,
}

DOWNLOAD_ACTIONS = {
    "downloaded",
    "download_denied",
    "airlock_exported",
    "airlock_export_denied",
}

ROLE_DISPLAY_MAP: dict[str, Literal["Researcher", "Coordinator", "Custodian"]] = {
    "researcher": "Researcher",
    "coordinator": "Coordinator",
    "custodian": "Custodian",
}

ACTION_STATE_HINTS: dict[str, tuple[str | None, str | None]] = {
    "uploaded": (None, "Uploaded"),
    "checked": ("Uploaded", "Checked"),
    "check_failed": ("Uploaded", "CheckFailed"),
    "checkFailed": ("Uploaded", "CheckFailed"),
    "processed": ("Checked", "AnalysisReady"),
    "deidentified": ("Checked", "AnalysisReady"),
    "process_failed": ("Checked", "ProcessFailed"),
    "processFailed": ("Checked", "ProcessFailed"),
    "access_requested": (None, "Submitted"),
    "access_review_started": ("Submitted", "InReview"),
    "access_approved": ("InReview", "Approved"),
    "access_denied": ("InReview", "Denied"),
    "access_revoked": ("Approved", "Revoked"),
}


def _csv_safe(value: Any) -> str:
    """Prevent CSV formula injection (=, +, -, @) when admins open Audit CSV in Excel."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def _safe_details(raw: str | None) -> dict[str, Any]:
    try:
        parsed = json.loads(raw or "{}")
        return parsed if isinstance(parsed, dict) else {}
    except (ValueError, TypeError):
        return {}


class AuditService:
    """A5 AuditRecord.record() — strictly append-only; validates actor_id."""

    @staticmethod
    def record(
        db: Session,
        *,
        action: str,
        actor_id: str | None,
        actor_role: str = "unknown",
        resource_type: str = "system",
        resource_id: str | None = None,
        file_name: str | None = None,
        outcome: str = "success",
        details: dict[str, Any] | None = None,
        commit: bool = False,
    ) -> AuditRecord:
        if not actor_id or not str(actor_id).strip():
            raise DomainValidationError("AuditRecord requires a non-empty actor_id")
        if not action or not action.strip():
            raise DomainValidationError("AuditRecord requires a non-empty action")

        entry = AuditRecord(
            action=action.strip(),
            actor_id=str(actor_id).strip(),
            actor_role=actor_role,
            resource_type=resource_type,
            resource_id=resource_id,
            file_name=file_name,
            outcome=outcome,
            details_json=json.dumps(details or {}, default=str),
        )
        db.add(entry)
        db.flush()
        if commit:
            db.commit()
            db.refresh(entry)
        return entry

    @staticmethod
    def list_records(
        db: Session,
        *,
        action: str | None = None,
        actor_id: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        outcome: str | None = None,
        sort_by: str = "at",
        sort_dir: str = "desc",
        limit: int = 100,
        offset: int = 0,
    ) -> list[AuditRecord]:
        stmt = select(AuditRecord)
        if action:
            stmt = stmt.where(AuditRecord.action == action)
        if actor_id:
            stmt = stmt.where(AuditRecord.actor_id == actor_id)
        if resource_type:
            stmt = stmt.where(AuditRecord.resource_type == resource_type)
        if resource_id:
            stmt = stmt.where(AuditRecord.resource_id == resource_id)
        if outcome:
            stmt = stmt.where(AuditRecord.outcome == outcome)

        col = SORTABLE_COLUMNS.get(sort_by, AuditRecord.at)
        order_fn = asc if sort_dir.lower() == "asc" else desc
        stmt = stmt.order_by(order_fn(col)).offset(max(0, offset)).limit(min(max(1, limit), 1000))
        return list(db.scalars(stmt).all())

    @staticmethod
    def _is_project_member(db: Session, project_id: str, user_id: str) -> bool:
        return (
            db.scalar(
                select(ProjectMember.member_id).where(
                    ProjectMember.project_id == project_id,
                    ProjectMember.user_id == user_id,
                )
            )
            is not None
        )

    @classmethod
    def _serialize_activity_events(
        cls, db: Session, records: list[AuditRecord]
    ) -> list[dict[str, Any]]:
        actor_ids = {r.actor_id for r in records if r.actor_id}
        user_names: dict[str, str] = {}
        if actor_ids:
            users = db.scalars(select(User).where(User.user_id.in_(actor_ids))).all()
            user_names = {u.user_id: u.name for u in users}

        events: list[dict[str, Any]] = []
        for r in records:
            details = _safe_details(r.details_json)
            resource_label = r.file_name or (
                f"{r.resource_type}:{r.resource_id}" if r.resource_id else r.resource_type
            )
            default_prev, default_new = ACTION_STATE_HINTS.get(r.action, (None, None))
            prev_state = details.get("previous_state") or default_prev
            new_state = details.get("new_state") or default_new
            mapped_role = ROLE_DISPLAY_MAP.get((r.actor_role or "").lower())
            item: dict[str, Any] = {
                "id": r.record_id,
                "at": r.at,
                "action": r.action,
                "resource": resource_label,
                "actor": user_names.get(r.actor_id, r.actor_id),
                "outcome": r.outcome,
                "auditReference": r.record_id,
                "simulated": False,
            }
            if mapped_role is not None:
                item["role"] = mapped_role
            if prev_state:
                item["previousState"] = str(prev_state)
            if new_state:
                item["newState"] = str(new_state)
            events.append(item)
        return events

    @classmethod
    def list_scoped_activity(
        cls,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        scope_kind: Literal["dataset", "project", "request", "personal", "downloads"],
        scope_id: str | None = None,
        page: int = 1,
        page_size: int = 10,
        search: str = "",
        action: str = "",
    ) -> dict[str, Any]:
        """Role- and resource-scoped paginated activity history (never leaks cross-scope audit rows)."""
        stmt = select(AuditRecord).order_by(desc(AuditRecord.at))
        records: list[AuditRecord]

        if scope_kind == "dataset":
            if not scope_id:
                raise NotFoundError("Dataset not found")
            ds = db.get(Dataset, scope_id)
            if ds is None:
                raise NotFoundError(f"Dataset '{scope_id}' not found")
            if principal.role == UserRole.COORDINATOR:
                if ds.uploaded_by != principal.user_id:
                    raise ForbiddenError("You can only view activity for datasets you uploaded")
            elif principal.role not in {UserRole.CUSTODIAN, UserRole.ADMIN}:
                raise ForbiddenError("Coordinator, Custodian, or Admin role required for dataset activity")
            stmt = stmt.where(AuditRecord.resource_type == "dataset", AuditRecord.resource_id == scope_id)
            records = list(db.scalars(stmt).all())

        elif scope_kind == "project":
            if not scope_id:
                raise NotFoundError("Project not found")
            proj = db.get(Project, scope_id)
            if proj is None:
                raise NotFoundError(f"Project '{scope_id}' not found")
            if principal.role not in {UserRole.CUSTODIAN, UserRole.ADMIN}:
                if not cls._is_project_member(db, scope_id, principal.user_id):
                    raise ForbiddenError("You do not have access to this project activity")
            all_rows = list(db.scalars(stmt).all())
            records = [
                r
                for r in all_rows
                if (r.resource_type == "project" and r.resource_id == scope_id)
                or _safe_details(r.details_json).get("project_id") == scope_id
            ]

        elif scope_kind == "request":
            if not scope_id:
                raise NotFoundError("Access request not found")
            req = db.get(AccessRequest, scope_id)
            if req is None:
                raise NotFoundError(f"AccessRequest '{scope_id}' not found")
            if principal.role not in {UserRole.CUSTODIAN, UserRole.ADMIN}:
                if not cls._is_project_member(db, req.project_id, principal.user_id):
                    raise ForbiddenError("You do not have access to this request history")
            all_rows = list(db.scalars(stmt).all())
            records = [
                r
                for r in all_rows
                if (r.resource_type == "access_request" and r.resource_id == scope_id)
                or _safe_details(r.details_json).get("request_id") == scope_id
            ]

        elif scope_kind == "downloads":
            stmt = stmt.where(
                AuditRecord.actor_id == principal.user_id,
                AuditRecord.action.in_(DOWNLOAD_ACTIONS),
            )
            records = list(db.scalars(stmt).all())

        else:  # personal
            stmt = stmt.where(AuditRecord.actor_id == principal.user_id)
            records = list(db.scalars(stmt).all())

        events = cls._serialize_activity_events(db, records)

        clean_action = (action or "").strip().lower()
        clean_search = (search or "").strip().lower()
        if clean_action:
            events = [e for e in events if clean_action in e["action"].lower()]
        if clean_search:
            events = [
                e
                for e in events
                if clean_search
                in " ".join(
                    str(e.get(k, ""))
                    for k in ("id", "action", "resource", "actor", "role", "outcome", "previousState", "newState")
                ).lower()
            ]

        total = len(events)
        safe_page = max(1, page)
        safe_size = min(max(1, page_size), 100)
        start = (safe_page - 1) * safe_size
        return {
            "items": events[start : start + safe_size],
            "total": total,
            "page": safe_page,
            "pageSize": safe_size,
        }

    @classmethod
    def verify_receipt(
        cls,
        db: Session,
        principal: AuthenticatedPrincipal,
        reference: str,
    ) -> dict[str, Any]:
        """Confirm an audit receipt only if it exists AND is within the caller's authorized scope."""
        clean_ref = (reference or "").strip()
        rec = db.get(AuditRecord, clean_ref) if clean_ref else None
        if rec is None:
            return {"reference": clean_ref, "status": "Unverified"}

        authorized = False
        if principal.role in {UserRole.CUSTODIAN, UserRole.ADMIN}:
            authorized = True
        elif rec.actor_id == principal.user_id:
            authorized = True
        elif principal.role == UserRole.COORDINATOR and rec.resource_type == "dataset" and rec.resource_id:
            ds = db.get(Dataset, rec.resource_id)
            authorized = ds is not None and ds.uploaded_by == principal.user_id
        elif principal.role == UserRole.RESEARCHER:
            details = _safe_details(rec.details_json)
            candidate_proj = (
                rec.resource_id
                if rec.resource_type == "project"
                else details.get("project_id")
            )
            if not candidate_proj and rec.resource_type == "access_request" and rec.resource_id:
                req = db.get(AccessRequest, rec.resource_id)
                candidate_proj = req.project_id if req is not None else None
            if isinstance(candidate_proj, str) and candidate_proj:
                authorized = cls._is_project_member(db, candidate_proj, principal.user_id)

        if not authorized:
            return {"reference": clean_ref, "status": "Unverified"}

        return {"reference": clean_ref, "status": "Confirmed", "at": rec.at}

    @staticmethod
    def export_csv(records: list[AuditRecord]) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "record_id",
                "at",
                "actor_id",
                "actor_role",
                "action",
                "resource_type",
                "resource_id",
                "file_name",
                "outcome",
                "details",
            ]
        )
        for r in records:
            writer.writerow(
                [
                    _csv_safe(r.record_id),
                    _csv_safe(r.at.isoformat() if r.at else ""),
                    _csv_safe(r.actor_id),
                    _csv_safe(r.actor_role),
                    _csv_safe(r.action),
                    _csv_safe(r.resource_type),
                    _csv_safe(r.resource_id),
                    _csv_safe(r.file_name),
                    _csv_safe(r.outcome),
                    _csv_safe(r.details_json),
                ]
            )
        return buf.getvalue()
