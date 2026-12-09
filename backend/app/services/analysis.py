"""Analysis module: UC-8 Explore & Cohort Builder + UC-9 Create Charts (bar, line, scatter, pie)."""

from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import (
    DomainValidationError,
    ForbiddenError,
    NotFoundError,
    StateConflictError,
)
from app.core.security import AuthenticatedPrincipal
from app.models.entities import (
    AnalysisView,
    ChartSpec,
    Dataset,
    DatasetStatus,
    FieldDefinition,
    NotificationRecord,
)
from app.services.audit import AuditService
from app.services.governance import GovernanceService
from app.services.notifications import AsyncNotificationService, NotificationDispatcher
from app.services.storage import ObjectStorage

ALLOWED_CHART_TYPES: set[str] = {"bar", "line", "scatter", "pie"}
ALLOWED_FILTER_OPS: set[str] = {"eq", "ne", "gt", "gte", "lt", "lte", "in", "contains", "is_empty", "not_empty"}
ALLOWED_AGGREGATIONS: set[str] = {"count", "avg", "sum", "min", "max"}


@dataclass(frozen=True)
class FilterClause:
    field: str
    op: str
    value: Any = None


def _to_float(val: Any) -> float | None:
    try:
        return float(str(val).strip())
    except (ValueError, TypeError):
        return None


def _to_comparable_date(val: Any) -> date | None:
    text = str(val or "").strip()
    if not text:
        return None
    if len(text) >= 10 and text[4:5] == "-" and text[7:8] == "-":
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        return None


_BOOL_TRUE = {"yes", "true", "1"}
_BOOL_FALSE = {"no", "false", "0"}


def _eq_values(raw_lower: str, target_lower: str) -> bool:
    if raw_lower == target_lower:
        return True
    if target_lower in _BOOL_TRUE and raw_lower in _BOOL_TRUE:
        return True
    if target_lower in _BOOL_FALSE and raw_lower in _BOOL_FALSE:
        return True
    return False


def match_clause(row: dict[str, str], clause: FilterClause) -> bool:
    raw = (row.get(clause.field) or "").strip()
    op = clause.op.lower()
    if op not in ALLOWED_FILTER_OPS:
        raise DomainValidationError(f"Unsupported filter operator '{clause.op}'")
    if op == "is_empty":
        return raw == ""
    if op == "not_empty":
        return raw != ""
    if op == "eq":
        return _eq_values(raw.lower(), str(clause.value).strip().lower())
    if op == "ne":
        return not _eq_values(raw.lower(), str(clause.value).strip().lower())
    if op == "contains":
        return str(clause.value).strip().lower() in raw.lower()
    if op == "in":
        items = clause.value if isinstance(clause.value, list) else [clause.value]
        targets = {str(x).strip().lower() for x in items}
        return raw.lower() in targets

    # Ordered comparisons (gt, gte, lt, lte): numeric first, then ISO date fallback
    left_num = _to_float(raw)
    right_num = _to_float(clause.value)
    if left_num is not None and right_num is not None:
        left_cmp: Any = left_num
        right_cmp: Any = right_num
    else:
        left_dt = _to_comparable_date(raw)
        right_dt = _to_comparable_date(clause.value)
        if left_dt is None or right_dt is None:
            return False
        left_cmp = left_dt
        right_cmp = right_dt

    if op == "gt":
        return left_cmp > right_cmp
    if op == "gte":
        return left_cmp >= right_cmp
    if op == "lt":
        return left_cmp < right_cmp
    return left_cmp <= right_cmp


def apply_row_filters(
    rows: list[dict[str, str]],
    clauses: list[FilterClause],
    logic: str = "AND",
) -> list[dict[str, str]]:
    """Evaluate multi-clause AND/OR cohort filters safely without dynamic eval."""
    if not clauses:
        return list(rows)
    mode = (logic or "AND").strip().upper()
    if mode not in {"AND", "OR"}:
        raise DomainValidationError("filter_logic must be 'AND' or 'OR'")

    matched: list[dict[str, str]] = []
    for row in rows:
        if mode == "AND":
            if all(match_clause(row, c) for c in clauses):
                matched.append(row)
        else:
            if any(match_clause(row, c) for c in clauses):
                matched.append(row)
    return matched


def validate_chart_type(chart_type: str) -> str:
    """Pure validator for UC-9 / S3-UT-05 & S3-UT-06."""
    norm = (chart_type or "").strip().lower()
    if norm not in ALLOWED_CHART_TYPES:
        raise DomainValidationError(
            f"Unsupported chart type '{chart_type}'. Allowed types: {sorted(ALLOWED_CHART_TYPES)}"
        )
    return norm


