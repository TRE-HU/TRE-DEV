"""Sprint 3 test suite: S3-UT-01..08, S3-IT-01..08, S3-SEC-01..05, S3-PT-01, Cohort Builder, Outbound Airlock & Audit CSV."""

from __future__ import annotations

import pytest

from app.core.exceptions import DomainValidationError
from app.models.entities import AccessRequest, AccessRequestStatus
from app.services.airlock import check_download_gate
from app.services.analysis import FilterClause, apply_row_filters, validate_chart_type
from app.services.audit import AuditService
from tests.conftest import KISUMU_RAW_CSV, prepare_dataset


def _setup_ready_approved_workspace(client, tokens, *, download_allowed: bool = True):
    up = client.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Kisumu Study Ready"},
        files={"file": ("kisumu.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    ds_id = up.json()["dataset_id"]
    prepare_dataset(client, tokens["coordinator"], ds_id)
    proc = client.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"])
    assert proc.status_code == 200
    proj = client.post("/api/v1/projects", headers=tokens["researcher"], json={"title": "Kang Workspace"})
    proj_id = proj.json()["project_id"]
    dar = client.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={
            "project_id": proj_id,
            "dataset_id": ds_id,
            "purpose": "Explore PHQ-9 & viral load suppression",
            "benefit": "Improve mental health care at Kisumu clinics",
        },
    )
    req_id = dar.json()["request_id"]
    rev = client.post(
        f"/api/v1/access-requests/{req_id}/review",
        headers=tokens["custodian"],
        json={"decision": "approve", "download_allowed": download_allowed},
    )
    assert rev.status_code == 200
    return ds_id, proj_id, req_id, proc.json()


# -------------------- S3 UNIT (WHITE BOX) --------------------


def test_s3_ut_04_05_06_07_08_filters_charts_and_download_gate():
    """S3-UT-04 (multi-clause AND/OR + 0-row boundary), S3-UT-05/06 (chart types), S3-UT-07/08 (download gate)."""
    rows = [
        {"sex": "F", "age": "50", "vl_suppressed": "No"},
        {"sex": "F", "age": "30", "vl_suppressed": "Yes"},
        {"sex": "M", "age": "62", "vl_suppressed": "No"},
    ]
    and_match = apply_row_filters(
        rows,
        [FilterClause("sex", "eq", "F"), FilterClause("age", "gte", 40)],
        logic="AND",
    )
    assert len(and_match) == 1

    or_match = apply_row_filters(
        rows,
        [FilterClause("sex", "eq", "M"), FilterClause("vl_suppressed", "eq", "Yes")],
        logic="OR",
    )
    assert len(or_match) == 2

    zero_match = apply_row_filters(rows, [FilterClause("age", "gt", 120)], logic="AND")
    assert zero_match == []

    for ctype in ("bar", "line", "scatter", "pie"):
        assert validate_chart_type(ctype) == ctype
    with pytest.raises(DomainValidationError):
        validate_chart_type("heatmap")

    assert not check_download_gate(None)
    assert not check_download_gate(
        AccessRequest(status=AccessRequestStatus.APPROVED.value, download_allowed=False)
    )
    assert not check_download_gate(
        AccessRequest(status=AccessRequestStatus.DENIED.value, download_allowed=True)
    )
    assert check_download_gate(
        AccessRequest(status=AccessRequestStatus.APPROVED.value, download_allowed=True)
    )


# -------------------- S3 INTEGRATION, COHORT BUILDER, CHARTS, SECURITY --------------------


def test_s3_explore_cohort_charts_and_security(test_env, tokens):
    """Covers S3-UT-01..03, S3-IT-01/03/04/05/06/07, S3-SEC-01/02/03."""
    c = test_env["client"]
    ds_id, proj_id, _req_id, ds_detail = _setup_ready_approved_workspace(c, tokens, download_allowed=True)

    # S3-IT-04: Unapproved dataset in project -> 403
    up_unapproved = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Unapproved Checked Only"},
        files={"file": ("raw2.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    ds2_id = up_unapproved.json()["dataset_id"]
    unapp_explore = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={"dataset_id": ds2_id, "selected_columns": ["age"]},
    )
    assert unapp_explore.status_code == 403

    # S3-IT-05: Approved DAR on dataset still Checked (not AnalysisReady) -> 409 StateConflict
    dar2 = c.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={"project_id": proj_id, "dataset_id": ds2_id, "purpose": "P", "benefit": "B"},
    )
    c.post(
        f"/api/v1/access-requests/{dar2.json()['request_id']}/review",
        headers=tokens["custodian"],
        json={"decision": "approve"},
    )
    not_ready = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={"dataset_id": ds2_id, "selected_columns": ["age"]},
    )
    assert not_ready.status_code == 409

    # S3-UT-02 & S3-IT-06: Identifier column rejected in Explore (422)
    id_col = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={"dataset_id": ds_id, "selected_columns": ["participant_name", "age"]},
    )
    assert id_col.status_code == 422
    assert "identifier" in id_col.json()["error"]["message"].lower()

    # S3-UT-03: Boundary 0 selected columns -> 422
    zero_cols = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={"dataset_id": ds_id, "selected_columns": []},
    )
    assert zero_cols.status_code == 422

    # S3-IT-03: Happy path Explore + multi-clause Cohort Builder filter
    view_resp = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={
            "dataset_id": ds_id,
            "name": "Female Adults Cohort",
            "visibility": "internal",
            "selected_columns": ["patient_id", "sex", "age", "vl_suppressed", "phq9_total", "phq9_severity"],
            "row_filters": [
                {"field": "sex", "op": "eq", "value": "F"},
                {"field": "age", "op": "gte", "value": 30},
            ],
            "filter_logic": "AND",
        },
    )
    assert view_resp.status_code == 201, view_resp.text
    vbody = view_resp.json()
    view_id = vbody["view_id"]
    assert vbody["matched_row_count"] == 4
    assert all(r["sex"] == "F" for r in vbody["rows"])
    # Security headers present (A02:2025)
    assert view_resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert view_resp.headers.get("Cache-Control") == "no-store"

    # TRE-19 / S3-UT-04: Empty filter results -> 201 with 0 rows + friendly notice
    empty_view = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={
            "dataset_id": ds_id,
            "selected_columns": ["age"],
            "row_filters": [{"field": "age", "op": "gt", "value": 200}],
        },
    )
    assert empty_view.status_code == 201
    assert empty_view.json()["matched_row_count"] == 0
    assert "No rows match" in empty_view.json()["notice"]

    # min_cohort_size privacy suppression
    c.patch(
        f"/api/v1/datasets/{ds_id}/governance",
        headers=tokens["custodian"],
        json={"min_cohort_size": 3},
    )
    small_cohort = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={
            "dataset_id": ds_id,
            "selected_columns": ["sex", "age"],
            "row_filters": [{"field": "sex", "op": "eq", "value": "M"}],
        },
    )
    assert small_cohort.status_code == 201
    assert small_cohort.json()["suppressed"] is True
    assert small_cohort.json()["rows"] == []
    # Reset min_cohort_size back to 1
    c.patch(f"/api/v1/datasets/{ds_id}/governance", headers=tokens["custodian"], json={"min_cohort_size": 1})

    # S3-IT-07: Create bar and scatter charts from authoritative view
    bar_chart = c.post(
        f"/api/v1/projects/{proj_id}/views/{view_id}/charts",
        headers=tokens["researcher"],
        json={"chart_type": "bar", "x_field": "phq9_severity", "y_field": "phq9_total", "aggregation": "avg"},
    )
    assert bar_chart.status_code == 201, bar_chart.text
    assert len(bar_chart.json()["data"]["series"]) >= 1

    scatter = c.post(
        f"/api/v1/projects/{proj_id}/views/{view_id}/charts",
        headers=tokens["researcher"],
        json={"chart_type": "scatter", "x_field": "age", "y_field": "phq9_total"},
    )
    assert scatter.status_code == 201
    assert len(scatter.json()["data"]["points"]) == 4

    # Unsupported chart type -> 422
    bad_chart = c.post(
        f"/api/v1/projects/{proj_id}/views/{view_id}/charts",
        headers=tokens["researcher"],
        json={"chart_type": "heatmap", "x_field": "sex"},
    )
    assert bad_chart.status_code == 422

    # S3-SEC-02 (A08): Tampered column not in server-side AnalysisView -> 422
    tampered_chart = c.post(
        f"/api/v1/projects/{proj_id}/views/{view_id}/charts",
        headers=tokens["researcher"],
        json={"chart_type": "bar", "x_field": "cd4_count"},
    )
    assert tampered_chart.status_code == 422

    # S3-SEC-01 & S3-PT-01 (A01 Cross-project IDOR): Researcher B cannot explore or chart Kang's project!
    idor_views = c.get(f"/api/v1/projects/{proj_id}/views", headers=tokens["researcher_b"])
    assert idor_views.status_code == 403
    idor_explore = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher_b"],
        json={"dataset_id": ds_id, "selected_columns": ["age"]},
    )
    assert idor_explore.status_code == 403

    # Contributor workspace role cannot interactively explore
    c.post(
        f"/api/v1/projects/{proj_id}/members",
        headers=tokens["researcher"],
        json={"user_id": "user-researcher-b", "workspace_role": "contributor"},
    )
    contrib_explore = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher_b"],
        json={"dataset_id": ds_id, "selected_columns": ["age"]},
    )
    assert contrib_explore.status_code == 403


