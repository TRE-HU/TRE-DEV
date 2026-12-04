"""Audit Ledger, Scoped Activity, Receipt Verification & Platform Metrics API schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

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


class ActivityEventOut(BaseModel):
    id: str
    at: datetime
    action: str
    resource: str
    actor: str | None = None
    role: Literal["Researcher", "Coordinator", "Custodian"] | None = None
    outcome: str | None = None
    previousState: str | None = None
    newState: str | None = None
    auditReference: str | None = None
    simulated: Literal[False] = False


class ActivityPageOut(BaseModel):
    items: list[ActivityEventOut]
    total: int
    page: int
    pageSize: int


class ReceiptOut(BaseModel):
    reference: str
    status: Literal["Confirmed", "Unverified"]
    at: datetime | None = None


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
