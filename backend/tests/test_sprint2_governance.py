"""Sprint 2 test suite: S2-UT-01..08, S2-IT-01..09, S2-SEC-01..04, S2-PT-01 (UC-3..UC-7)."""

from __future__ import annotations

import pytest

from app.core.exceptions import DomainValidationError
from app.models.entities import AccessRequestStatus, DatasetStatus
from app.services.governance import evaluate_review_decision, validate_access_request_input
from app.services.intake import validate_local_term
from app.services.processing import ProcessingService, transform_column_values
from tests.conftest import KISUMU_DICTIONARY_CSV, KISUMU_LOCAL_TERMS_CSV, KISUMU_RAW_CSV, prepare_dataset


# -------------------- S2 UNIT (WHITE BOX) --------------------


def test_s2_ut_01_and_02_local_term_validation():
    """S2-UT-01 (blank definition -> error) & S2-UT-02 (non-empty -> accepted)."""
    with pytest.raises(DomainValidationError):
        validate_local_term("boma", "   ")
    t, d = validate_local_term("boma", "village/community unit")
    assert t == "boma" and d == "village/community unit"


def test_s2_ut_03_and_04_deidentify_transform_branches():
    """S2-UT-03 (isIdentifier=TRUE -> dropped) & S2-UT-04 (isIdentifier=FALSE -> preserved)."""
    assert transform_column_values(["Alice", "Bob"], is_identifier=True, mode="drop") is None
    # Hash mode was removed: a salted hash of a name or phone number can be reversed by guessing.
    with pytest.raises(DomainValidationError):
        transform_column_values(["Alice", "Bob"], is_identifier=True, mode="hash")
    kept = transform_column_values(["10", "20"], is_identifier=False)
    assert kept == ["10", "20"]


def test_s2_ut_07_and_08_access_request_and_review_decisions():
    """S2-UT-07 (purpose & benefit required) & S2-UT-08 (approve/deny + deny requires reason)."""
    with pytest.raises(DomainValidationError):
        validate_access_request_input("   ", "Clinic benefit")
    with pytest.raises(DomainValidationError):
        validate_access_request_input("Study purpose", "")
    assert validate_access_request_input("Compare CHV", "Better care") == ("Compare CHV", "Better care")

    status_ok, _ = evaluate_review_decision("approve", None)
    assert status_ok == AccessRequestStatus.APPROVED
    with pytest.raises(DomainValidationError):
        evaluate_review_decision("deny", "  ")
    status_den, rsn = evaluate_review_decision("deny", "Insufficient justification")
    assert status_den == AccessRequestStatus.DENIED and rsn == "Insufficient justification"


def test_s2_ut_05_blocking_deid_error_sets_process_failed(test_env, tokens):
    """S2-UT-05: blocking de-identification error transitions Dataset -> ProcessFailed with no analysisObjectId."""
    c = test_env["client"]
    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Blocking Deid Test"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    ds_id = up.json()["dataset_id"]
    prepare_dataset(c, tokens["coordinator"], ds_id)

    db = test_env["session_factory"]()
    try:
        from app.core.security import AuthenticatedPrincipal
        from app.models.entities import Dataset, UserRole

        svc = ProcessingService(storage=test_env["storage"])
        coord = AuthenticatedPrincipal("user-kamau", "amina.kamau@hospital.ke", "Kamau", UserRole.COORDINATOR)
        with pytest.raises(DomainValidationError):
            svc.process_and_deidentify(db, coord, ds_id, force_blocking_error=True)

        ds = db.get(Dataset, ds_id)
        assert ds is not None
        assert ds.status == DatasetStatus.PROCESS_FAILED.value
        assert ds.analysis_object_id is None
    finally:
        db.close()


