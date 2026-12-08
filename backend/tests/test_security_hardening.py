"""Security & privacy hardening tests covering OWASP Top 10:2025, IDOR, Safe Outputs, PKCE, CSRF, rate limits & state guards."""

from __future__ import annotations

import csv
import io
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_app_settings, get_identity_provider, get_storage
from app.core.config import DEFAULT_DEV_JWT_SECRET, Settings
from app.core.database import get_db
from app.core.rate_limit import rate_limiter
from app.core.security import AuthenticatedPrincipal, TREIdentityProvider
from app.main import create_app
from app.models.entities import User, UserRole
from app.services.analysis import FilterClause, apply_row_filters
from app.services.processing import deidentify_csv_bytes
from app.services.storage import InMemoryWormStorage
from tests.conftest import KISUMU_BAD_SHAPE_CSV, KISUMU_RAW_CSV, auth_headers, prepare_dataset


def test_cross_coordinator_idempotency_key_blocked(test_env, tokens):
    """A01 IDOR: Coordinator B cannot retrieve Coordinator A's dataset by reusing Idempotency-Key."""
    c = test_env["client"]
    db = test_env["session_factory"]()
    try:
        db.add(
            User(
                user_id="user-coord-b",
                name="Coordinator B",
                email="coord.b@hospital.example",
                role=UserRole.COORDINATOR.value,
                site="Site B",
            )
        )
        db.commit()
    finally:
        db.close()

    coord_b = auth_headers(c, "coord.b@hospital.example")

    first = c.post(
        "/api/v1/datasets/upload",
        headers={**tokens["coordinator"], "Idempotency-Key": "shared-upload-key-1"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
        data={"title": "Coord A Private Study"},
    )
    assert first.status_code == 201
    ds_id = first.json()["dataset_id"]

    # Same owner retrying same key -> idempotent replay
    retry = c.post(
        "/api/v1/datasets/upload",
        headers={**tokens["coordinator"], "Idempotency-Key": "shared-upload-key-1"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
        data={"title": "Coord A Private Study"},
    )
    assert retry.status_code == 201 and retry.json()["dataset_id"] == ds_id

    # Different coordinator reusing same key -> 409 OverwriteRejectedError (never returns Coord A's dataset)
    hijack = c.post(
        "/api/v1/datasets/upload",
        headers={**coord_b, "Idempotency-Key": "shared-upload-key-1"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
        data={"title": "Coord B Hijack Attempt"},
    )
    assert hijack.status_code == 409


def test_min_cohort_size_enforced_on_outbound_airlock_view_and_direct_download(test_env, tokens):
    """Safe Outputs: both Outbound Airlock view exports and direct downloads enforce min_cohort_size."""
    c = test_env["client"]

    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
        data={"title": "Small Cohort Study"},
    )
    ds_id = up.json()["dataset_id"]
    prepare_dataset(c, tokens["coordinator"], ds_id)
    assert c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={}).status_code == 200

    # Set min_cohort_size=3 (dataset has 5 rows, so full download passes, but a 2-row filtered view must suppress)
    gov = c.patch(
        f"/api/v1/datasets/{ds_id}/governance",
        headers=tokens["custodian"],
        json={"min_cohort_size": 3},
    )
    assert gov.status_code == 200

    proj_id = c.post("/api/v1/projects", headers=tokens["researcher"], json={"title": "Privacy Study"}).json()[
        "project_id"
    ]
    req_id = c.post(
        "/api/v1/access-requests",
        headers=tokens["researcher"],
        json={"project_id": proj_id, "dataset_id": ds_id, "purpose": "Check privacy", "benefit": "Safe outputs"},
    ).json()["request_id"]
    assert (
        c.post(
            f"/api/v1/access-requests/{req_id}/review",
            headers=tokens["custodian"],
            json={"decision": "approve", "download_allowed": True},
        ).status_code
        == 200
    )

    # Create filtered view matching only 1 row (age == 50) -> suppressed in Explore AND Outbound Airlock export!
    view = c.post(
        f"/api/v1/projects/{proj_id}/views",
        headers=tokens["researcher"],
        json={
            "dataset_id": ds_id,
            "selected_columns": ["age", "sex"],
            "row_filters": [{"field": "age", "op": "eq", "value": "50"}],
        },
    )
    assert view.status_code == 201 and view.json()["suppressed"] is True
    view_id = view.json()["view_id"]

    exp = c.post(
        f"/api/v1/projects/{proj_id}/airlock/exports",
        headers=tokens["researcher"],
        json={"dataset_id": ds_id, "view_id": view_id, "justification": "Export small cohort", "export_format": "csv"},
    )
    assert exp.status_code == 201
    exp_id = exp.json()["export_id"]
    assert (
        c.post(
            f"/api/v1/airlock/exports/{exp_id}/review",
            headers=tokens["custodian"],
            json={"decision": "approve"},
        ).status_code
        == 200
    )

    suppressed_dl = c.get(f"/api/v1/airlock/exports/{exp_id}/download", headers=tokens["researcher"])
    assert suppressed_dl.status_code == 403
    assert "minimum threshold" in suppressed_dl.json()["error"]["message"]

    # Raise min_cohort_size above total dataset row_count (5 < 10) -> direct download must also suppress!
    assert (
        c.patch(
            f"/api/v1/datasets/{ds_id}/governance",
            headers=tokens["custodian"],
            json={"min_cohort_size": 10},
        ).status_code
        == 200
    )
    suppressed_direct = c.get(f"/api/v1/projects/{proj_id}/datasets/{ds_id}/download", headers=tokens["researcher"])
    assert suppressed_direct.status_code == 403
    assert "minimum threshold" in suppressed_direct.json()["error"]["message"]


def test_production_startup_fail_fast_and_hsts():
    """OWASP A02/A05: production mode rejects insecure defaults and emits Strict-Transport-Security."""
    with pytest.raises(RuntimeError, match="dev_stub"):
        create_app(
            Settings(
                environment="prod",
                auth_mode="dev_stub",
                jwt_secret="x" * 40,
                cors_origins="https://tre.example.org",
            ),
            seed_on_startup=False,
        )

    with pytest.raises(RuntimeError, match="TRE_JWT_SECRET"):
        create_app(
            Settings(
                environment="production",
                auth_mode="oidc_jwks",
                jwt_secret=DEFAULT_DEV_JWT_SECRET,
                cors_origins="https://tre.example.org",
            ),
            seed_on_startup=False,
        )

    with pytest.raises(RuntimeError, match="wildcard"):
        create_app(
            Settings(
                environment="prod",
                auth_mode="oidc_jwks",
                jwt_secret="s" * 40,
                cors_origins="*",
            ),
            seed_on_startup=False,
        )

    safe_app = create_app(
        Settings(
            environment="prod",
            auth_mode="oidc_jwks",
            jwt_secret="s" * 40,
            cors_origins="https://tre.example.org",
        ),
        seed_on_startup=False,
    )
    client = TestClient(safe_app)
    resp = client.get("/api/info")
    assert resp.status_code == 200
    assert "max-age=31536000" in resp.headers.get("strict-transport-security", "")


def test_csv_formula_injection_neutralized_while_preserving_negative_numbers():
    """OWASP A05: de-identified CSV escapes spreadsheet formulas (=, +, @, non-numeric -) but keeps negative numbers."""
    fields = [
        SimpleNamespace(field_name="note", is_identifier=False, data_type="string"),
        SimpleNamespace(field_name="delta", is_identifier=False, data_type="float"),
    ]
    raw = (
        "note,delta\n"
        "=CMD|' /C calc'!A0,-12.5\n"
        "+HYPERLINK(\"http://evil.example\"),-3\n"
        "-1+1,4.2\n"
        "@SUM(A1:A2),0\n"
    ).encode("utf-8")
    out, _, _ = deidentify_csv_bytes(raw, fields)
    rows = list(csv.DictReader(io.StringIO(out.decode("utf-8"))))
    assert rows[0]["note"].startswith("'")
    assert rows[0]["delta"] == "-12.5"
    assert rows[1]["note"].startswith("'")
    assert rows[1]["delta"] == "-3"
    assert rows[2]["note"].startswith("'")
    assert rows[3]["note"].startswith("'")


def test_bounded_upload_limits_and_rate_limiting(test_env, tokens):
    """OWASP API4 / A07: bounded reads reject oversized CSV imports (413) and rate limits emit 429."""
    c = test_env["client"]
    settings = test_env["settings"]

    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
        data={"title": "Upload Limit Test"},
    )
    ds_id = up.json()["dataset_id"]

    orig_max = settings.max_upload_bytes
    settings.max_upload_bytes = 64
    try:
        big_csv = b"term,definition\n" + b"T," + b"A" * 200 + b"\n"
        assert (
            c.post(
                f"/api/v1/datasets/{ds_id}/local-terms/import",
                headers=tokens["coordinator"],
                files={"file": ("big_terms.csv", big_csv, "text/csv")},
            ).status_code
            == 413
        )
        assert (
            c.post(
                f"/api/v1/datasets/{ds_id}/dictionary/import",
                headers=tokens["coordinator"],
                files={"file": ("big_dict.csv", big_csv, "text/csv")},
            ).status_code
            == 413
        )
    finally:
        settings.max_upload_bytes = orig_max

    # Rate limit check on dev-login
    orig_max_req = settings.rate_limit_max_requests
    settings.rate_limit_max_requests = 2
    rate_limiter.reset()
    try:
        assert c.post("/api/v1/auth/dev-login", json={"email": "ezer.kang@howard.edu"}).status_code == 200
        assert c.post("/api/v1/auth/dev-login", json={"email": "ezer.kang@howard.edu"}).status_code == 200
        limited = c.post("/api/v1/auth/dev-login", json={"email": "ezer.kang@howard.edu"})
        assert limited.status_code == 429
        assert limited.json()["error"]["code"] == "too_many_requests"
    finally:
        settings.rate_limit_max_requests = orig_max_req
        rate_limiter.reset()
        c.cookies.clear()


