"""Data Access Request (DAR) Governance API (UC-6 Request Access, UC-7 Custodian Review)."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_notification_service
from app.core.database import get_db
from app.core.security import AuthenticatedPrincipal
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
    return AccessRequestOut.model_validate(req)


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
    return [AccessRequestOut.model_validate(r) for r in reqs]


@router.get("/queue", response_model=list[AccessRequestOut], summary="Custodian review queue (S-09)")
def review_queue(
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> list[AccessRequestOut]:
    svc = GovernanceService(notifications=notifs)
    return [AccessRequestOut.model_validate(r) for r in svc.list_review_queue(db, principal)]


@router.post("/{request_id}/start-review", response_model=AccessRequestOut, summary="Custodian claims DAR (InReview)")
def start_review(
    request_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> AccessRequestOut:
    svc = GovernanceService(notifications=notifs)
    return AccessRequestOut.model_validate(svc.start_review(db, principal, request_id))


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
    )
    background_tasks.add_task(
        notifs.send_webhook_best_effort,
        notif.notification_id,
        notif.user_id,
        notif.event_type,
        notif.message,
    )
    return AccessReviewResponse(
        access_request=AccessRequestOut.model_validate(req),
        transfer_receipt=TransferReceiptOut.model_validate(receipt) if receipt else None,
        notification=NotificationOut.model_validate(notif),
    )
