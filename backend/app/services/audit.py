"""Append-only AuditRecord service + filterable, sortable Audit CSV export."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from app.core.exceptions import DomainValidationError
from app.models.entities import AuditRecord

SORTABLE_COLUMNS = {
    "at": AuditRecord.at,
    "action": AuditRecord.action,
    "resource_type": AuditRecord.resource_type,
    "outcome": AuditRecord.outcome,
}


def _csv_safe(value: Any) -> str:
    """Prevent CSV formula injection (=, +, -, @) when admins open Audit CSV in Excel."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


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
    def export_csv(records: list[AuditRecord]) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            ["record_id", "at", "actor_id", "actor_role", "action", "resource_type", "resource_id", "file_name", "outcome", "details"]
        )
        for r in records:
            writer.writerow([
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
            ])
        return buf.getvalue()