def test_local_term_state_guards_and_process_blocks_unresolved_terms(test_env, tokens):
    """UC-3 / PP-3: /process blocks unresolved flagged terms; local terms rejected outside Checked state."""
    c = test_env["client"]

    # CheckFailed dataset rejects local term additions/imports (409)
    bad_up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        files={"file": ("bad.csv", KISUMU_BAD_SHAPE_CSV, "text/csv")},
        data={"title": "Bad Shape"},
    )
    bad_id = bad_up.json()["dataset_id"]
    assert bad_up.json()["status"] == "CheckFailed"
    assert (
        c.post(
            f"/api/v1/datasets/{bad_id}/local-terms",
            headers=tokens["coordinator"],
            json={"term": "LDL", "definition": "Not allowed on CheckFailed"},
        ).status_code
        == 409
    )
    assert (
        c.post(
            f"/api/v1/datasets/{bad_id}/local-terms/import",
            headers=tokens["coordinator"],
            files={"file": ("terms.csv", b"term,definition\nLDL,Low\n", "text/csv")},
        ).status_code
        == 409
    )

    # Checked dataset with unresolved flagged term blocks direct POST /process (422)
    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
        data={"title": "Unresolved Guard Test"},
    )
    ds_id = up.json()["dataset_id"]
    assert (
        c.post(
            f"/api/v1/datasets/{ds_id}/local-terms",
            headers=tokens["coordinator"],
            json={"term": "CHV", "flag_only": True},
        ).status_code
        == 201
    )
    blocked_proc = c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={})
    assert blocked_proc.status_code == 422
    assert "CHV" in blocked_proc.json()["error"]["message"]

    # Define term -> process succeeds -> subsequent local-term edit rejected with 409
    assert (
        c.post(
            f"/api/v1/datasets/{ds_id}/local-terms",
            headers=tokens["coordinator"],
            json={"term": "CHV", "definition": "Community Health Volunteer"},
        ).status_code
        == 201
    )
    prepare_dataset(c, tokens["coordinator"], ds_id)
    assert c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={}).status_code == 200
    assert (
        c.post(
            f"/api/v1/datasets/{ds_id}/local-terms",
            headers=tokens["coordinator"],
            json={"term": "LATE", "definition": "Too late"},
        ).status_code
        == 409
    )


