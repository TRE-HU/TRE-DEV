"""Projects / Workspaces API (TRE-09, Workspace RBAC, Transfer Receipts)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_notification_service
from app.core.database import get_db
from app.core.security import AuthenticatedPrincipal
from app.schemas.governance import (
    ProjectCreate,
    ProjectMemberCreate,
    ProjectMemberOut,
    ProjectOut,
    TransferReceiptOut,
)
from app.services.governance import GovernanceService
from app.services.notifications import AsyncNotificationService

router = APIRouter(prefix="/api/v1/projects", tags=["Workspaces / Projects"])


@router.post("", response_model=ProjectOut, status_code=201, summary="Create a Project / Workspace (TRE-09)")
def create_project(
    body: ProjectCreate,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> ProjectOut:
    svc = GovernanceService(notifications=notifs)
    proj = svc.create_project(db, principal, title=body.title, description=body.description)
    return ProjectOut.model_validate(proj)


@router.get("", response_model=list[ProjectOut], summary="List your accessible Projects / Workspaces")
def list_projects(
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> list[ProjectOut]:
    svc = GovernanceService(notifications=notifs)
    return [ProjectOut.model_validate(p) for p in svc.list_projects(db, principal)]


@router.get("/{project_id}", response_model=ProjectOut, summary="Get a Project / Workspace")
def get_project(
    project_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> ProjectOut:
    svc = GovernanceService(notifications=notifs)
    proj = svc.assert_project_member(db, principal, project_id, allow_custodian_read=True)
    return ProjectOut.model_validate(proj)


@router.post(
    "/{project_id}/members",
    response_model=ProjectMemberOut,
    status_code=201,
    summary="Assign Workspace RBAC role to a team member",
)
def add_member(
    project_id: str,
    body: ProjectMemberCreate,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> ProjectMemberOut:
    svc = GovernanceService(notifications=notifs)
    mem = svc.add_project_member(
        db, principal, project_id, user_id=body.user_id, workspace_role=body.workspace_role
    )
    return ProjectMemberOut.model_validate(mem)


@router.get(
    "/{project_id}/transfer-receipts",
    response_model=list[TransferReceiptOut],
    summary="List Data Transfer Receipts delivered into this workspace inbox",
)
def list_transfer_receipts(
    project_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    notifs: AsyncNotificationService = Depends(get_notification_service),
) -> list[TransferReceiptOut]:
    svc = GovernanceService(notifications=notifs)
    receipts = svc.list_transfer_receipts(db, principal, project_id)
    return [TransferReceiptOut.model_validate(r) for r in receipts]
