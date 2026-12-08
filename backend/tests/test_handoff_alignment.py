"""Comprehensive tests for frontend/backend handoff alignment:
- Download audit receipts (X-Audit-Receipt) & scoped receipt verification
- Scoped activity & download history (5 endpoints + RBAC/IDOR + filtering/paging)
- Account onboarding applications, invitations, email verification, review & profile
- Server-side disclosure boundaries, coordinator ownership & project-scoped dictionary
- DAR requester enrichment, stable AnalysisView pagination & ISO date-range filters
- OIDC authorization-code callback & cookie CSRF protection
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.api.deps import get_app_settings, get_identity_provider, get_storage
from app.core.config import Settings
from app.core.database import get_db
from app.core.security import AuthenticatedPrincipal, TREIdentityProvider
from app.main import create_app
from app.models.entities import (
    AccountApplication,
    AccountInvitation,
    AnalysisView,
    User,
    UserRole,
)
from app.services.storage import InMemoryWormStorage
from tests.conftest import prepare_dataset

DATE_CSV = (
    b"patient_id,ccc_number,age,visit_date,score\n"
    b"P1,10001-0001,24,2024-01-15,10\n"
    b"P2,10001-0002,31,2024-02-10,20\n"
    b"P3,10001-0003,45,2024-03-05,30\n"
    b"P4,10001-0004,52,2024-04-20,40\n"
    b"P5,10001-0005,29,2024-05-12,50\n"
)


def _setup_approved_dataset(test_env, tokens):
    c = test_env["client"]
    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        files={"file": ("dates.csv", DATE_CSV, "text/csv")},
        data={"title": "Kisumu Longitudinal Cohort", "site": "Kisumu"},
    )
    assert up.status_code == 201, up.text
    ds_id = up.json()["dataset_id"]

    prepare_dataset(c, tokens["coordinator"], ds_id)
    proc = c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"])
    assert proc.status_code == 200, proc.text

    proj = c.post(
        "/api/v1/projects",
        headers=tokens["researcher"],
        json={"title": "Longitudinal Outcomes"},
    ).json()
    proj_id = proj["project_id"]

    dar = c.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={
            "project_id": proj_id,
            "dataset_id": ds_id,
            "purpose": "Evaluate quarterly visit scores",
            "benefit": "Improve clinic follow-up care",
        },
    ).json()
    req_id = dar["request_id"]

    rev = c.post(
        f"/api/v1/access-requests/{req_id}/review",
        headers=tokens["custodian"],
        json={"decision": "approve", "download_allowed": True},
    )
    assert rev.status_code == 200, rev.text
    return ds_id, proj_id, req_id, rev.json()


def test_download_audit_receipt_and_scoped_verification(test_env, tokens):
    c = test_env["client"]
    ds_id, proj_id, req_id, rev_body = _setup_approved_dataset(test_env, tokens)

    # DAR review response now carries requester identity & decision audit reference
    dar_out = rev_body["access_request"]
    assert dar_out["requester_name"] == "Dr. Ezer Kang"
    assert dar_out["requester_institution"] == "Howard University"
    assert dar_out["decision_audit_reference"]

    # Direct gated download emits X-Audit-Receipt
    dl = c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/download", headers=tokens["researcher"])
    assert dl.status_code == 200
    receipt_ref = dl.headers.get("X-Audit-Receipt")
    assert receipt_ref and len(receipt_ref) >= 8
    assert dl.headers.get("X-TRE-Object-SHA256")

    # Researcher (actor), Custodian, and Admin can verify the receipt
    for role in ("researcher", "custodian", "admin"):
        ver = c.get(f"/api/v1/audit-receipts/{receipt_ref}", headers=tokens[role])
        assert ver.status_code == 200
        body = ver.json()
        assert body["reference"] == receipt_ref
        assert body["status"] == "Confirmed"
        assert body["at"]

    # Researcher B (non-member) & unknown reference return Unverified (no cross-tenant leakage)
    unauth = c.get(f"/api/v1/audit-receipts/{receipt_ref}", headers=tokens["researcher_b"])
    assert unauth.status_code == 200
    assert unauth.json() == {"reference": receipt_ref, "status": "Unverified"}

    missing = c.get("/api/v1/audit-receipts/does-not-exist", headers=tokens["custodian"])
    assert missing.status_code == 200
    assert missing.json() == {"reference": "does-not-exist", "status": "Unverified"}

    # Coordinator can verify dataset-level receipts for their own uploaded dataset
    coord_ver = c.get(f"/api/v1/audit-receipts/{receipt_ref}", headers=tokens["coordinator"])
    assert coord_ver.status_code == 200
    assert coord_ver.json()["status"] == "Confirmed"

    # Researcher can verify decision audit reference for their own project's DAR
    dar_ref = dar_out["decision_audit_reference"]
    dar_ver = c.get(f"/api/v1/audit-receipts/{dar_ref}", headers=tokens["researcher"])
    assert dar_ver.status_code == 200
    assert dar_ver.json()["status"] == "Confirmed"

    # Outbound airlock download also emits X-Audit-Receipt
    exp = c.post(
        f"/api/v1/projects/{proj_id}/airlock/exports",
        headers=tokens["researcher"],
        json={"dataset_id": ds_id, "justification": "Manuscript table export", "export_format": "csv"},
    ).json()
    c.post(
        f"/api/v1/airlock/exports/{exp['export_id']}/review",
        headers=tokens["custodian"],
        json={"decision": "approve"},
    )
    air_dl = c.get(f"/api/v1/airlock/exports/{exp['export_id']}/download", headers=tokens["researcher"])
    assert air_dl.status_code == 200
    assert air_dl.headers.get("X-Audit-Receipt")

    # CORS preflight exposes X-Audit-Receipt and X-TRE-Object-SHA256
    preflight = c.options(
        f"/api/v1/projects/{proj_id}/datasets/{ds_id}/download",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert preflight.status_code == 200
    # Verify actual CORS request includes expose-headers
    cors_get = c.get(
        f"/api/v1/projects/{proj_id}/datasets/{ds_id}/download",
        headers={**tokens["researcher"], "Origin": "http://localhost:5173"},
    )
    exposed = cors_get.headers.get("access-control-expose-headers", "")
    assert "X-Audit-Receipt" in exposed
    assert "X-TRE-Object-SHA256" in exposed


def test_scoped_activity_and_download_history_endpoints(test_env, tokens):
    c = test_env["client"]
    ds_id, proj_id, req_id, _ = _setup_approved_dataset(test_env, tokens)
    c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/download", headers=tokens["researcher"])

    # 1. Dataset activity: owner Coordinator & Custodian allowed; Researcher forbidden; unknown 404
    ds_act = c.get(f"/api/v1/coordinator/datasets/{ds_id}/activity?page=1&pageSize=10", headers=tokens["coordinator"])
    assert ds_act.status_code == 200
    ds_body = ds_act.json()
    assert ds_body["total"] >= 2
    assert ds_body["page"] == 1
    assert all(item["simulated"] is False and item["auditReference"] for item in ds_body["items"])
    # Optional null keys omitted cleanly for strict frontend decoders
    assert all(all(v is not None for v in item.values()) for item in ds_body["items"])

    assert c.get(f"/api/v1/coordinator/datasets/{ds_id}/activity", headers=tokens["custodian"]).status_code == 200
    assert c.get(f"/api/v1/coordinator/datasets/{ds_id}/activity", headers=tokens["researcher"]).status_code == 403
    assert c.get("/api/v1/coordinator/datasets/missing-ds/activity", headers=tokens["coordinator"]).status_code == 404

    # 2. Project activity: member & Custodian allowed; non-member Researcher B forbidden; unknown 404
    proj_act = c.get(
        f"/api/v1/projects/{proj_id}/activity?page=1&pageSize=5&action=access",
        headers=tokens["researcher"],
    )
    assert proj_act.status_code == 200
    assert proj_act.json()["total"] >= 1
    assert c.get(f"/api/v1/projects/{proj_id}/activity", headers=tokens["researcher_b"]).status_code == 403
    assert c.get("/api/v1/projects/missing-proj/activity", headers=tokens["researcher"]).status_code == 404

    # 3. Access request history: Custodian & member allowed; Researcher B forbidden; unknown 404
    req_hist = c.get(
        f"/api/v1/custodian/access-requests/{req_id}/history?q=approved",
        headers=tokens["custodian"],
    )
    assert req_hist.status_code == 200
    assert req_hist.json()["total"] >= 1
    assert c.get(f"/api/v1/custodian/access-requests/{req_id}/history", headers=tokens["researcher"]).status_code == 200
    assert c.get(f"/api/v1/custodian/access-requests/{req_id}/history", headers=tokens["researcher_b"]).status_code == 403
    assert c.get("/api/v1/custodian/access-requests/missing/history", headers=tokens["custodian"]).status_code == 404

    # 4. Personal activity & download history
    me_act = c.get("/api/v1/me/activity?page=1&pageSize=10", headers=tokens["researcher"])
    assert me_act.status_code == 200
    assert me_act.json()["total"] >= 2

    dl_hist = c.get("/api/v1/me/download-history?page=1&pageSize=10", headers=tokens["researcher"])
    assert dl_hist.status_code == 200
    assert dl_hist.json()["total"] >= 1
    assert all("download" in item["action"] or "export" in item["action"] for item in dl_hist.json()["items"])

    # Researcher B has zero download history
    dl_hist_b = c.get("/api/v1/me/download-history", headers=tokens["researcher_b"])
    assert dl_hist_b.status_code == 200
    assert dl_hist_b.json()["total"] == 0


def test_account_onboarding_invitations_verification_review_and_profile(test_env, tokens):
    c = test_env["client"]
    session_factory = test_env["session_factory"]

    # 1. Invitation check (seeded dev invitation + invalid + expired)
    assert c.post("/api/v1/account/invitations/check", json={"invitation": "TRE-DEV-CUSTODIAN"}).json() == {"eligible": True}
    assert c.post("/api/v1/account/invitations/check", json={"invitation": "BAD-CODE"}).json() == {"eligible": False}
    assert c.post("/api/v1/account/invitations/check", json={"invitation": "   "}).json() == {"eligible": False}

    with session_factory() as db:
        db.add(
            AccountInvitation(
                code_hash=hashlib.sha256(b"TRE-EXPIRED").hexdigest(),
                allowed_role="Custodian",
                organization="Expired Org",
                expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
            )
        )
        db.commit()
    assert c.post("/api/v1/account/invitations/check", json={"invitation": "TRE-EXPIRED"}).json() == {"eligible": False}

    # 2. Validation failures return 422 with fieldErrors
    bad_app = c.post(
        "/api/v1/account-applications",
        json={
            "requestedRole": "Researcher",
            "fullName": "",
            "email": "not-an-email",
            "organization": "",
            "department": "",
            "position": "",
            "country": "",
            "affiliation": "",
            "orcid": "bad-orcid",
            "consent": False,
        },
    )
    assert bad_app.status_code == 422
    fe = bad_app.json()["fieldErrors"]
    assert "fullName" in fe and "email" in fe and "consent" in fe and "orcid" in fe

    # Custodian without invitation & Coordinator with invalid invitation fail validation
    cust_no_inv = c.post(
        "/api/v1/account-applications",
        json={
            "requestedRole": "Custodian",
            "fullName": "Jane Governance",
            "email": "jane.gov@example.org",
            "organization": "Health Ministry",
            "department": "Governance",
            "position": "Lead",
            "country": "Kenya",
            "affiliation": "National Data Office",
            "consent": True,
        },
    )
    assert cust_no_inv.status_code == 422 and "invitation" in cust_no_inv.json()["fieldErrors"]

    coord_bad_inv = c.post(
        "/api/v1/account-applications",
        json={
            "requestedRole": "Coordinator",
            "fullName": "Site Coord",
            "email": "coord.bad@example.org",
            "organization": "Clinic",
            "department": "Data",
            "position": "Coord",
            "country": "Kenya",
            "affiliation": "Clinic",
            "invitation": "WRONG-INV",
            "consent": True,
        },
    )
    assert coord_bad_inv.status_code == 422 and "invitation" in coord_bad_inv.json()["fieldErrors"]

    # Duplicate existing user email -> 409
    dup_user = c.post(
        "/api/v1/account-applications",
        json={
            "requestedRole": "Researcher",
            "fullName": "Duplicate Kang",
            "email": "ezer.kang@howard.edu",
            "organization": "Howard",
            "department": "Stats",
            "position": "PI",
            "country": "USA",
            "affiliation": "Howard University",
            "consent": True,
        },
    )
    assert dup_user.status_code == 409

    # 3. Happy-path Custodian application with valid invitation
    created = c.post(
        "/api/v1/account-applications",
        json={
            "requestedRole": "Custodian",
            "fullName": "Dr. Grace Mwangi",
            "email": "grace.mwangi@gov.ke",
            "organization": "Kenya Health Data Board",
            "department": "Governance",
            "position": "Senior Custodian",
            "country": "Kenya",
            "affiliation": "Ministry of Health Data Governance",
            "invitation": "TRE-DEV-CUSTODIAN",
            "consent": True,
        },
    )
    assert created.status_code == 201, created.text
    app_data = created.json()
    app_id = app_data["applicationId"]
    first_token = created.headers["X-TRE-Dev-Verification-Token"]
    assert app_data["status"] == "PendingEmail"
    assert app_data["emailVerified"] is False

    # Duplicate open application -> 409
    assert c.post(
        "/api/v1/account-applications",
        json={
            "requestedRole": "Researcher",
            "fullName": "Dr. Grace Mwangi",
            "email": "grace.mwangi@gov.ke",
            "organization": "Kenya Health Data Board",
            "department": "Governance",
            "position": "Senior Custodian",
            "country": "Kenya",
            "affiliation": "Ministry of Health Data Governance",
            "consent": True,
        },
    ).status_code == 409

    # Safe status lookup (no PII fields exposed)
    status_resp = c.get(f"/api/v1/account-applications/{app_id}")
    assert status_resp.status_code == 200
    assert "email" not in status_resp.json()
    assert c.get("/api/v1/account-applications/missing").status_code == 404

    # Resend rotates verification token; old token becomes 410 Gone
    resend = c.post(f"/api/v1/account-applications/{app_id}/resend")
    assert resend.status_code == 204
    second_token = resend.headers["X-TRE-Dev-Verification-Token"]
    assert second_token != first_token
    assert c.post("/api/v1/account/email-verification", json={"token": first_token}).status_code == 410
    assert c.post("/api/v1/account/email-verification", json={"token": ""}).status_code == 410
    assert c.post("/api/v1/account-applications/missing/resend").status_code == 404

    # Cannot approve before email verification
    assert c.post(
        f"/api/v1/account-applications/{app_id}/review",
        headers=tokens["custodian"],
        json={"decision": "approve"},
    ).status_code == 409

    # Verify email -> PendingInstitutionalReview; replay rejected with 410; resend now 409
    verified = c.post("/api/v1/account/email-verification", json={"token": second_token})
    assert verified.status_code == 200
    assert verified.json()["status"] == "PendingInstitutionalReview"
    assert verified.json()["emailVerified"] is True
    assert c.post("/api/v1/account/email-verification", json={"token": second_token}).status_code == 410
    assert c.post(f"/api/v1/account-applications/{app_id}/resend").status_code == 409

    # Expired token test on a separate application
    app2 = c.post(
        "/api/v1/account-applications",
        json={
            "requestedRole": "Researcher",
            "fullName": "Dr. Expired Token",
            "email": "expired@example.org",
            "organization": "Org",
            "department": "Dept",
            "position": "Pos",
            "country": "Ghana",
            "affiliation": "University",
            "orcid": "0000-0002-1825-0097",
            "consent": True,
        },
    )
    app2_id = app2.json()["applicationId"]
    app2_token = app2.headers["X-TRE-Dev-Verification-Token"]
    with session_factory() as db:
        rec = db.get(AccountApplication, app2_id)
        assert rec is not None
        rec.verification_expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        db.commit()
    assert c.post("/api/v1/account/email-verification", json={"token": app2_token}).status_code == 410

    # Reject requires reason; Researcher cannot review
    assert c.post(
        f"/api/v1/account-applications/{app2_id}/review",
        headers=tokens["researcher"],
        json={"decision": "reject", "reason": "nope"},
    ).status_code == 403
    assert c.post(
        f"/api/v1/account-applications/{app2_id}/review",
        headers=tokens["custodian"],
        json={"decision": "reject"},
    ).status_code == 422
    rej = c.post(
        f"/api/v1/account-applications/{app2_id}/review",
        headers=tokens["custodian"],
        json={"decision": "reject", "reason": "Could not verify affiliation"},
    )
    assert rej.status_code == 200 and rej.json()["status"] == "Rejected"

    # Approve app1 -> creates User & consumes invitation; then suspend with reason
    appr = c.post(
        f"/api/v1/account-applications/{app_id}/review",
        headers=tokens["admin"],
        json={"decision": "approve"},
    )
    assert appr.status_code == 200
    assert appr.json()["status"] == "Approved"
    assert appr.json()["assignedRole"] == "Custodian"
    assert appr.json()["institutionVerified"] is True
    # Invitation was consumed -> no longer eligible
    assert c.post("/api/v1/account/invitations/check", json={"invitation": "TRE-DEV-CUSTODIAN"}).json() == {"eligible": False}

    # Newly provisioned user can sign in in dev_stub and read/update their profile
    new_login = c.post("/api/v1/auth/dev-login", json={"email": "grace.mwangi@gov.ke"})
    assert new_login.status_code == 200
    new_hdr = {"Authorization": f"Bearer {new_login.json()['access_token']}"}
    prof = c.get("/api/v1/account/profile", headers=new_hdr)
    assert prof.status_code == 200
    assert prof.json()["fullName"] == "Dr. Grace Mwangi"
    assert prof.json()["assignedRole"] == "Custodian"

    upd = c.patch(
        "/api/v1/account/profile",
        headers=new_hdr,
        json={"department": "Clinical Governance", "position": "Chief Data Custodian"},
    )
    assert upd.status_code == 200
    assert upd.json()["department"] == "Clinical Governance"
    assert upd.json()["position"] == "Chief Data Custodian"

    # Profile validation (>200 chars) & Admin profile 403
    assert c.patch(
        "/api/v1/account/profile",
        headers=new_hdr,
        json={"department": "x" * 201, "position": "y" * 201},
    ).status_code == 422
    assert c.get("/api/v1/account/profile", headers=tokens["admin"]).status_code == 403
    assert c.patch("/api/v1/account/profile", headers=tokens["admin"], json={"department": "A", "position": "B"}).status_code == 403

    # Suspend without reason -> 422; suspend with reason -> deactivates user
    assert c.post(
        f"/api/v1/account-applications/{app_id}/review",
        headers=tokens["admin"],
        json={"decision": "suspend"},
    ).status_code == 422
    susp = c.post(
        f"/api/v1/account-applications/{app_id}/review",
        headers=tokens["admin"],
        json={"decision": "suspend", "reason": "Temporary audit hold"},
    )
    assert susp.status_code == 200 and susp.json()["status"] == "Suspended"
    assert c.post("/api/v1/auth/dev-login", json={"email": "grace.mwangi@gov.ke"}).status_code == 401


def test_server_side_disclosure_coordinator_ownership_and_project_dictionary(test_env, tokens):
    c = test_env["client"]
    session_factory = test_env["session_factory"]

    # Create a second Coordinator to verify strict uploader ownership server-side
    with session_factory() as db:
        db.add(
            User(
                user_id="user-coord-b",
                name="Other Coordinator",
                email="other.coord@hospital.ke",
                role=UserRole.COORDINATOR.value,
                site="Mombasa",
            )
        )
        db.commit()
    coord_b_tok = c.post("/api/v1/auth/dev-login", json={"email": "other.coord@hospital.ke"}).json()["access_token"]
    coord_b_hdr = {"Authorization": f"Bearer {coord_b_tok}"}

    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        files={"file": ("ownership.csv", DATE_CSV, "text/csv")},
        data={"title": "Kisumu Private Intake", "site": "Kisumu"},
    )
    assert up.status_code == 201
    ds_id = up.json()["dataset_id"]

    # Coordinator A sees their dataset in /coordinator/datasets; Coordinator B sees none and is blocked on detail/mutations
    assert len(c.get("/api/v1/coordinator/datasets", headers=tokens["coordinator"]).json()) == 1
    assert c.get(f"/api/v1/coordinator/datasets/{ds_id}", headers=tokens["coordinator"]).status_code == 200
    assert c.get("/api/v1/coordinator/datasets", headers=coord_b_hdr).json() == []
    assert c.get(f"/api/v1/coordinator/datasets/{ds_id}", headers=coord_b_hdr).status_code == 403
    assert c.post(
        f"/api/v1/datasets/{ds_id}/local-terms",
        headers=coord_b_hdr,
        json={"term": "CHV", "definition": "Test"},
    ).status_code == 403
    assert c.post(f"/api/v1/datasets/{ds_id}/prepare", headers=coord_b_hdr).status_code == 403
    assert c.post(f"/api/v1/datasets/{ds_id}/process", headers=coord_b_hdr).status_code == 403
    assert c.patch(
        f"/api/v1/datasets/{ds_id}/governance",
        headers=coord_b_hdr,
        json={"min_cohort_size": 3},
    ).status_code == 403

    # Server-side disclosure on /datasets and /datasets/{id} for Researcher:
    # origin_object_id, origin_sha256, check_report, and identifier fields are all redacted server-side!
    cat = c.get("/api/v1/datasets", headers=tokens["researcher"]).json()
    assert cat[0]["origin_object_id"] == ""
    assert cat[0]["origin_sha256"] == ""
    detail = c.get(f"/api/v1/datasets/{ds_id}", headers=tokens["researcher"]).json()
    assert detail["origin_object_id"] == ""
    assert detail["check_report"] == {}
    field_names = {f["field_name"] for f in detail["fields"]}
    assert "ccc_number" not in field_names
    assert "age" in field_names

    # Dedicated project-scoped safe dictionary endpoint
    proj_id = c.post(
        "/api/v1/projects",
        headers=tokens["researcher"],
        json={"title": "Dictionary Test Project"},
    ).json()["project_id"]

    # Without Approved DAR -> 403; Non-member -> 403
    assert c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/dictionary", headers=tokens["researcher"]).status_code == 403
    assert c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/dictionary", headers=tokens["researcher_b"]).status_code == 403

    # Approve DAR BEFORE dataset is processed -> 409 Conflict
    dar = c.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={"project_id": proj_id, "dataset_id": ds_id, "purpose": "Analysis", "benefit": "Care"},
    ).json()
    c.post(
        f"/api/v1/access-requests/{dar['request_id']}/review",
        headers=tokens["custodian"],
        json={"decision": "approve", "download_allowed": False},
    )
    assert c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/dictionary", headers=tokens["researcher"]).status_code == 409

    # Process dataset -> AnalysisReady; unaccepted translation hidden & identifiers stripped server-side
    c.patch(
        f"/api/v1/datasets/{ds_id}/dictionary/age",
        headers=tokens["coordinator"],
        json={"suggested_translation": "Draft Age"},
    )
    prepare_dataset(c, tokens["coordinator"], ds_id)
    assert c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"]).status_code == 200

    dict_resp = c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/dictionary", headers=tokens["researcher"])
    assert dict_resp.status_code == 200
    d_fields = dict_resp.json()["fields"]
    assert all(not f["is_identifier"] for f in d_fields)
    age_f = next(f for f in d_fields if f["field_name"] == "age")
    assert age_f["suggested_translation"] is None


def test_stable_view_pagination_and_iso_date_range_filters(test_env, tokens):
    c = test_env["client"]
    session_factory = test_env["session_factory"]
    ds_id, proj_id, _, _ = _setup_approved_dataset(test_env, tokens)

    # ISO date range filter: 2024-02-01 <= visit_date <= 2024-04-30 matches P2, P3, P4 (3 rows)
    v_resp = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={
            "dataset_id": ds_id,
            "selected_columns": ["visit_date", "score"],
            "row_filters": [
                {"field": "visit_date", "op": "gte", "value": "2024-02-01"},
                {"field": "visit_date", "op": "lte", "value": "2024-04-30"},
            ],
            "limit": 2,
            "offset": 0,
        },
    )
    assert v_resp.status_code == 201, v_resp.text
    view_id = v_resp.json()["view_id"]
    assert v_resp.json()["matched_row_count"] == 3
    assert len(v_resp.json()["rows"]) == 2

    # Paginate page 2 via GET /views/{view_id}/rows -> NO duplicate AnalysisView rows created!
    page2 = c.get(
        f"/api/v1/projects/{proj_id}/views/{view_id}/rows?page=2&pageSize=2",
        headers=tokens["researcher"],
    )
    assert page2.status_code == 200
    p2 = page2.json()
    assert p2["total"] == 3 and p2["page"] == 2 and p2["pageSize"] == 2 and p2["suppressed"] is False
    assert len(p2["items"]) == 1
    assert p2["items"][0]["visit_date"] == "2024-04-20"

    with session_factory() as db:
        assert db.query(AnalysisView).count() == 1

    # Cross-project IDOR & missing view blocked
    assert c.get(f"/api/v1/projects/{proj_id}/views/{view_id}/rows", headers=tokens["researcher_b"]).status_code == 403
    assert c.get(f"/api/v1/projects/{proj_id}/views/no-such-view/rows", headers=tokens["researcher"]).status_code == 404

    # Min cohort size suppression on GET /views/{view_id}/rows
    c.patch(
        f"/api/v1/datasets/{ds_id}/governance",
        headers=tokens["custodian"],
        json={"min_cohort_size": 10},
    )
    suppressed = c.get(
        f"/api/v1/projects/{proj_id}/views/{view_id}/rows?page=1&pageSize=2",
        headers=tokens["researcher"],
    )
    assert suppressed.status_code == 200
    assert suppressed.json()["suppressed"] is True
    assert suppressed.json()["items"] == []
    assert suppressed.json()["total"] == 0

    # ISO datetime string comparison & non-date string safely return 0 matches without crashing
    c.patch(f"/api/v1/datasets/{ds_id}/governance", headers=tokens["custodian"], json={"min_cohort_size": 1})
    dt_view = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={
            "dataset_id": ds_id,
            "selected_columns": ["visit_date"],
            "row_filters": [{"field": "visit_date", "op": "gt", "value": "2024-04-20T00:00:00Z"}],
        },
    )
    assert dt_view.status_code == 201
    assert dt_view.json()["matched_row_count"] == 1

    bad_dt = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={
            "dataset_id": ds_id,
            "selected_columns": ["visit_date"],
            "row_filters": [{"field": "visit_date", "op": "lt", "value": "not-a-date"}],
        },
    )
    assert bad_dt.status_code == 201 and bad_dt.json()["matched_row_count"] == 0


def test_cookie_csrf_protection_and_oidc_callback(test_env):
    c = test_env["client"]

    # Sign in via browser login -> receives BOTH tre_session and tre_csrf cookies
    login = c.post(
        "/api/v1/auth/login",
        data={"email": "ezer.kang@howard.edu"},
        follow_redirects=False,
    )
    assert login.status_code == 303
    csrf_cookie = login.cookies.get("tre_csrf")
    assert csrf_cookie

    # Cross-origin cookie-authenticated POST is rejected with 403 csrf_failed
    evil = c.post(
        "/api/v1/projects",
        json={"title": "CSRF Attack"},
        headers={"Origin": "https://evil.example"},
    )
    assert evil.status_code == 403
    assert evil.json()["error"]["code"] == "csrf_failed"

    # Mismatched X-CSRF-Token header is rejected with 403 csrf_failed
    bad_hdr = c.post(
        "/api/v1/projects",
        json={"title": "Bad CSRF Header"},
        headers={"X-CSRF-Token": "wrong-token"},
    )
    assert bad_hdr.status_code == 403

    # Matching X-CSRF-Token + same-origin succeeds
    ok = c.post(
        "/api/v1/projects",
        json={"title": "Valid Cookie Project"},
        headers={"X-CSRF-Token": csrf_cookie},
    )
    assert ok.status_code == 201

    # Logout clears cookies
    out = c.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_cookie})
    assert out.status_code == 204

    # OIDC callback in dev_stub mode is forbidden
    assert c.get("/api/v1/auth/callback?code=abc&state=xyz").status_code == 403

    # Test OIDC login redirect + callback in oidc_jwks mode
    oidc_settings = Settings(
        environment="staging",
        auth_mode="oidc_jwks",
        oidc_issuer="https://idp.example.org",
        oidc_token_url="https://idp.example.org/oauth/token",
        oidc_client_id="tre-web",
        oidc_client_secret="top-secret",
        oidc_redirect_uri="https://tre.example.org/api/v1/auth/callback",
    )
    oidc_app = create_app(settings=oidc_settings, seed_on_startup=False)
    session_factory = test_env["session_factory"]
    storage = InMemoryWormStorage()
    fake_idp = MagicMock(spec=TREIdentityProvider)
    fake_idp.verify.return_value = AuthenticatedPrincipal(
        user_id="user-kang",
        email="ezer.kang@howard.edu",
        name="Dr. Ezer Kang",
        role=UserRole.RESEARCHER,
    )

    def _override_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    oidc_app.dependency_overrides[get_db] = _override_db
    oidc_app.dependency_overrides[get_storage] = lambda: storage
    oidc_app.dependency_overrides[get_app_settings] = lambda: oidc_settings
    oidc_app.dependency_overrides[get_identity_provider] = lambda: fake_idp

    with TestClient(oidc_app, base_url="https://testserver") as oc:
        redir = oc.get("/api/v1/auth/login", follow_redirects=False)
        assert redir.status_code == 302
        assert "https://idp.example.org/authorize?" in redir.headers["location"]
        state = redir.cookies.get("tre_oidc_state")
        assert state

        # Bad state -> 401
        assert oc.get("/api/v1/auth/callback?code=123&state=wrong").status_code == 401

        # Token endpoint HTTP error -> 401
        with patch("app.api.v1.auth.httpx.post", side_effect=RuntimeError("idp down")):
            assert oc.get(f"/api/v1/auth/callback?code=123&state={state}").status_code == 401

        # Missing token in response -> 401
        empty_resp = MagicMock()
        empty_resp.raise_for_status.return_value = None
        empty_resp.json.return_value = {}
        with patch("app.api.v1.auth.httpx.post", return_value=empty_resp):
            assert oc.get(f"/api/v1/auth/callback?code=123&state={state}").status_code == 401

        # Valid exchange -> 303 redirect + tre_session + tre_csrf cookies
        good_resp = MagicMock()
        good_resp.raise_for_status.return_value = None
        good_resp.json.return_value = {"id_token": "signed.jwt.token"}
        with patch("app.api.v1.auth.httpx.post", return_value=good_resp):
            cb = oc.get(f"/api/v1/auth/callback?code=123&state={state}", follow_redirects=False)
        assert cb.status_code == 303
        assert cb.headers["location"] == "/"
        assert cb.cookies.get("tre_session") == "signed.jwt.token"
        assert cb.cookies.get("tre_csrf")
