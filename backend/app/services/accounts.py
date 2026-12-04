"""Account onboarding, email/invitation verification, institutional review, and profile management."""

from __future__ import annotations

import hashlib
import logging
import re
import secrets
from datetime import timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import (
    DomainValidationError,
    ForbiddenError,
    GoneError,
    NotFoundError,
    StateConflictError,
)
from app.core.security import AuthenticatedPrincipal, require_roles
from app.models.entities import (
    AccountApplication,
    AccountApplicationStatus,
    AccountInvitation,
    User,
    UserRole,
    utcnow,
)
from app.schemas.accounts import (
    AccountApplicationCreate,
    AccountApplicationOut,
    AccountRole,
    ProfileOut,
)
from app.services.audit import AuditService

logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ORCID_RE = re.compile(r"^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$")

ROLE_TO_USER_ROLE: dict[str, UserRole] = {
    "Researcher": UserRole.RESEARCHER,
    "Coordinator": UserRole.COORDINATOR,
    "Custodian": UserRole.CUSTODIAN,
}
USER_ROLE_TO_ACCOUNT_ROLE: dict[str, AccountRole] = {
    UserRole.RESEARCHER.value: "Researcher",
    UserRole.COORDINATOR.value: "Coordinator",
    UserRole.CUSTODIAN.value: "Custodian",
}


