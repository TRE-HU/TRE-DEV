"""Async NotificationService (A4/A7 open-arrowhead async delivery; never blocks HTTP decision responses)."""

from __future__ import annotations

import logging
from typing import Protocol

import httpx
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.entities import NotificationRecord

logger = logging.getLogger(__name__)


class NotificationDispatcher(Protocol):
    def notify(self, db: Session, user_id: str, event_type: str, message: str) -> NotificationRecord: ...


class AsyncNotificationService:
    """Persists notification immediately in outbox and optionally dispatches async HTTPS webhook."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.dispatched_events: list[dict[str, str]] = []

    def notify(self, db: Session, user_id: str, event_type: str, message: str) -> NotificationRecord:
        rec = NotificationRecord(
            user_id=user_id,
            event_type=event_type,
            message=message,
            delivery_status="queued",
        )
        db.add(rec)
        db.flush()
        self.dispatched_events.append(
            {"notification_id": rec.notification_id, "user_id": user_id, "event_type": event_type, "message": message}
        )
        return rec

    def send_webhook_best_effort(self, notification_id: str, user_id: str, event_type: str, message: str) -> None:
        """Intended for FastAPI BackgroundTasks so review/explore HTTP responses never wait on email/webhook."""
        url = self.settings.notification_webhook_url
        if not url:
            return
        if self.settings.require_https_externals and not url.startswith("https://"):
            logger.warning("Skipping non-HTTPS notification webhook %s", url)
            return
        try:
            httpx.post(
                url,
                json={"notification_id": notification_id, "user_id": user_id, "event_type": event_type, "message": message},
                timeout=3.0,
            )
        except Exception as exc:  # pragma: no cover - network failure must not break core flows
            logger.warning("Async notification webhook failed: %s", exc)

    @staticmethod
    def list_for_user(db: Session, user_id: str, limit: int = 50) -> list[NotificationRecord]:
        stmt = (
            select(NotificationRecord)
            .where(NotificationRecord.user_id == user_id)
            .order_by(desc(NotificationRecord.created_at))
            .limit(min(max(1, limit), 200))
        )
        return list(db.scalars(stmt).all())