def test_failed_reprocess_keeps_last_good_analysis_copy(test_env, tokens):
    """A failed re-process of an AnalysisReady dataset restores the previous analysis copy instead of ProcessFailed."""
    c = test_env["client"]
    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Reprocess Failure Test"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    ds_id = up.json()["dataset_id"]
    prepare_dataset(c, tokens["coordinator"], ds_id)
    first = c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={})
    assert first.status_code == 200
    good_object_id = first.json()["analysis_object_id"]
    assert good_object_id

    db = test_env["session_factory"]()
    try:
        from app.core.security import AuthenticatedPrincipal
        from app.models.entities import AuditRecord, Dataset, UserRole

        svc = ProcessingService(storage=test_env["storage"])
        coord = AuthenticatedPrincipal("user-kamau", "amina.kamau@hospital.ke", "Kamau", UserRole.COORDINATOR)
        with pytest.raises(DomainValidationError):
            svc.process_and_deidentify(db, coord, ds_id, force_blocking_error=True)

        db.expire_all()
        ds = db.get(Dataset, ds_id)
        assert ds is not None
        assert ds.status == DatasetStatus.ANALYSIS_READY.value
        assert ds.analysis_object_id == good_object_id
        failed = db.query(AuditRecord).filter_by(resource_id=ds_id, action="processFailed").all()
        assert failed and '"restored_previous_analysis": true' in (failed[-1].details_json or "")
    finally:
        db.close()


# -------------------- S2 INTEGRATION, SECURITY & PENETRATION --------------------


