"""UC-10 Direct Gated Download (Prototype S-12) + Outbound Airlock Export Review API."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user, get_notification_service, get_storage
from app.core.config import Settings
from app.core.database import get_db
from app.core.security import AuthenticatedPrincipal
from app.schemas.airlock import (
    OutboundAirlockCreate,
    OutboundAirlockOut,
    OutboundAirlockPreviewOut,
    OutboundAirlockReview,
    OutboundAirlockReviewOut,
)
from app.schemas.governance import NotificationOut
from app.services.airlock import OutboundAirlockService
from app.services.notifications import AsyncNotificationService
from app.services.storage import ObjectStorage

router = APIRouter(prefix="/api/v1", tags=["Outbound Airlock & Gated Downloads"])


@router.get(
    "/projects/{project_id}/datasets/{dataset_id}/download",
    summary="UC-10 Direct approval-gated download of de-identified analysis dataset (Prototype S-12)",
)
def download_gated_analysis(
    project_id: str,
    dataset_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    settings: Settings = Depends(get_app_settings),
) -> Response:
    svc = OutboundAirlockService(storage=storage, settings=settings)
    payload = svc.download_gated_analysis_dataset(
        db, principal, project_id=project_id, dataset_id=dataset_id
    )
    return Response(
        content=payload.data,
        media_type=payload.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{payload.file_name}"',
            "X-TRE-Object-SHA256": payload.sha256,
            "X-Audit-Receipt": payload.audit_receipt,
            "Cache-Control": "no-store",
        },
    )


@router.post(
    "/projects/{project_id}/airlock/exports",
    response_model=OutboundAirlockOut,
    status_code=201,
    summary="Outbound Airlock: submit export request for Custodian approval",
)
def request_outbound_export(
    project_id: str,
    body: OutboundAirlockCreate,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    settings: Settings = Depends(get_app_settings),
) -> OutboundAirlockOut:
    svc = OutboundAirlockService(storage=storage, settings=settings)
    rec = svc.request_outbound_export(
        db,
        principal,
        project_id=project_id,
        dataset_id=body.dataset_id,
        justification=body.justification,
        view_id=body.view_id,
        export_format=body.export_format,
    )
    return OutboundAirlockOut.model_validate(rec)


@router.get(
    "/airlock/exports",
    response_model=list[OutboundAirlockOut],
    summary="List Outbound Airlock requests (Custodians see queue; Researchers see own project requests)",
)
def list_outbound_exports(
    project_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    settings: Settings = Depends(get_app_settings),
) -> list[OutboundAirlockOut]:
    svc = OutboundAirlockService(storage=storage, settings=settings)
    recs = svc.list_outbound_exports(db, principal, project_id=project_id, status=status)
    return [OutboundAirlockOut.model_validate(r) for r in recs]


@router.get(
    "/airlock/exports/{export_id}/preview",
    response_model=OutboundAirlockPreviewOut,
    summary="UC-10 Custodian preview of a pending export: columns, row count and the first 20 rows",
)
def preview_outbound_export(
    export_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> OutboundAirlockPreviewOut:
    svc = OutboundAirlockService(storage=storage)
    return OutboundAirlockPreviewOut(**svc.preview_outbound_export(db, principal, export_id))


@router.post(
    "/airlock/exports/{export_id}/review",
    response_model=OutboundAirlockReviewOut,
    summary="Custodian approves, rejects, or revokes an Outbound Airlock export request",
)
def review_outbound_export(
    export_id: str,
    body: OutboundAirlockReview,
    background_tasks: BackgroundTasks,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    notifs: AsyncNotificationService = Depends(get_notification_service),
    settings: Settings = Depends(get_app_settings),
) -> OutboundAirlockReviewOut:
    svc = OutboundAirlockService(storage=storage, notifications=notifs, settings=settings)
    rec, notif = svc.review_outbound_export(
        db, principal, export_id, decision=body.decision, reason=body.reason
    )
    background_tasks.add_task(
        notifs.send_webhook_best_effort,
        notif.notification_id,
        notif.user_id,
        notif.event_type,
        notif.message,
    )
    return OutboundAirlockReviewOut(
        export_request=OutboundAirlockOut.model_validate(rec),
        notification=NotificationOut.model_validate(notif),
    )


@router.get(
    "/airlock/exports/{export_id}/download",
    summary="Download approved Outbound Airlock artifact (re-checks approval at request time)",
)
def download_outbound_export(
    export_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    settings: Settings = Depends(get_app_settings),
) -> Response:
    svc = OutboundAirlockService(storage=storage, settings=settings)
    payload = svc.download_outbound_export(db, principal, export_id)
    return Response(
        content=payload.data,
        media_type=payload.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{payload.file_name}"',
            "X-TRE-Object-SHA256": payload.sha256,
            "X-Audit-Receipt": payload.audit_receipt,
            "Cache-Control": "no-store",
        },
    )