def _hash_secret(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _normalize_invitation(code: str) -> str:
    return (code or "").strip().upper()


def _as_utc(dt):
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _serialize_application(app: AccountApplication) -> AccountApplicationOut:
    return AccountApplicationOut(
        applicationId=app.application_id,
        requestedRole=app.requested_role,  # type: ignore[arg-type]
        assignedRole=app.assigned_role if app.assigned_role in ROLE_TO_USER_ROLE else None,  # type: ignore[arg-type]
        status=app.status,  # type: ignore[arg-type]
        emailVerified=bool(app.email_verified),
        institutionVerified=bool(app.institution_verified),
        reason=app.reason,
    )


class AccountService:
    """Manages account onboarding applications, invitations, email verification, and user profiles."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def _find_valid_invitation(
        self,
        db: Session,
        raw_code: str,
        *,
        requested_role: str | None = None,
    ) -> AccountInvitation | None:
        norm = _normalize_invitation(raw_code)
        if not norm:
            return None
        inv = db.scalar(select(AccountInvitation).where(AccountInvitation.code_hash == _hash_secret(norm)))
        if inv is None or inv.is_used:
            return None
        exp = _as_utc(inv.expires_at)
        if exp is not None and exp <= utcnow():
            return None
        if requested_role and inv.allowed_role not in {"Any", requested_role}:
            return None
        return inv

    def check_invitation(self, db: Session, raw_code: str) -> bool:
        return self._find_valid_invitation(db, raw_code) is not None

    def submit_application(
        self,
        db: Session,
        body: AccountApplicationCreate,
    ) -> tuple[AccountApplicationOut, str]:
        """Validate and persist a new account application; returns (application, raw_verification_token)."""
        field_errors: dict[str, str] = {}
        full_name = body.fullName.strip()
        email = body.email.strip().lower()
        organization = body.organization.strip()
        department = body.department.strip()
        position = body.position.strip()
        country = body.country.strip()
        affiliation = body.affiliation.strip()
        orcid = (body.orcid or "").strip() or None
        interests = (body.interests or "").strip() or None
        invitation = (body.invitation or "").strip() or None

        if not full_name:
            field_errors["fullName"] = "Full name is required."
        if not email or not EMAIL_RE.match(email):
            field_errors["email"] = "Enter a valid institutional email address."
        if not organization:
            field_errors["organization"] = "Organization is required."
        if not department:
            field_errors["department"] = "Department is required."
        if not position:
            field_errors["position"] = "Position is required."
        if not country:
            field_errors["country"] = "Country is required."
        if not affiliation:
            field_errors["affiliation"] = "Institutional affiliation is required."
        if not body.consent:
            field_errors["consent"] = "You must confirm consent before submitting."
        if orcid and not ORCID_RE.match(orcid):
            field_errors["orcid"] = "Enter a valid ORCID (0000-0000-0000-0000)."

        inv_record: AccountInvitation | None = None
        if body.requestedRole == "Custodian":
            if not invitation:
                field_errors["invitation"] = "Custodian applications require an authorized invitation code."
            else:
                inv_record = self._find_valid_invitation(db, invitation, requested_role="Custodian")
                if inv_record is None:
                    field_errors["invitation"] = "This invitation is invalid, expired, or unavailable."
        elif body.requestedRole == "Coordinator" and invitation:
            inv_record = self._find_valid_invitation(db, invitation, requested_role="Coordinator")
            if inv_record is None:
                field_errors["invitation"] = "This invitation is invalid, expired, or unavailable."

        if field_errors:
            raise DomainValidationError("Account application validation failed", field_errors=field_errors)

        # Reject duplicate active user or open application for same email
        existing_user = db.scalar(select(User).where(User.email == email))
        if existing_user is not None:
            raise StateConflictError("An account with this institutional email already exists.")
        existing_app = db.scalar(
            select(AccountApplication).where(
                AccountApplication.email == email,
                AccountApplication.status.in_(
                    [
                        AccountApplicationStatus.PENDING_EMAIL.value,
                        AccountApplicationStatus.PENDING_INSTITUTIONAL_REVIEW.value,
                        AccountApplicationStatus.APPROVED.value,
                    ]
                ),
            )
        )
        if existing_app is not None:
            raise StateConflictError("An active application for this email already exists.")

        raw_token = secrets.token_urlsafe(32)
        expires_at = utcnow() + timedelta(hours=self.settings.verification_token_expire_hours)

        app = AccountApplication(
            requested_role=body.requestedRole,
            status=AccountApplicationStatus.PENDING_EMAIL.value,
            full_name=full_name,
            email=email,
            organization=organization,
            department=department,
            position=position,
            country=country,
            affiliation=affiliation,
            interests=interests if body.requestedRole == "Researcher" else None,
            orcid=orcid if body.requestedRole == "Researcher" else None,
            invitation_code_hash=inv_record.code_hash if inv_record else None,
            consent=True,
            email_verified=False,
            institution_verified=False,
            verification_token_hash=_hash_secret(raw_token),
            verification_expires_at=expires_at,
        )
        db.add(app)
        db.flush()

        AuditService.record(
            db,
            action="account_application_submitted",
            actor_id=f"applicant:{app.application_id}",
            actor_role="unknown",
            resource_type="account_application",
            resource_id=app.application_id,
            details={
                "requested_role": app.requested_role,
                "organization": app.organization,
                "new_state": app.status,
            },
        )
        db.commit()
        db.refresh(app)
        if self.settings.auth_mode == "dev_stub":
            logger.info(
                "Dev account verification link for %s: /account/verify?token=%s",
                app.email,
                raw_token,
            )
        return _serialize_application(app), raw_token

    def get_application(self, db: Session, application_id: str) -> AccountApplicationOut:
        app = db.get(AccountApplication, application_id)
        if app is None:
            raise NotFoundError(f"AccountApplication '{application_id}' not found")
        return _serialize_application(app)

    def resend_verification(self, db: Session, application_id: str) -> str:
        app = db.get(AccountApplication, application_id)
        if app is None:
            raise NotFoundError(f"AccountApplication '{application_id}' not found")
        if app.status != AccountApplicationStatus.PENDING_EMAIL.value or app.email_verified:
            raise StateConflictError("Verification email can only be resent while pending email verification.")

        raw_token = secrets.token_urlsafe(32)
        app.verification_token_hash = _hash_secret(raw_token)
        app.verification_expires_at = utcnow() + timedelta(hours=self.settings.verification_token_expire_hours)
        AuditService.record(
            db,
            action="account_verification_resent",
            actor_id=f"applicant:{app.application_id}",
            actor_role="unknown",
            resource_type="account_application",
            resource_id=app.application_id,
            details={"status": app.status},
        )
        db.commit()
        if self.settings.auth_mode == "dev_stub":
            logger.info(
                "Dev verification link resent for %s: /account/verify?token=%s",
                app.email,
                raw_token,
            )
        return raw_token

    def verify_email(self, db: Session, raw_token: str) -> AccountApplicationOut:
        token = (raw_token or "").strip()
        if not token:
            raise GoneError("This verification link is invalid or expired.")

        app = db.scalar(
            select(AccountApplication).where(
                AccountApplication.verification_token_hash == _hash_secret(token)
            )
        )
        if app is None or app.email_verified:
            raise GoneError("This verification link is invalid or expired.")

        exp = _as_utc(app.verification_expires_at)
        if exp is not None and exp <= utcnow():
            raise GoneError("This verification link is invalid or expired.")

        previous = app.status
        app.email_verified = True
        app.verification_token_hash = None  # Single-use token; prevents replay
        app.verification_expires_at = None
        if app.status == AccountApplicationStatus.PENDING_EMAIL.value:
            app.status = AccountApplicationStatus.PENDING_INSTITUTIONAL_REVIEW.value

        AuditService.record(
            db,
            action="account_email_verified",
            actor_id=f"applicant:{app.application_id}",
            actor_role="unknown",
            resource_type="account_application",
            resource_id=app.application_id,
            details={"previous_state": previous, "new_state": app.status},
        )
        db.commit()
        db.refresh(app)
        return _serialize_application(app)

    def review_application(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        application_id: str,
        *,
        decision: str,
        reason: str | None = None,
        assigned_role: AccountRole | None = None,
    ) -> AccountApplicationOut:
        """Custodian/Admin reviews verified account application and provisions the User on approval."""
        require_roles(principal, {UserRole.CUSTODIAN, UserRole.ADMIN})
        app = db.get(AccountApplication, application_id)
        if app is None:
            raise NotFoundError(f"AccountApplication '{application_id}' not found")

        clean_reason = (reason or "").strip() or None
        previous = app.status

        if decision == "approve":
            if app.status != AccountApplicationStatus.PENDING_INSTITUTIONAL_REVIEW.value:
                raise StateConflictError(
                    f"Application must be PendingInstitutionalReview to approve (current: '{app.status}')"
                )
            final_role = assigned_role or app.requested_role
            app.assigned_role = final_role
            app.institution_verified = True
            app.status = AccountApplicationStatus.APPROVED.value
            app.reason = clean_reason
            app.reviewed_by = principal.user_id

            # Consume invitation if one was bound
            if app.invitation_code_hash:
                inv = db.scalar(
                    select(AccountInvitation).where(AccountInvitation.code_hash == app.invitation_code_hash)
                )
                if inv is not None:
                    inv.is_used = True

            # Provision or activate User account
            user = db.scalar(select(User).where(User.email == app.email))
            if user is None:
                user = User(
                    name=app.full_name,
                    email=app.email,
                    role=ROLE_TO_USER_ROLE[final_role].value,
                    site=app.organization,
                    organization=app.organization,
                    department=app.department,
                    position=app.position,
                    email_verified=app.email_verified,
                    institution_verified=True,
                    is_active=True,
                )
                db.add(user)
            else:
                user.role = ROLE_TO_USER_ROLE[final_role].value
                user.organization = app.organization
                user.department = app.department
                user.position = app.position
                user.email_verified = True
                user.institution_verified = True
                user.is_active = True

            action = "account_application_approved"
        elif decision == "reject":
            if not clean_reason:
                raise DomainValidationError(
                    "Rejecting an account application requires a reason.",
                    field_errors={"reason": "Enter a rejection reason."},
                )
            app.status = AccountApplicationStatus.REJECTED.value
            app.reason = clean_reason
            app.reviewed_by = principal.user_id
            action = "account_application_rejected"
        elif decision == "suspend":
            if not clean_reason:
                raise DomainValidationError(
                    "Suspending an account requires a reason.",
                    field_errors={"reason": "Enter a suspension reason."},
                )
            app.status = AccountApplicationStatus.SUSPENDED.value
            app.reason = clean_reason
            app.reviewed_by = principal.user_id
            user = db.scalar(select(User).where(User.email == app.email))
            if user is not None:
                user.is_active = False
            action = "account_application_suspended"
        else:
            raise DomainValidationError(f"Unsupported account decision '{decision}'")

        AuditService.record(
            db,
            action=action,
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="account_application",
            resource_id=app.application_id,
            details={
                "previous_state": previous,
                "new_state": app.status,
                "assigned_role": app.assigned_role,
                "reason": clean_reason,
            },
        )
        db.commit()
        db.refresh(app)
        return _serialize_application(app)

    def get_profile(self, db: Session, principal: AuthenticatedPrincipal) -> ProfileOut:
        user = db.get(User, principal.user_id)
        if user is None:
            raise NotFoundError("Authenticated user profile not found")
        mapped_role = USER_ROLE_TO_ACCOUNT_ROLE.get(user.role)
        if mapped_role is None:
            raise ForbiddenError("This account has no supported TRE profile workspace.")
        return ProfileOut(
            fullName=user.name,
            email=user.email,
            organization=user.organization or user.site or "",
            department=user.department or "",
            position=user.position or "",
            assignedRole=mapped_role,
            emailVerified=bool(user.email_verified),
            institutionVerified=bool(user.institution_verified),
        )

    def update_profile(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        department: str,
        position: str,
    ) -> ProfileOut:
        user = db.get(User, principal.user_id)
        if user is None:
            raise NotFoundError("Authenticated user profile not found")
        mapped_role = USER_ROLE_TO_ACCOUNT_ROLE.get(user.role)
        if mapped_role is None:
            raise ForbiddenError("This account has no supported TRE profile workspace.")

        clean_dept = (department or "").strip()
        clean_pos = (position or "").strip()
        field_errors: dict[str, str] = {}
        if len(clean_dept) > 200:
            field_errors["department"] = "Department must be 200 characters or fewer."
        if len(clean_pos) > 200:
            field_errors["position"] = "Position must be 200 characters or fewer."
        if field_errors:
            raise DomainValidationError("Profile validation failed", field_errors=field_errors)

        user.department = clean_dept
        user.position = clean_pos
        AuditService.record(
            db,
            action="account_profile_updated",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="user",
            resource_id=user.user_id,
            details={"department": clean_dept, "position": clean_pos},
        )
        db.commit()
        db.refresh(user)
        return self.get_profile(db, principal)
