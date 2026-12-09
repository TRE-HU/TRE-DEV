"""Outbound Airlock export request & review schemas (UC-10)."""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict

from app.schemas.governance import NotificationOut


class OutboundAirlockCreate(BaseModel):
    dataset_id: str
    view_id: str | None = None
    justification: str
    export_format: str = "csv"


class OutboundAirlockReview(BaseModel):
    decision: str  # approve | reject | revoke
    reason: str | None = None


class OutboundAirlockOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    export_id: str
    project_id: str
    dataset_id: str
    view_id: str | None = None
    requested_by: str
    justification: str
    export_format: str
    status: str
    reviewed_by: str | None = None
    decision_reason: str | None = None
    decided_at: datetime | None = None
    download_count: int
    created_at: datetime


class OutboundAirlockReviewOut(BaseModel):
    export_request: OutboundAirlockOut
    notification: NotificationOut


class OutboundAirlockPreviewOut(BaseModel):
    """What a pending export would release. Only the first rows are shown."""

    export_id: str
    project_id: str
    dataset_id: str
    view_id: str | None = None
    export_format: str
    columns: list[str]
    total_rows: int
    min_cohort_size: int
    below_min_cohort: bool
    rows_shown: int
    rows: list[dict[str, str]]
