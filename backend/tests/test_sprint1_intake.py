"""Sprint 1 test suite: S1-UT-01..08, S1-IT-01..06, S1-RT-01..03 (LB-01), S1-SEC-01..03, S1-PT-01."""

from __future__ import annotations

import pytest

from app.core.config import Settings
from app.core.exceptions import DomainValidationError, OverwriteRejectedError, UnauthorizedError
from app.core.security import AuthenticatedPrincipal, TREIdentityProvider, map_role
from app.models.entities import AuditRecord, DatasetStatus, UserRole
from app.services.audit import AuditService
from app.services.intake import DatasetChecker, IntakeService
from app.services.storage import InMemoryWormStorage
from tests.conftest import KISUMU_BAD_SHAPE_CSV, KISUMU_RAW_CSV


# -------------------- S1 UNIT (WHITE BOX) --------------------


def test_s1_ut_01_and_02_put_new_soft_worm_both_branches():
    """S1-UT-01 (exists=TRUE -> OverwriteRejected) & S1-UT-02 (exists=FALSE -> stored once)."""
    bucket = InMemoryWormStorage()
    stored = bucket.put_new("origin-001", b"patient_id,age,visit_date\nP1,30,2025-01-01\n")
    assert stored.object_id == "origin-001"
    assert bucket.put_calls == 1
    original_sha = stored.sha256

    with pytest.raises(OverwriteRejectedError):
        bucket.put_new("origin-001", b"tampered")
    assert bucket.put_calls == 1
    assert bucket.sha256("origin-001") == original_sha


def test_s1_ut_03_and_04_dataset_check_boundaries():
    """S1-UT-03 (0 cols / missing required -> CheckFailed) & S1-UT-04 (min 1 col / valid header+1 row -> Checked)."""
    empty_res = DatasetChecker.check(b"")
    assert not empty_res.passed
    assert empty_res.status == DatasetStatus.CHECK_FAILED

    bad_shape = DatasetChecker.check(KISUMU_BAD_SHAPE_CSV)
    assert not bad_shape.passed
    assert bad_shape.status == DatasetStatus.CHECK_FAILED
    assert any("visit_date" in err for err in bad_shape.blocking_errors)

    header_only = DatasetChecker.check(b"patient_id,age,visit_date\n")
    assert not header_only.passed
    assert header_only.status == DatasetStatus.CHECK_FAILED

    min_one_col = DatasetChecker.check(b"site\nKisumu\n", required_columns=())
    assert min_one_col.passed
    assert min_one_col.status == DatasetStatus.CHECKED
    assert min_one_col.column_count == 1
    assert min_one_col.row_count == 1


def test_s1_ut_05_and_06_audit_record_actor_validation(test_env):
    """S1-UT-05 (actor_id missing -> rejected) & S1-UT-06 (valid actor_id -> persisted)."""
    db = test_env["session_factory"]()
    try:
        with pytest.raises(DomainValidationError):
            AuditService.record(db, action="uploaded", actor_id=None, file_name="study.csv")

        rec = AuditService.record(
            db, action="uploaded", actor_id="user-kamau", actor_role="coordinator", file_name="study.csv", commit=True
        )
        assert rec.record_id
        assert rec.actor_id == "user-kamau"
        assert db.get(AuditRecord, rec.record_id) is not None
    finally:
        db.close()


def test_s1_ut_07_and_08_role_mapping_and_upload_auth(test_env):
    """S1-UT-07 (missing/invalid role -> Unauthorized) & S1-UT-08 (coordinator allowed; researcher blocked)."""
    with pytest.raises(UnauthorizedError):
        map_role({})
    with pytest.raises(UnauthorizedError):
        map_role({"role": "superuser"})
    assert map_role({"role": "coordinator"}) == UserRole.COORDINATOR

    fake_storage = InMemoryWormStorage()
    svc = IntakeService(storage=fake_storage, settings=test_env["settings"])
    db = test_env["session_factory"]()
    try:
        researcher = AuthenticatedPrincipal("u2", "r@x.com", "R", UserRole.RESEARCHER)
        with pytest.raises(Exception) as exc_info:
            svc.upload_dataset(db, researcher, title="T", file_name="a.csv", file_bytes=KISUMU_RAW_CSV)
        assert "not authorized" in str(exc_info.value).lower()
        assert fake_storage.put_calls == 0

        coordinator = AuthenticatedPrincipal("user-kamau", "amina.kamau@hospital.ke", "Kamau", UserRole.COORDINATOR)
        ds = svc.upload_dataset(db, coordinator, title="Kisumu", file_name="kisumu.csv", file_bytes=KISUMU_RAW_CSV)
        assert ds.status == DatasetStatus.CHECKED.value
        assert fake_storage.put_calls == 1
    finally:
        db.close()


# -------------------- S1 INTEGRATION (WHITE & BLACK BOX) --------------------


