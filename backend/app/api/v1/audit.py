"""Audit Ledger API — Custodian/Admin filterable, sortable append-only Audit ledger + CSV export."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import AuthenticatedPrincipal, require_roles
from app.models.entities import UserRole
from app.schemas.audit import AuditRecordOut
from app.services.audit import AuditService

router = APIRouter(prefix="/api/v1/audit", tags=["Audit & Governance Ledger"])


@router.get("", response_model=list[AuditRecordOut], summary="Filterable, sortable Audit log (Custodian/Admin only)")
def list_audit_records(
    action: str | None = Query(default=None),
    actor_id: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    resource_id: str | None = Query(default=None),
    outcome: str | None = Query(default=None),
    sort_by: str = Query(default="at"),
    sort_dir: str = Query(default="desc"),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AuditRecordOut]:
    require_roles(principal, {UserRole.CUSTODIAN, UserRole.ADMIN})
    records = AuditService.list_records(
        db,
        action=action,
        actor_id=actor_id,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        sort_by=sort_by,
        sort_dir=sort_dir,
        limit=limit,
        offset=offset,
    )
    return [
        AuditRecordOut(
            record_id=r.record_id,
            action=r.action,
            actor_id=r.actor_id,
            actor_role=r.actor_role,
            resource_type=r.resource_type,
            resource_id=r.resource_id,
            file_name=r.file_name,
            outcome=r.outcome,
            details=json.loads(r.details_json or "{}"),
            at=r.at,
        )
        for r in records
    ]


@router.get("/export.csv", summary="Download Audit log as CSV")
def export_audit_csv(
    action: str | None = Query(default=None),
    actor_id: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    resource_id: str | None = Query(default=None),
    outcome: str | None = Query(default=None),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    require_roles(principal, {UserRole.CUSTODIAN, UserRole.ADMIN})
    records = AuditService.list_records(
        db,
        action=action,
        actor_id=actor_id,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        limit=1000,
    )
    csv_text = AuditService.export_csv(records)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="tre_audit_log.csv"',
            "Cache-Control": "no-store",
        },
    )
