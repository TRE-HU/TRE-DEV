"""Explore / Cohort Builder (UC-8) and Chart (UC-9) schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict


class FilterClauseIn(BaseModel):
    field: str
    op: str = "eq"
    value: Any = None


class ExploreViewCreate(BaseModel):
    dataset_id: str
    name: str = "Explore view"
    visibility: str = "private"
    selected_columns: list[str]
    row_filters: list[FilterClauseIn] = []
    filter_logic: str = "AND"
    limit: int = 100
    offset: int = 0


class AnalysisViewOut(BaseModel):
    view_id: str
    project_id: str
    dataset_id: str
    created_by: str
    name: str
    visibility: str
    selected_columns: list[str]
    row_filters: list[dict[str, Any]]
    filter_logic: str
    matched_row_count: int
    created_at: datetime


class ExplorePreviewOut(BaseModel):
    view_id: str
    project_id: str
    dataset_id: str
    name: str
    visibility: str
    selected_columns: list[str]
    total_dataset_rows: int
    matched_row_count: int
    suppressed: bool
    notice: str | None = None
    rows: list[dict[str, str]]


class ViewRowsPageOut(BaseModel):
    items: list[dict[str, str]]
    total: int
    page: int
    pageSize: int
    suppressed: bool = False


class ChartCreate(BaseModel):
    chart_type: str  # bar | line | scatter | pie
    x_field: str
    y_field: str | None = None
    aggregation: str = "count"
    title: str = ""


class ChartSpecOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    chart_id: str
    view_id: str
    project_id: str
    created_by: str
    chart_type: str
    x_field: str
    y_field: str | None = None
    aggregation: str
    title: str
    created_at: datetime


class ChartResponse(BaseModel):
    spec: ChartSpecOut
    data: dict[str, Any]