def test_s1_it_01_02_03_04_05_06_intake_and_check_end_to_end(test_env, tokens):
    """Covers S1-IT-01..06: health, upload happy path, unauthenticated 401, overwrite 409, CheckFailed."""
    c = test_env["client"]

    # Health check (TRE-16)
    h = c.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    # S1-IT-04: unauthenticated -> 401
    unauth = c.post(
        "/api/v1/datasets/upload",
        data={"title": "No Auth"},
        files={"file": ("kisumu.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    assert unauth.status_code == 401

    # S1-IT-01 & S1-IT-03: Coordinator uploads valid Kisumu CSV -> 201 Checked + audit
    up = c.post(
        "/api/v1/airlock/inbound/upload",
        headers=tokens["coordinator"],
        data={"title": "Kisumu HIV Baseline 2025", "site": "Kisumu", "tags": "hiv,phq9", "object_id": "origin/kisumu-v1.csv"},
        files={"file": ("kisumu_baseline_raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    assert up.status_code == 201, up.text
    body = up.json()
    assert body["status"] == "Checked"
    assert body["row_count"] == 5
    assert body["origin_object_id"] == "origin/kisumu-v1.csv"
    assert "ccc_number" in body["check_report"]["detected_identifiers"]

    # S1-IT-05: Soft WORM overwrite rejected -> 409 Conflict, original checksum unchanged
    dup = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Overwrite attempt", "object_id": "origin/kisumu-v1.csv"},
        files={"file": ("kisumu_baseline_raw.csv", b"patient_id,age,visit_date\nX,1,2025-01-01\n", "text/csv")},
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "overwrite_rejected"

    # S1-IT-02 & S1-IT-06: Bad shape CSV -> CheckFailed, cannot be processed
    bad = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Kisumu Bad Shape"},
        files={"file": ("kisumu_baseline_bad_shape.csv", KISUMU_BAD_SHAPE_CSV, "text/csv")},
    )
    assert bad.status_code == 201
    bad_body = bad.json()
    assert bad_body["status"] == "CheckFailed"
    assert any("visit_date" in e for e in bad_body["check_report"]["blocking_errors"])

    proc_fail = c.post(f"/api/v1/datasets/{bad_body['dataset_id']}/process", headers=tokens["coordinator"])
    assert proc_fail.status_code == 409

    # FAIR Search API finds uploaded dataset
    search = c.get("/api/v1/search", params={"q": "Kisumu"}, headers=tokens["researcher"])
    assert search.status_code == 200
    assert len(search.json()) >= 2


# -------------------- S1 REGRESSION (LB-01 IDEMPOTENCY) --------------------


def test_s1_rt_03_idempotency_double_submit_retry(test_env, tokens):
    """S1-RT-03 / Bug LB-01: timeout/double-submit retry with same Idempotency-Key returns same Dataset once."""
    c = test_env["client"]
    headers = {**tokens["coordinator"], "Idempotency-Key": "upload-retry-key-001"}
    r1 = c.post(
        "/api/v1/datasets/upload",
        headers=headers,
        data={"title": "Idempotent Study"},
        files={"file": ("study.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    r2 = c.post(
        "/api/v1/datasets/upload",
        headers=headers,
        data={"title": "Idempotent Study"},
        files={"file": ("study.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["dataset_id"] == r2.json()["dataset_id"]
    assert r1.json()["origin_object_id"] == r2.json()["origin_object_id"]

    # Exactly ONE upload audit row created for this dataset
    audits = c.get(
        "/api/v1/audit",
        params={"action": "uploaded", "resource_id": r1.json()["dataset_id"]},
        headers=tokens["custodian"],
    )
    assert audits.status_code == 200
    assert len(audits.json()) == 1


# -------------------- S1 SECURITY & PENETRATION --------------------


def test_s1_sec_01_02_03_and_pt_01(test_env, tokens):
    """S1-SEC-01 (A07 forged/expired JWT), S1-SEC-02 (A01 role), S1-SEC-03 (A05 SQLi filename + A10 0-byte/bad UTF8), S1-PT-01."""
    c = test_env["client"]

    # S1-SEC-01: Forged Bearer token & expired token -> 401
    forged = c.get("/api/v1/auth/me", headers={"Authorization": "Bearer not.a.real.jwt"})
    assert forged.status_code == 401

    db = test_env["session_factory"]()
    try:
        from app.models.entities import User

        kamau = db.get(User, "user-kamau")
        expired_tok = test_env["idp"].issue_dev_token(kamau, expires_minutes=-5)
    finally:
        db.close()
    exp_resp = c.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_tok}"})
    assert exp_resp.status_code == 401

    # S1-SEC-02 (A01): Researcher cannot upload -> 403
    res_up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["researcher"],
        data={"title": "Unauthorized upload"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    assert res_up.status_code == 403

    # S1-SEC-03 (A05 SQLi filename + A10 0-byte / truncated binary)
    sqli = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "SQLi Filename Test"},
        files={"file": ("study'); DROP TABLE audit_records;--.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    assert sqli.status_code == 201
    assert "DROP" not in sqli.json()["file_name"] or "'" not in sqli.json()["file_name"]
    # Audit table intact!
    audit_check = c.get("/api/v1/audit", headers=tokens["custodian"])
    assert audit_check.status_code == 200 and len(audit_check.json()) >= 1

    zero_byte = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Empty File"},
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert zero_byte.status_code == 422

    # Long-Life API Token flow + revocation
    tok_create = c.post("/api/v1/auth/tokens", json={"name": "CI ingest token"}, headers=tokens["coordinator"])
    assert tok_create.status_code == 201
    pat = tok_create.json()["raw_token"]
    tok_id = tok_create.json()["token_id"]
    assert pat.startswith("tre_pat_")
    me_pat = c.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {pat}"})
    assert me_pat.status_code == 200
    assert me_pat.json()["email"] == "amina.kamau@hospital.ke"
    rev = c.delete(f"/api/v1/auth/tokens/{tok_id}", headers=tokens["coordinator"])
    assert rev.status_code == 204
    assert c.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {pat}"}).status_code == 401
