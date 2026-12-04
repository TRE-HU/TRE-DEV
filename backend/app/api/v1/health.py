"""Health endpoint (TRE-16) and Platform Metrics API."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user
from app.core.config import Settings
from app.core.database import get_db
from app.core.security import AuthenticatedPrincipal
from app.models.entities import (
    AccessRequest,
    AccessRequestStatus,
    AnalysisView,
    AuditRecord,
    Dataset,
    DatasetStatus,
    OutboundAirlockRequest,
    OutboundAirlockStatus,
    Project,
)
from app.schemas.audit import PlatformMetricsOut

router = APIRouter(tags=["Health & Metrics"])


@router.get("/health", summary="Liveness & readiness check")
def health(settings: Settings = Depends(get_app_settings)) -> dict[str, str]:
    return {
        "status": "ok",
        "service": "global-health-tre-api",
        "environment": settings.environment,
        "version": settings.app_version,
        "git_sha": settings.git_sha,
    }


@router.get("/api/v1/metrics", response_model=PlatformMetricsOut, summary="Platform governance metrics")
def metrics(
    db: Session = Depends(get_db),
    _user: AuthenticatedPrincipal = Depends(get_current_user),
    settings: Settings = Depends(get_app_settings),
) -> PlatformMetricsOut:
    return PlatformMetricsOut(
        environment=settings.environment,
        datasets_total=db.scalar(select(func.count(Dataset.dataset_id))) or 0,
        datasets_analysis_ready=db.scalar(
            select(func.count(Dataset.dataset_id)).where(Dataset.status == DatasetStatus.ANALYSIS_READY.value)
        )
        or 0,
        projects_total=db.scalar(select(func.count(Project.project_id))) or 0,
        access_requests_pending=db.scalar(
            select(func.count(AccessRequest.request_id)).where(
                AccessRequest.status.in_([AccessRequestStatus.SUBMITTED.value, AccessRequestStatus.IN_REVIEW.value])
            )
        )
        or 0,
        access_requests_approved=db.scalar(
            select(func.count(AccessRequest.request_id)).where(
                AccessRequest.status == AccessRequestStatus.APPROVED.value
            )
        )
        or 0,
        analysis_views_total=db.scalar(select(func.count(AnalysisView.view_id))) or 0,
        outbound_airlock_pending=db.scalar(
            select(func.count(OutboundAirlockRequest.export_id)).where(
                OutboundAirlockRequest.status == OutboundAirlockStatus.PENDING.value
            )
        )
        or 0,
        audit_events_total=db.scalar(select(func.count(AuditRecord.record_id))) or 0,
    )