# -------------------- S3 UC-10 DIRECT GATED DOWNLOAD + OUTBOUND AIRLOCK + AUDIT CSV --------------------


def test_s3_gated_download_outbound_airlock_revocation_and_audit_csv(test_env, tokens):
    """Covers S3-IT-02, S3-IT-08, S3-SEC-05 (revocation at request time), S3-PT-01, Outbound Airlock & Audit CSV."""
    c = test_env["client"]
    ds_id, proj_id, req_id, _ = _setup_ready_approved_workspace(c, tokens, download_allowed=True)

    # Path A: Direct MVP gated download (Prototype S-12) succeeds & contains zero PII
    dl = c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/download", headers=tokens["researcher"])
    assert dl.status_code == 200
    assert "Wanjiku Oloo" not in dl.text
    assert "phq9_severity" in dl.text.splitlines()[0]

    # S3-PT-01 (A01): Researcher B direct download attempt -> 403, no bytes
    idor_dl = c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/download", headers=tokens["researcher_b"])
    assert idor_dl.status_code == 403
    assert "KSM-0001" not in idor_dl.text

    # Path B: Outbound Airlock request -> Custodian approves -> Researcher downloads filtered view
    view = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={
            "dataset_id": ds_id,
            "selected_columns": ["patient_id", "phq9_total", "phq9_severity"],
            "row_filters": [{"field": "phq9_severity", "op": "eq", "value": "Moderately severe"}],
        },
    )
    view_id = view.json()["view_id"]

    exp_req = c.post(
        f"/api/v1/projects/{proj_id}/airlock/exports",
        headers=tokens["researcher"],
        json={"dataset_id": ds_id, "view_id": view_id, "justification": "Table 2 for manuscript", "export_format": "csv"},
    )
    assert exp_req.status_code == 201
    export_id = exp_req.json()["export_id"]

    # Cannot download while Pending -> 403
    assert c.get(f"/api/v1/airlock/exports/{export_id}/download", headers=tokens["researcher"]).status_code == 403
    # Researcher cannot self-approve outbound airlock -> 403
    assert (
        c.post(
            f"/api/v1/airlock/exports/{export_id}/review",
            headers=tokens["researcher"],
            json={"decision": "approve"},
        ).status_code
        == 403
    )

    # Custodian approves Outbound Airlock
    exp_ok = c.post(
        f"/api/v1/airlock/exports/{export_id}/review",
        headers=tokens["custodian"],
        json={"decision": "approve", "reason": "Aggregated/de-identified output cleared"},
    )
    assert exp_ok.status_code == 200
    assert exp_ok.json()["export_request"]["status"] == "Approved"

    # Download approved airlock export
    exp_dl = c.get(f"/api/v1/airlock/exports/{export_id}/download", headers=tokens["researcher"])
    assert exp_dl.status_code == 200
    assert "patient_id,phq9_total,phq9_severity" == exp_dl.text.splitlines()[0]
    assert "Wanjiku Oloo" not in exp_dl.text

    # S3-SEC-05 (A06): Revoke DAR -> BOTH direct download AND outbound airlock replay IMMEDIATELY return 403!
    rev = c.post(
        f"/api/v1/access-requests/{req_id}/review",
        headers=tokens["custodian"],
        json={"decision": "revoke", "reason": "Study window closed"},
    )
    assert rev.status_code == 200
    assert c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/download", headers=tokens["researcher"]).status_code == 403
    assert c.get(f"/api/v1/airlock/exports/{export_id}/download", headers=tokens["researcher"]).status_code == 403

    # Audit CSV export + role restriction (Researcher blocked -> 403; Custodian gets CSV)
    assert c.get("/api/v1/audit/export.csv", headers=tokens["researcher"]).status_code == 403
    audit_csv = c.get("/api/v1/audit/export.csv", headers=tokens["custodian"])
    assert audit_csv.status_code == 200
    assert "record_id,at,actor_id" in audit_csv.text.splitlines()[0]
    assert "downloaded" in audit_csv.text
    assert "airlock_exported" in audit_csv.text
    assert "access_revoked" in audit_csv.text

    # Metrics API works
    metrics = c.get("/api/v1/metrics", headers=tokens["custodian"])
    assert metrics.status_code == 200
    assert metrics.json()["datasets_analysis_ready"] >= 1
    assert metrics.json()["audit_events_total"] >= 5

    # CSV formula injection guard unit check
    from app.models.entities import AuditRecord
    from datetime import datetime, timezone

    csv_out = AuditService.export_csv(
        [
            AuditRecord(
                record_id="r1",
                action="uploaded",
                actor_id="u1",
                actor_role="coordinator",
                resource_type="dataset",
                file_name="=CMD|' /C calc'!A0",
                outcome="success",
                details_json="{}",
                at=datetime.now(timezone.utc),
            )
        ]
    )
    assert "'=CMD" in csv_out
