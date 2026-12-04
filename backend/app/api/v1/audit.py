"""Audit Ledger, Scoped Activity Histories & Receipt Verification API."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import AuthenticatedPrincipal, require_roles
from app.models.entities import UserRole
from app.schemas.audit import ActivityPageOut, AuditRecordOut, ReceiptOut
from app.services.audit import AuditService

router = APIRouter(prefix="/api/v1", tags=["Audit & Governance Ledger"])


@router.get("/audit", response_model=list[AuditRecordOut], summary="Filterable, sortable Audit log (Custodian/Admin only)")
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


@router.get("/audit/export.csv", summary="Download Audit log as CSV")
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


@router.get(
    "/coordinator/datasets/{dataset_id}/activity",
    response_model=ActivityPageOut,
    response_model_exclude_none=True,
    summary="Scoped activity history for a coordinator's dataset",
)
def dataset_activity(
    dataset_id: str,
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=10, ge=1, le=100),
    q: str = Query(default=""),
    action: str = Query(default=""),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActivityPageOut:
    return ActivityPageOut(
        **AuditService.list_scoped_activity(
            db,
            principal,
            scope_kind="dataset",
            scope_id=dataset_id,
            page=page,
            page_size=pageSize,
            search=q,
            action=action,
        )
    )


@router.get(
    "/projects/{project_id}/activity",
    response_model=ActivityPageOut,
    response_model_exclude_none=True,
    summary="Scoped activity history for a project workspace",
)
def project_activity(
    project_id: str,
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=10, ge=1, le=100),
    q: str = Query(default=""),
    action: str = Query(default=""),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActivityPageOut:
    return ActivityPageOut(
        **AuditService.list_scoped_activity(
            db,
            principal,
            scope_kind="project",
            scope_id=project_id,
            page=page,
            page_size=pageSize,
            search=q,
            action=action,
        )
    )


@router.get(
    "/custodian/access-requests/{request_id}/history",
    response_model=ActivityPageOut,
    response_model_exclude_none=True,
    summary="Scoped governance history for a Data Access Request",
)
def access_request_history(
    request_id: str,
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=10, ge=1, le=100),
    q: str = Query(default=""),
    action: str = Query(default=""),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActivityPageOut:
    return ActivityPageOut(
        **AuditService.list_scoped_activity(
            db,
            principal,
            scope_kind="request",
            scope_id=request_id,
            page=page,
            page_size=pageSize,
            search=q,
            action=action,
        )
    )


@router.get(
    "/me/activity",
    response_model=ActivityPageOut,
    response_model_exclude_none=True,
    summary="Current user's personal activity history",
)
def my_activity(
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=10, ge=1, le=100),
    q: str = Query(default=""),
    action: str = Query(default=""),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActivityPageOut:
    return ActivityPageOut(
        **AuditService.list_scoped_activity(
            db,
            principal,
            scope_kind="personal",
            page=page,
            page_size=pageSize,
            search=q,
            action=action,
        )
    )


@router.get(
    "/me/download-history",
    response_model=ActivityPageOut,
    response_model_exclude_none=True,
    summary="Current user's governed download & export history",
)
def my_download_history(
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=10, ge=1, le=100),
    q: str = Query(default=""),
    action: str = Query(default=""),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActivityPageOut:
    return ActivityPageOut(
        **AuditService.list_scoped_activity(
            db,
            principal,
            scope_kind="downloads",
            page=page,
            page_size=pageSize,
            search=q,
            action=action,
        )
    )


@router.get(
    "/audit-receipts/{reference}",
    response_model=ReceiptOut,
    response_model_exclude_none=True,
    summary="Verify a scoped audit receipt reference against the append-only ledger",
)
def verify_audit_receipt(
    reference: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReceiptOut:
    return ReceiptOut(**AuditService.verify_receipt(db, principal, reference))
