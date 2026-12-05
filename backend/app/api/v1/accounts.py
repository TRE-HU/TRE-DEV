"""Account onboarding applications, verification, invitations, and self-service profile API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user
from app.core.config import Settings
from app.core.database import get_db
from app.core.rate_limit import enforce_rate_limit
from app.core.security import AuthenticatedPrincipal
from app.schemas.accounts import (
    AccountApplicationCreate,
    AccountApplicationOut,
    AccountApplicationReview,
    EmailVerificationRequest,
    InvitationCheckOut,
    InvitationCheckRequest,
    ProfileOut,
    ProfileUpdateRequest,
)
from app.services.accounts import AccountService

router = APIRouter(prefix="/api/v1", tags=["Account Onboarding & Profile"])


@router.post(
    "/account-applications",
    response_model=AccountApplicationOut,
    response_model_exclude_none=True,
    status_code=201,
    summary="Submit a new TRE account application",
)
def create_account_application(
    body: AccountApplicationCreate,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AccountApplicationOut:
    enforce_rate_limit(request, settings, scope="account_apply")
    svc = AccountService(settings=settings)
    app_out, raw_token = svc.submit_application(db, body)
    if settings.auth_mode == "dev_stub" and settings.environment.lower() != "prod":
        response.headers["X-TRE-Dev-Verification-Token"] = raw_token
    return app_out


@router.get(
    "/account-applications/{application_id}",
    response_model=AccountApplicationOut,
    response_model_exclude_none=True,
    summary="Check status of an account application (safe non-PII envelope)",
)
def get_account_application(
    application_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AccountApplicationOut:
    svc = AccountService(settings=settings)
    return svc.get_application(db, application_id)


@router.post(
    "/account-applications/{application_id}/resend",
    status_code=204,
    response_class=Response,
    summary="Resend email verification link for a PendingEmail application",
)
def resend_account_verification(
    application_id: str,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> Response:
    enforce_rate_limit(request, settings, scope="account_resend")
    svc = AccountService(settings=settings)
    raw_token = svc.resend_verification(db, application_id)
    resp = Response(status_code=204)
    if settings.auth_mode == "dev_stub" and settings.environment.lower() != "prod":
        resp.headers["X-TRE-Dev-Verification-Token"] = raw_token
    return resp


@router.post(
    "/account-applications/{application_id}/review",
    response_model=AccountApplicationOut,
    response_model_exclude_none=True,
    summary="Custodian/Admin review of an account application (approve/reject/suspend)",
)
def review_account_application(
    application_id: str,
    body: AccountApplicationReview,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AccountApplicationOut:
    svc = AccountService(settings=settings)
    return svc.review_application(
        db,
        principal,
        application_id,
        decision=body.decision,
        reason=body.reason,
        assigned_role=body.assignedRole,
    )


@router.post(
    "/account/email-verification",
    response_model=AccountApplicationOut,
    response_model_exclude_none=True,
    summary="Verify institutional email using a single-use verification token",
)
def verify_account_email(
    body: EmailVerificationRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> AccountApplicationOut:
    enforce_rate_limit(request, settings, scope="account_verify")
    svc = AccountService(settings=settings)
    return svc.verify_email(db, body.token)


@router.post(
    "/account/invitations/check",
    response_model=InvitationCheckOut,
    summary="Validate a sponsor or governance invitation code",
)
def check_account_invitation(
    body: InvitationCheckRequest,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> InvitationCheckOut:
    enforce_rate_limit(request, settings, scope="account_invite_check")
    svc = AccountService(settings=settings)
    return InvitationCheckOut(eligible=svc.check_invitation(db, body.invitation))


@router.get(
    "/account/profile",
    response_model=ProfileOut,
    summary="Get current authenticated user's institutional profile",
)
def get_account_profile(
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> ProfileOut:
    svc = AccountService(settings=settings)
    return svc.get_profile(db, principal)


@router.patch(
    "/account/profile",
    response_model=ProfileOut,
    summary="Update current authenticated user's department and position",
)
def update_account_profile(
    body: ProfileUpdateRequest,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> ProfileOut:
    svc = AccountService(settings=settings)
    return svc.update_profile(
        db,
        principal,
        department=body.department,
        position=body.position,
    )