def test_auth_failure_logout_audit_pkce_and_boolean_filters(test_env, tokens):
    """A07 / A09 / UC-8: auth_failed & signed_out audited, PKCE + HTTPS token_url enforced, boolean filter matches Yes/No."""
    c = test_env["client"]

    # Failed login recorded in Audit
    assert c.post("/api/v1/auth/dev-login", json={"email": "nobody@unknown.example"}).status_code == 401
    # Valid cookie login + logout recorded in Audit
    login = c.post("/api/v1/auth/login", data={"email": "ezer.kang@howard.edu"}, follow_redirects=False)
    assert login.status_code == 303
    csrf = login.cookies.get("tre_csrf")
    assert c.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf}).status_code == 204
    c.cookies.clear()

    aud = c.get("/api/v1/audit", headers=tokens["custodian"]).json()
    actions = {row["action"] for row in aud}
    assert "auth_failed" in actions
    assert "signed_out" in actions

    # Boolean filter equivalence: true/false filters match Yes/No cells cleanly
    rows = [{"on_art": "Yes"}, {"on_art": "No"}, {"on_art": ""}]
    assert len(apply_row_filters(rows, [FilterClause(field="on_art", op="eq", value="true")])) == 1
    assert len(apply_row_filters(rows, [FilterClause(field="on_art", op="eq", value="false")])) == 1
    assert len(apply_row_filters(rows, [FilterClause(field="on_art", op="ne", value="true")])) == 2

    # OIDC PKCE + require_https_externals on token_url
    oidc_settings = Settings(
        environment="staging",
        auth_mode="oidc_jwks",
        oidc_issuer="https://idp.example.org",
        oidc_token_url="http://insecure.example.org/oauth/token",
        oidc_client_id="tre-web",
        require_https_externals=True,
    )
    oidc_app = create_app(settings=oidc_settings, seed_on_startup=False)
    session_factory = test_env["session_factory"]
    fake_idp = MagicMock(spec=TREIdentityProvider)
    fake_idp.verify.return_value = AuthenticatedPrincipal("user-kang", "ezer.kang@howard.edu", "Kang", UserRole.RESEARCHER)

    def _override_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    oidc_app.dependency_overrides[get_db] = _override_db
    oidc_app.dependency_overrides[get_storage] = lambda: InMemoryWormStorage()
    oidc_app.dependency_overrides[get_app_settings] = lambda: oidc_settings
    oidc_app.dependency_overrides[get_identity_provider] = lambda: fake_idp

    with TestClient(oidc_app, base_url="https://testserver") as oc:
        redir = oc.get("/api/v1/auth/login", follow_redirects=False)
        assert redir.status_code == 302
        assert "code_challenge=" in redir.headers["location"]
        assert "code_challenge_method=S256" in redir.headers["location"]
        state = redir.cookies.get("tre_oidc_state")
        assert redir.cookies.get("tre_oidc_verifier")

        # HTTP token_url rejected when require_https_externals=True
        assert oc.get(f"/api/v1/auth/callback?code=abc&state={state}").status_code == 401

        # HTTPS token_url sends code_verifier in PKCE exchange
        oidc_settings.oidc_token_url = "https://idp.example.org/oauth/token"
        good_resp = MagicMock()
        good_resp.raise_for_status.return_value = None
        good_resp.json.return_value = {"id_token": "jwt-ok"}
        with patch("app.api.v1.auth.httpx.post", return_value=good_resp) as post_mock:
            cb = oc.get(f"/api/v1/auth/callback?code=abc&state={state}", follow_redirects=False)
            assert cb.status_code == 303
            sent_data = post_mock.call_args.kwargs["data"]
            assert "code_verifier" in sent_data and len(sent_data["code_verifier"]) >= 43
