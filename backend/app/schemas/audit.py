"""Audit Ledger & Platform Metrics API schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel


class AuditRecordOut(BaseModel):
    record_id: str
    action: str
    actor_id: str
    actor_role: str
    resource_type: str
    resource_id: str | None = None
    file_name: str | None = None
    outcome: str
    details: dict[str, Any]
    at: datetime


class PlatformMetricsOut(BaseModel):
    environment: str
    datasets_total: int
    datasets_analysis_ready: int
    projects_total: int
    access_requests_pending: int
    access_requests_approved: int
    analysis_views_total: int
    outbound_airlock_pending: int
    audit_events_total: int