def build_chart_series(
    rows: list[dict[str, str]],
    *,
    chart_type: str,
    x_field: str,
    y_field: str | None = None,
    aggregation: str = "count",
    min_cohort_size: int = 1,
) -> dict[str, Any]:
    """Compute bar/line/scatter/pie chart payload with optional min-cohort-size suppression."""
    ctype = validate_chart_type(chart_type)
    agg = (aggregation or "count").strip().lower()
    if agg not in ALLOWED_AGGREGATIONS:
        raise DomainValidationError(f"Unsupported aggregation '{aggregation}'")

    if ctype == "scatter":
        if not y_field:
            raise DomainValidationError("Scatter chart requires both x_field and y_field")
        if 0 < len(rows) < min_cohort_size:
            return {"chart_type": ctype, "suppressed": True, "points": [], "reason": f"Cohort below min size {min_cohort_size}"}
        points = []
        for r in rows:
            xv = _to_float(r.get(x_field))
            yv = _to_float(r.get(y_field))
            if xv is not None and yv is not None:
                points.append({"x": xv, "y": yv})
        return {"chart_type": ctype, "suppressed": False, "x_field": x_field, "y_field": y_field, "points": points}

    # Grouped series for bar, line, pie
    groups: dict[str, list[dict[str, str]]] = defaultdict(list)
    for r in rows:
        key = (r.get(x_field) or "(blank)").strip() or "(blank)"
        groups[key].append(r)

    series: list[dict[str, Any]] = []
    suppressed_buckets = 0
    for key in sorted(groups.keys()):
        bucket = groups[key]
        if len(bucket) < min_cohort_size:
            suppressed_buckets += 1
            continue
        if agg == "count" or not y_field:
            value: float = float(len(bucket))
        else:
            nums = [n for n in (_to_float(r.get(y_field)) for r in bucket) if n is not None]
            if not nums:
                value = 0.0
            elif agg == "sum":
                value = round(sum(nums), 4)
            elif agg == "avg":
                value = round(sum(nums) / len(nums), 4)
            elif agg == "min":
                value = min(nums)
            else:
                value = max(nums)
        series.append({"label": key, "value": value, "count": len(bucket)})

    return {
        "chart_type": ctype,
        "x_field": x_field,
        "y_field": y_field,
        "aggregation": agg,
        "suppressed_buckets": suppressed_buckets,
        "series": series,
    }


