"""Seed staging/local demo personas matching the team charter, prototype, and test plan."""

from __future__ import annotations

import hashlib

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import AccountInvitation, User, UserRole

DEMO_USERS = [
    {
        "user_id": "user-kamau",
        "name": "Dr. Amina Kamau",
        "email": "amina.kamau@hospital.ke",
        "role": UserRole.COORDINATOR.value,
        "site": "Kisumu",
        "organization": "Kisumu County Referral Hospital",
        "department": "Clinical Research & Data Management",
        "position": "Site Data Coordinator",
        "email_verified": True,
        "institution_verified": True,
    },
    {
        "user_id": "user-kang",
        "name": "Dr. Ezer Kang",
        "email": "ezer.kang@howard.edu",
        "role": UserRole.RESEARCHER.value,
        "site": "Howard University",
        "organization": "Howard University",
        "department": "Department of Psychology & Global Health",
        "position": "Principal Investigator",
        "email_verified": True,
        "institution_verified": True,
    },
    {
        "user_id": "user-researcher-b",
        "name": "Dr. Linnea Osei",
        "email": "linnea.osei@research.example",
        "role": UserRole.RESEARCHER.value,
        "site": "Accra",
        "organization": "West Africa Clinical Research Centre",
        "department": "Epidemiology",
        "position": "Senior Biostatistician",
        "email_verified": True,
        "institution_verified": True,
    },
    {
        "user_id": "user-okoro",
        "name": "Daniel Okoro",
        "email": "daniel.okoro@nih.example",
        "role": UserRole.CUSTODIAN.value,
        "site": "Data Governance Office",
        "organization": "Global Health Data Governance Office",
        "department": "Data Access & Compliance",
        "position": "Data Custodian",
        "email_verified": True,
        "institution_verified": True,
    },
    {
        "user_id": "user-admin",
        "name": "TRE Platform Admin",
        "email": "admin@globalhealthtre.org",
        "role": UserRole.ADMIN.value,
        "site": "Global Health TRE",
        "organization": "Global Health TRE Operations",
        "department": "Platform Security",
        "position": "Platform Administrator",
        "email_verified": True,
        "institution_verified": True,
    },
]

DEV_INVITATIONS = [
    ("TRE-DEV-CUSTODIAN", "Custodian", "Global Health Data Governance Office"),
    ("TRE-DEV-COORDINATOR", "Coordinator", "Kisumu County Referral Hospital"),
]


def seed_demo_users(db: Session) -> list[User]:
    users: list[User] = []
    for data in DEMO_USERS:
        existing = db.get(User, data["user_id"])
        if existing is None:
            existing = User(**data)
            db.add(existing)
        else:
            if not existing.organization:
                existing.organization = data["organization"]
            if not existing.department:
                existing.department = data["department"]
            if not existing.position:
                existing.position = data["position"]
        users.append(existing)

    for raw_code, allowed_role, org in DEV_INVITATIONS:
        code_hash = hashlib.sha256(raw_code.strip().upper().encode("utf-8")).hexdigest()
        inv = db.scalar(select(AccountInvitation).where(AccountInvitation.code_hash == code_hash))
        if inv is None:
            db.add(
                AccountInvitation(
                    code_hash=code_hash,
                    allowed_role=allowed_role,
                    organization=org,
                    is_used=False,
                )
            )
    db.commit()
    return users
