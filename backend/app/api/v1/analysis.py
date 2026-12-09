"""Explore / Cohort Builder (UC-8) and Chart Visualisations (UC-9) API."""

from __future__ import annotations

import json

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user, get_notification_service, get_storage
from app.core.config import Settings
from app.core.database import get_db
from app.core.security import AuthenticatedPrincipal
from app.schemas.analysis import (
    AnalysisViewOut,
    ChartCreate,
    ChartResponse,
    ChartSpecOut,
    ExplorePreviewOut,
    ExploreViewCreate,
    ViewRowsPageOut,
)
from app.services.analysis import AnalysisService
from app.services.notifications import AsyncNotificationService
from app.services.storage import ObjectStorage

router = APIRouter(prefix="/api/v1/projects/{project_id}", tags=["Cohort Builder, Explore & Charts"])


@router.post(
    "/views",
    response_model=ExplorePreviewOut,
    status_code=201,
    summary="UC-8 Explore analysis dataset / Cohort Builder query",
)
def create_explore_view(
    project_id: str,
    body: ExploreViewCreate,
    background_tasks: BackgroundTasks,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    notifs: AsyncNotificationService = Depends(get_notification_service),
    settings: Settings = Depends(get_app_settings),
) -> ExplorePreviewOut:
    svc = AnalysisService(storage=storage, notifications=notifs, settings=settings)
    _view, preview, notif = svc.create_and_preview_view(
        db,
        principal,
        project_id=project_id,
        dataset_id=body.dataset_id,
        selected_columns=body.selected_columns,
        row_filters=[c.model_dump() for c in body.row_filters],
        filter_logic=body.filter_logic,
        name=body.name,
        visibility=body.visibility,
        limit=body.limit,
        offset=body.offset,
    )
    background_tasks.add_task(
        notifs.send_webhook_best_effort,
        notif.notification_id,
        notif.user_id,
        notif.event_type,
        notif.message,
    )
    return ExplorePreviewOut(**preview)


@router.get("/views", response_model=list[AnalysisViewOut], summary="List saved AnalysisViews / Cohorts in a Project")
def list_explore_views(
    project_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> list[AnalysisViewOut]:
    svc = AnalysisService(storage=storage)
    views = svc.list_views(db, principal, project_id)
    return [
        AnalysisViewOut(
            view_id=v.view_id,
            project_id=v.project_id,
            dataset_id=v.dataset_id,
            created_by=v.created_by,
            name=v.name,
            visibility=v.visibility,
            selected_columns=json.loads(v.selected_columns_json),
            row_filters=json.loads(v.row_filters_json),
            filter_logic=v.filter_logic,
            matched_row_count=v.matched_row_count,
            created_at=v.created_at,
        )
        for v in views
    ]


@router.get(
    "/views/{view_id}/rows",
    response_model=ViewRowsPageOut,
    summary="Paginate rows from an existing authoritative AnalysisView without recreating it",
)
def get_view_rows(
    project_id: str,
    view_id: str,
    page: int = Query(default=1, ge=1),
    pageSize: int = Query(default=25, ge=1, le=500),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    settings: Settings = Depends(get_app_settings),
) -> ViewRowsPageOut:
    svc = AnalysisService(storage=storage, settings=settings)
    return ViewRowsPageOut(
        **svc.get_view_rows(
            db,
            principal,
            project_id=project_id,
            view_id=view_id,
            page=page,
            page_size=pageSize,
        )
    )


@router.post(
    "/views/{view_id}/charts",
    response_model=ChartResponse,
    status_code=201,
    summary="UC-9 Create chart (bar, line, scatter, pie) from authoritative AnalysisView",
)
def create_chart(
    project_id: str,
    view_id: str,
    body: ChartCreate,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    settings: Settings = Depends(get_app_settings),
) -> ChartResponse:
    svc = AnalysisService(storage=storage, settings=settings)
    spec, data = svc.create_chart(
        db,
        principal,
        project_id=project_id,
        view_id=view_id,
        chart_type=body.chart_type,
        x_field=body.x_field,
        y_field=body.y_field,
        aggregation=body.aggregation,
        title=body.title,
    )
    return ChartResponse(spec=ChartSpecOut.model_validate(spec), data=data)


@router.get("/views/{view_id}/charts", response_model=list[ChartSpecOut], summary="List saved charts for an AnalysisView")
def list_charts(
    project_id: str,
    view_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> list[ChartSpecOut]:
    svc = AnalysisService(storage=storage)
    specs = svc.list_charts(db, principal, project_id, view_id)
    return [ChartSpecOut.model_validate(s) for s in specs]
