"""Seed staging/local demo personas matching the team charter, prototype, and test plan."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.entities import User, UserRole

DEMO_USERS = [
    {
        "user_id": "user-kamau",
        "name": "Dr. Amina Kamau",
        "email": "amina.kamau@hospital.ke",
        "role": UserRole.COORDINATOR.value,
        "site": "Kisumu",
    },
    {
        "user_id": "user-kang",
        "name": "Dr. Ezer Kang",
        "email": "ezer.kang@howard.edu",
        "role": UserRole.RESEARCHER.value,
        "site": "Howard University",
    },
    {
        "user_id": "user-researcher-b",
        "name": "Dr. Linnea Osei",
        "email": "linnea.osei@research.example",
        "role": UserRole.RESEARCHER.value,
        "site": "Accra",
    },
    {
        "user_id": "user-okoro",
        "name": "Daniel Okoro",
        "email": "daniel.okoro@nih.example",
        "role": UserRole.CUSTODIAN.value,
        "site": "Data Governance Office",
    },
    {
        "user_id": "user-admin",
        "name": "TRE Platform Admin",
        "email": "admin@globalhealthtre.org",
        "role": UserRole.ADMIN.value,
        "site": "Global Health TRE",
    },
]


def seed_demo_users(db: Session) -> list[User]:
    users: list[User] = []
    for data in DEMO_USERS:
        existing = db.get(User, data["user_id"])
        if existing is None:
            existing = User(**data)
            db.add(existing)
        users.append(existing)
    db.commit()
    return users