def test_s2_full_context_process_prepare_and_dar_governance(test_env, tokens):
    """Covers S2-IT-01..09, S2-SEC-01..03, S2-PT-01 (LocalTerm, De-id, Prepare, Project, DAR, TransferReceipt)."""
    c = test_env["client"]

    # Upload Kisumu raw CSV
    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Kisumu Baseline 2025"},
        files={"file": ("kisumu_baseline_raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    assert up.status_code == 201
    ds_id = up.json()["dataset_id"]
    origin_obj = up.json()["origin_object_id"]
    origin_sha_before = up.json()["origin_sha256"]

    # Import FAIR dictionary (26 fields) + local terms CSV (Anu's fixtures)
    dict_imp = c.post(
        f"/api/v1/datasets/{ds_id}/dictionary/import",
        headers=tokens["coordinator"],
        files={"file": ("kisumu_baseline_dictionary.csv", KISUMU_DICTIONARY_CSV, "text/csv")},
    )
    assert dict_imp.status_code == 200
    terms_imp = c.post(
        f"/api/v1/datasets/{ds_id}/local-terms/import",
        headers=tokens["coordinator"],
        files={"file": ("kisumu_local_terms.csv", KISUMU_LOCAL_TERMS_CSV, "text/csv")},
    )
    assert terms_imp.status_code == 200

    # S2-IT-03: Empty definition blocked (422); flag_only marks unresolved and blocks Prepare!
    empty_term = c.post(
        f"/api/v1/datasets/{ds_id}/local-terms",
        headers=tokens["coordinator"],
        json={"term": "CHV", "definition": ""},
    )
    assert empty_term.status_code == 422

    flagged = c.post(
        f"/api/v1/datasets/{ds_id}/local-terms",
        headers=tokens["coordinator"],
        json={"term": "CHV", "flag_only": True},
    )
    assert flagged.status_code == 201 and not flagged.json()["is_resolved"]

    prep_blocked = c.post(f"/api/v1/datasets/{ds_id}/prepare", headers=tokens["coordinator"])
    assert prep_blocked.status_code == 422
    assert "CHV" in prep_blocked.json()["error"]["message"]

    # Define CHV -> now resolved
    defined = c.post(
        f"/api/v1/datasets/{ds_id}/local-terms",
        headers=tokens["coordinator"],
        json={"term": "CHV", "definition": "Community Health Volunteer"},
    )
    assert defined.status_code == 201 and defined.json()["is_resolved"]

    # TRE-08 / S2-IT-08: Unaccepted machine suggestion hidden from Researcher
    c.patch(
        f"/api/v1/datasets/{ds_id}/dictionary/sex",
        headers=tokens["coordinator"],
        json={"suggested_translation": "Machine draft: Gender"},
    )
    res_view_ds = c.get(f"/api/v1/datasets/{ds_id}", headers=tokens["researcher"]).json()
    sex_field = next(f for f in res_view_ds["fields"] if f["field_name"] == "sex")
    assert sex_field["suggested_translation"] is None

    # S2-IT-05: Prepare succeeds once local terms are resolved (UC-5 comes before processing)
    prep_ok = c.post(f"/api/v1/datasets/{ds_id}/prepare", headers=tokens["coordinator"])
    assert prep_ok.status_code == 200
    assert prep_ok.json()["is_prepared"] is True

    # S2-IT-01 & S2-IT-04 & S2-SEC-02: Process/de-identify (tampered client origin id ignored!)
    proc = c.post(
        f"/api/v1/datasets/{ds_id}/process",
        headers=tokens["coordinator"],
        json={"identifier_mode": "drop", "origin_object_id": "hijacked/object"},
    )
    assert proc.status_code == 200, proc.text
    proc_body = proc.json()
    assert proc_body["status"] == "AnalysisReady"
    assert proc_body["origin_object_id"] == origin_obj
    assert proc_body["analysis_object_id"] is not None
    assert proc_body["analysis_object_id"] != origin_obj
    # Verify origin bytes untouched (Soft WORM immutability!)
    assert test_env["storage"].sha256(origin_obj) == origin_sha_before
    # Verify analysis CSV has zero raw PII and contains derived Kisumu fields
    analysis_csv = test_env["storage"].get(proc_body["analysis_object_id"]).decode("utf-8")
    assert "Wanjiku Oloo" not in analysis_csv
    assert "+254717075364" not in analysis_csv
    assert "ccc_number" not in analysis_csv.splitlines()[0]
    assert "vl_suppressed" in analysis_csv.splitlines()[0]
    assert "phq9_total" in analysis_csv.splitlines()[0]
    assert "phq9_severity" in analysis_csv.splitlines()[0]
    assert "Mwanamke" not in analysis_csv and "Ndiyo" not in analysis_csv

    # TRE-09: Kang creates a Project
    proj = c.post(
        "/api/v1/projects",
        headers=tokens["researcher"],
        json={"title": "HIV Stigma Instruments Cross-Site", "description": "Kisumu PHQ-9 study"},
    )
    assert proj.status_code == 201
    proj_id = proj.json()["project_id"]

    # S2-IT-07 & S2-SEC-03 (A09): Empty purpose -> 422 AND logged to Audit
    bad_dar = c.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={"project_id": proj_id, "dataset_id": ds_id, "purpose": "  ", "benefit": "Clinic benefit"},
    )
    assert bad_dar.status_code == 422
    failed_audit = c.get(
        "/api/v1/audit",
        params={"action": "access_request_rejected_validation"},
        headers=tokens["custodian"],
    )
    assert failed_audit.status_code == 200 and len(failed_audit.json()) >= 1

    # S2-IT-06: Valid DAR submitted
    dar = c.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={
            "project_id": proj_id,
            "dataset_id": ds_id,
            "purpose": "Compare CHV engagement and PHQ-9 severity across sites",
            "benefit": "Improves culturally valid depression screening for partner clinics",
            "download_requested": True,
        },
    )
    assert dar.status_code == 201
    req_id = dar.json()["request_id"]
    assert dar.json()["status"] == "Submitted"

    # S2-SEC-01 & S2-PT-01 (A01): Researcher self-approval -> 403; status unchanged!
    self_approve = c.post(
        f"/api/v1/access-requests/{req_id}/review",
        headers=tokens["researcher"],
        json={"decision": "approve", "download_allowed": True},
    )
    assert self_approve.status_code == 403

    # Custodian sees queue
    queue = c.get("/api/v1/access-requests/queue", headers=tokens["custodian"])
    assert queue.status_code == 200
    assert any(r["request_id"] == req_id for r in queue.json())

    # S2-IT-09: Deny without reason -> 422 and status stays InReview
    deny_blank = c.post(
        f"/api/v1/access-requests/{req_id}/review",
        headers=tokens["custodian"],
        json={"decision": "deny", "reason": "  "},
    )
    assert deny_blank.status_code == 422
    reqs_after = c.get("/api/v1/access-requests", params={"project_id": proj_id}, headers=tokens["custodian"]).json()
    assert reqs_after[0]["status"] == "InReview"

    # S2-IT-02 & S2-IT-08: Custodian approves -> Approved + TransferReceipt + Async Notification!
    approve = c.post(
        f"/api/v1/access-requests/{req_id}/review",
        headers=tokens["custodian"],
        json={"decision": "approve", "reason": "Approved for Kisumu study", "download_allowed": True},
    )
    assert approve.status_code == 200, approve.text
    rev_body = approve.json()
    assert rev_body["access_request"]["status"] == "Approved"
    assert rev_body["transfer_receipt"] is not None
    assert rev_body["transfer_receipt"]["analysis_object_id"] == proc_body["analysis_object_id"]
    assert rev_body["notification"]["user_id"] == "user-kang"

    # Transfer Receipt visible in project workspace inbox
    receipts = c.get(f"/api/v1/projects/{proj_id}/transfer-receipts", headers=tokens["researcher"])
    assert receipts.status_code == 200 and len(receipts.json()) == 1
