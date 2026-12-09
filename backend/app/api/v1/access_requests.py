"""Data Access Request (DAR) Governance API (UC-6 Request Access, UC-7 Custodian Review)."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_notification_service
from app.core.database import get_db
from app.core.security import AuthenticatedPrincipal
from app.models.entities import AccessRequest, AuditRecord, Dataset, Project, User
from app.schemas.governance import (
    AccessRequestCreate,
    AccessRequestOut,
    AccessReviewDecision,
    AccessReviewResponse,
    NotificationOut,
    TransferReceiptOut,
)
from app.services.governance import GovernanceService
from app.services.notifications import AsyncNotificationService

router = APIRouter(prefix="/api/v1/access-requests", tags=["Data Access Requests (DAR)"])

DECISION_AUDIT_ACTIONS = ("access_approved", "access_denied", "access_revoked")


def _serialize_access_requests(db: Session, reqs: list[AccessRequest]) -> list[AccessRequestOut]:
    if not reqs:
        return []
    user_ids = {r.requester_id for r in reqs}
    users = {
        u.user_id: u
        for u in db.scalars(select(User).where(User.user_id.in_(user_ids))).all()
    }
    projects = {
        p.project_id: p
        for p in db.scalars(select(Project).where(Project.project_id.in_({r.project_id for r in reqs}))).all()
    }
    datasets = {
        d.dataset_id: d
        for d in db.scalars(select(Dataset).where(Dataset.dataset_id.in_({r.dataset_id for r in reqs}))).all()
    }
    req_ids = [r.request_id for r in reqs]
    decision_refs: dict[str, str] = {}
    audit_rows = db.scalars(
        select(AuditRecord)
        .where(
            AuditRecord.resource_type == "access_request",
            AuditRecord.resource_id.in_(req_ids),
            AuditRecord.action.in_(DECISION_AUDIT_ACTIONS),
        )
        .order_by(desc(AuditRecord.at))
    ).all()
    for row in audit_rows:
        if row.resource_id and row.resource_id not in decision_refs:
            decision_refs[row.resource_id] = row.record_id

    out: list[AccessRequestOut] = []
    for r in reqs:
        item = AccessRequestOut.model_validate(r)
        user = users.get(r.requester_id)
        if user is not None:
            item.requester_name = user.name
            item.requester_institution = user.organization or user.site or None
        project = projects.get(r.project_id)
        dataset = datasets.get(r.dataset_id)
        item.project_title = project.title if project is not None else None
        item.dataset_title = dataset.title if dataset is not None else None
        item.decision_audit_reference = decision_refs.get(r.request_id)
        out.append(item)
    return out


def _serialize_one(db: Session, req: AccessRequest) -> AccessRequestOut:
    return _serialize_access_requests(db, [req])[0]


@router.post("", response_model=AccessRequestOut, status_code=201, summary="UC-6 Submit project-scoped DAR")
def submit_access_request(
    body: AccessRequestCreate,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> AccessRequestOut:
    svc = GovernanceService(notifications=notifs)
    req = svc.submit_access_request(
        db,
        principal,
        project_id=body.project_id,
        dataset_id=body.dataset_id,
        purpose=body.purpose,
        benefit=body.benefit,
        download_requested=body.download_requested,
    )
    return _serialize_one(db, req)


@router.get("", response_model=list[AccessRequestOut], summary="List visible Data Access Requests")
def list_access_requests(
    project_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> list[AccessRequestOut]:
    svc = GovernanceService(notifications=notifs)
    reqs = svc.list_access_requests(db, principal, project_id=project_id, status=status)
    return _serialize_access_requests(db, reqs)


@router.get("/queue", response_model=list[AccessRequestOut], summary="Custodian review queue (S-09)")
def review_queue(
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> list[AccessRequestOut]:
    svc = GovernanceService(notifications=notifs)
    return _serialize_access_requests(db, svc.list_review_queue(db, principal))


@router.get("/{request_id}", response_model=AccessRequestOut, summary="Get one Data Access Request")
def get_access_request(
    request_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> AccessRequestOut:
    svc = GovernanceService(notifications=notifs)
    return _serialize_one(db, svc.get_access_request(db, principal, request_id))


@router.post("/{request_id}/start-review", response_model=AccessRequestOut, summary="Custodian claims DAR (InReview)")
def start_review(
    request_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> AccessRequestOut:
    svc = GovernanceService(notifications=notifs)
    return _serialize_one(db, svc.start_review(db, principal, request_id))


@router.post(
    "/{request_id}/review",
    response_model=AccessReviewResponse,
    summary="UC-7 Custodian approve, deny (reason required), or revoke DAR",
)
def review_access_request(
    request_id: str,
    body: AccessReviewDecision,
    background_tasks: BackgroundTasks,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> AccessReviewResponse:
    svc = GovernanceService(notifications=notifs)
    req, receipt, notif = svc.review_access_request(
        db,
        principal,
        request_id,
        decision=body.decision,
        reason=body.reason,
        download_allowed=body.download_allowed,
        approved_until=body.approved_until,
    )
    background_tasks.add_task(
        notifs.send_webhook_best_effort,
        notif.notification_id,
        notif.user_id,
        notif.event_type,
        notif.message,
    )
    return AccessReviewResponse(
        access_request=_serialize_one(db, req),
        transfer_receipt=TransferReceiptOut.model_validate(receipt) if receipt else None,
        notification=NotificationOut.model_validate(notif),
    )