class AnalysisService:
    """Implements UC-8 Explore/Cohort Builder and UC-9 Create Chart."""

    def __init__(
        self,
        storage: ObjectStorage,
        governance: GovernanceService | None = None,
        notifications: NotificationDispatcher | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.storage = storage
        self.notifications = notifications or AsyncNotificationService()
        self.governance = governance or GovernanceService(notifications=self.notifications)
        self.settings = settings or get_settings()

    def _authorize_and_load_analysis_dataset(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        project_id: str,
        dataset_id: str,
    ) -> Dataset:
        # 1. Workspace membership (prevents cross-project IDOR S3-SEC-01)
        self.governance.assert_project_data_access(db, principal, project_id)

        # 2. Approved AccessRequest (S3-UT-01 / S3-IT-04)
        approved = self.governance.get_approved_request(db, project_id=project_id, dataset_id=dataset_id)
        if approved is None:
            raise ForbiddenError("Explore rejected: no approved AccessRequest for this project and dataset")

        # 2b. Data-use terms accepted, when the agreement is switched on
        self.governance.assert_data_use_accepted(db, principal, project_id, dataset_id, self.settings)

        # 3. Dataset must be AnalysisReady with an analysis_object_id (S3-IT-05)
        ds = db.get(Dataset, dataset_id)
        if ds is None:
            raise NotFoundError(f"Dataset '{dataset_id}' not found")
        if ds.status != DatasetStatus.ANALYSIS_READY.value or not ds.analysis_object_id:
            raise StateConflictError(
                f"Explore rejected: dataset is not AnalysisReady (current state: '{ds.status}')"
            )
        return ds

    def _read_analysis_rows(self, ds: Dataset) -> tuple[list[str], list[dict[str, str]]]:
        """A5 Dataset.readAnalysisObject() — strictly reads analysis_object_id, NEVER origin_object_id."""
        assert ds.analysis_object_id is not None
        raw = self.storage.get(ds.analysis_object_id).decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(raw))
        headers = list(reader.fieldnames or [])
        return headers, list(reader)

    def _parse_filters(self, raw_filters: list[dict[str, Any]]) -> list[FilterClause]:
        clauses: list[FilterClause] = []
        for item in raw_filters:
            fld = (item.get("field") or "").strip()
            op = (item.get("op") or "eq").strip().lower()
            if not fld:
                raise DomainValidationError("Filter clause requires a non-empty field name")
            if op not in ALLOWED_FILTER_OPS:
                raise DomainValidationError(f"Unsupported filter operator '{op}'")
            clauses.append(FilterClause(field=fld, op=op, value=item.get("value")))
        return clauses

    def create_and_preview_view(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        project_id: str,
        dataset_id: str,
        selected_columns: list[str],
        row_filters: list[dict[str, Any]] | None = None,
        filter_logic: str = "AND",
        name: str = "Explore view",
        visibility: str = "private",
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[AnalysisView, dict[str, Any], NotificationRecord]:
        """UC-8 Explore / Cohort Builder: validates access, blocks identifiers, returns table preview + audit + async notify."""
        ds = self._authorize_and_load_analysis_dataset(db, principal, project_id, dataset_id)

        # Boundary checks (S3-UT-03)
        if not selected_columns:
            raise DomainValidationError("At least one column must be selected for Explore")
        if limit < 1 or limit > self.settings.max_explore_rows:
            raise DomainValidationError(f"Row limit must be between 1 and {self.settings.max_explore_rows}")
        if offset < 0:
            raise DomainValidationError("Row offset must be >= 0")

        vis = (visibility or "private").strip().lower()
        if vis not in {"private", "internal"}:
            raise DomainValidationError("Cohort visibility must be 'private' or 'internal'")

        headers, all_rows = self._read_analysis_rows(ds)
        header_set = set(headers)
        field_map = {
            f.field_name: f
            for f in db.scalars(select(FieldDefinition).where(FieldDefinition.dataset_id == ds.dataset_id)).all()
        }

        # Server-side identifier block (UC-8 Alt 3, S3-UT-02, S3-IT-06)
        clean_cols: list[str] = []
        for col in selected_columns:
            cname = (col or "").strip()
            fdef = field_map.get(cname)
            if fdef is not None and fdef.is_identifier:
                raise DomainValidationError(
                    f"Column '{cname}' is marked as an identifier and cannot be selected in Explore"
                )
            if cname not in header_set:
                raise DomainValidationError(f"Column '{cname}' is not available in the analysis dataset")
            if cname not in clean_cols:
                clean_cols.append(cname)

        clauses = self._parse_filters(row_filters or [])
        for c in clauses:
            fdef = field_map.get(c.field)
            if fdef is not None and (fdef.is_identifier or not fdef.cohort_filter_enabled):
                raise DomainValidationError(
                    f"Column '{c.field}' cannot be used as a filter in Cohort Builder / Explore"
                )
            if c.field not in header_set:
                raise DomainValidationError(f"Filter column '{c.field}' is not available in the analysis dataset")

        filtered_rows = apply_row_filters(all_rows, clauses, logic=filter_logic)
        matched_count = len(filtered_rows)

        # Privacy suppression when non-zero cohort is smaller than min_cohort_size
        suppressed = 0 < matched_count < ds.min_cohort_size
        if suppressed:
            page_rows: list[dict[str, str]] = []
            notice = f"Cohort count ({matched_count}) is below minimum threshold ({ds.min_cohort_size}); rows suppressed."
        elif matched_count == 0:
            page_rows = []
            notice = "No rows match these filters."
        else:
            sliced = filtered_rows[offset : offset + limit]
            page_rows = [{c: r.get(c, "") for c in clean_cols} for r in sliced]
            notice = None

        view = AnalysisView(
            project_id=project_id,
            dataset_id=dataset_id,
            created_by=principal.user_id,
            name=(name or "Explore view").strip(),
            visibility=vis,
            selected_columns_json=json.dumps(clean_cols),
            row_filters_json=json.dumps([{"field": c.field, "op": c.op, "value": c.value} for c in clauses]),
            filter_logic=(filter_logic or "AND").strip().upper(),
            matched_row_count=matched_count,
        )
        db.add(view)
        db.flush()

        AuditService.record(
            db,
            action="explored",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="analysis_view",
            resource_id=view.view_id,
            details={
                "project_id": project_id,
                "dataset_id": dataset_id,
                "selected_columns": clean_cols,
                "matched_row_count": matched_count,
            },
        )
        notif = self.notifications.notify(
            db,
            principal.user_id,
            "view_ready",
            f"Analysis view '{view.name}' ({view.view_id}) is ready with {matched_count} matched row(s).",
        )
        db.commit()
        db.refresh(view)
        db.refresh(notif)

        preview = {
            "view_id": view.view_id,
            "project_id": project_id,
            "dataset_id": dataset_id,
            "name": view.name,
            "visibility": view.visibility,
            "selected_columns": clean_cols,
            "total_dataset_rows": len(all_rows),
            "matched_row_count": matched_count,
            "suppressed": suppressed,
            "notice": notice,
            "rows": page_rows,
        }
        return view, preview, notif

    def list_views(
        self, db: Session, principal: AuthenticatedPrincipal, project_id: str
    ) -> list[AnalysisView]:
        self.governance.assert_project_data_access(db, principal, project_id)
        stmt = (
            select(AnalysisView)
            .where(AnalysisView.project_id == project_id)
            .order_by(desc(AnalysisView.created_at))
        )
        return list(db.scalars(stmt).all())

    def get_view_rows(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        project_id: str,
        view_id: str,
        page: int = 1,
        page_size: int = 25,
    ) -> dict[str, Any]:
        """Serve paginated rows from a saved authoritative AnalysisView without creating duplicate views."""
        if page < 1:
            raise DomainValidationError("page must be >= 1")
        if page_size < 1 or page_size > self.settings.max_explore_rows:
            raise DomainValidationError(f"pageSize must be between 1 and {self.settings.max_explore_rows}")

        self.governance.assert_project_data_access(db, principal, project_id)
        view = db.get(AnalysisView, view_id)
        if view is None or view.project_id != project_id:
            raise NotFoundError(f"AnalysisView '{view_id}' not found in project '{project_id}'")

        ds = self._authorize_and_load_analysis_dataset(db, principal, project_id, view.dataset_id)
        _, all_rows = self._read_analysis_rows(ds)
        cols = json.loads(view.selected_columns_json)
        clauses = self._parse_filters(json.loads(view.row_filters_json))
        filtered_rows = apply_row_filters(all_rows, clauses, logic=view.filter_logic)
        matched_count = len(filtered_rows)
        suppressed = 0 < matched_count < ds.min_cohort_size
        if suppressed:
            return {
                "items": [],
                "total": 0,
                "page": page,
                "pageSize": page_size,
                "suppressed": True,
            }
        offset = (page - 1) * page_size
        sliced = filtered_rows[offset : offset + page_size]
        page_rows = [{c: r.get(c, "") for c in cols} for r in sliced]
        return {
            "items": page_rows,
            "total": matched_count,
            "page": page,
            "pageSize": page_size,
            "suppressed": False,
        }

    def create_chart(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        project_id: str,
        view_id: str,
        chart_type: str,
        x_field: str,
        y_field: str | None = None,
        aggregation: str = "count",
        title: str = "",
    ) -> tuple[ChartSpec, dict[str, Any]]:
        """UC-9 Create chart bound strictly to the server-side authoritative AnalysisView (A08 S3-SEC-02)."""
        self.governance.assert_project_data_access(db, principal, project_id)

        view = db.get(AnalysisView, view_id)
        if view is None or view.project_id != project_id:
            raise NotFoundError(f"AnalysisView '{view_id}' not found in project '{project_id}'")

        # Re-verify approval & AnalysisReady at chart time
        ds = self._authorize_and_load_analysis_dataset(db, principal, project_id, view.dataset_id)

        ctype = validate_chart_type(chart_type)
        # Authoritative column check — client cannot reference columns outside server-side AnalysisView (S3-SEC-02)
        view_cols = set(json.loads(view.selected_columns_json))
        if x_field not in view_cols:
            raise DomainValidationError(
                f"Tampered or unavailable x_field '{x_field}': must be in current AnalysisView columns"
            )
        if y_field and y_field not in view_cols:
            raise DomainValidationError(
                f"Tampered or unavailable y_field '{y_field}': must be in current AnalysisView columns"
            )

        _, all_rows = self._read_analysis_rows(ds)
        clauses = self._parse_filters(json.loads(view.row_filters_json))
        filtered_rows = apply_row_filters(all_rows, clauses, logic=view.filter_logic)

        data = build_chart_series(
            filtered_rows,
            chart_type=ctype,
            x_field=x_field,
            y_field=y_field,
            aggregation=aggregation,
            min_cohort_size=ds.min_cohort_size,
        )

        spec = ChartSpec(
            view_id=view.view_id,
            project_id=project_id,
            created_by=principal.user_id,
            chart_type=ctype,
            x_field=x_field,
            y_field=y_field,
            aggregation=(aggregation or "count").strip().lower(),
            title=(title or f"{ctype.title()} chart of {x_field}").strip(),
        )
        db.add(spec)
        db.flush()

        AuditService.record(
            db,
            action="chart_created",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="chart",
            resource_id=spec.chart_id,
            details={"view_id": view.view_id, "chart_type": ctype, "x_field": x_field, "y_field": y_field},
        )
        db.commit()
        db.refresh(spec)
        return spec, data

    def list_charts(
        self, db: Session, principal: AuthenticatedPrincipal, project_id: str, view_id: str
    ) -> list[ChartSpec]:
        self.governance.assert_project_data_access(db, principal, project_id)
        return list(
            db.scalars(
                select(ChartSpec)
                .where(ChartSpec.project_id == project_id, ChartSpec.view_id == view_id)
                .order_by(desc(ChartSpec.created_at))
            ).all()
        )
