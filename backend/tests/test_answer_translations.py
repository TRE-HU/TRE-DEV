"""Option A (answer translation + server-side MyMemory proxy), Option B preservation, and Alembic 0003 tests."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from types import SimpleNamespace

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.api.deps import get_translator
from app.core.config import Settings
from app.core.exceptions import DomainValidationError, ServiceUnavailableError
from app.services.processing import deidentify_csv_bytes, transform_column_values
from app.services.translation import (
    LocalClinicalTranslationService,
    normalize_translation_text,
    validate_single_answer_term,
)
from tests.conftest import KISUMU_DICTIONARY_CSV, KISUMU_LOCAL_TERMS_CSV, KISUMU_RAW_CSV, auth_headers, prepare_dataset

DELHI_CSV = (
    "patient_id,age,visit_date,sex,viral_load_copies_ml,cd4_count,on_art,ltfu_flag\n"
    "DEL-01,34,2025-04-01,F,LDL,520,हाँ,नहीं\n"
    "DEL-02,41,2025-04-02,M,450,410,जी हाँ,नहीं\n"
    "DEL-03,29,2025-04-03,F,2200,190,पता नहीं,हाँ\n"
    "DEL-04,52,2025-04-04,M,120,610,शायद,नहीं\n"
).encode("utf-8")


class _StubTranslator:
    """Deterministic fake TranslationProvider for endpoint & audit testing without live network calls."""

    def __init__(self, reply: str | Exception = "Hell yeah.") -> None:
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def suggest(self, source_label: str, field_name: str) -> str:
        return f"Suggested {field_name}"

    def suggest_answer(self, value: str, language: str) -> str:
        clean_val, clean_lang = validate_single_answer_term(value, language)
        self.calls.append((clean_val, clean_lang))
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def _upload_delhi(client, headers) -> str:
    resp = client.post(
        "/api/v1/datasets/upload",
        headers=headers,
        files={"file": ("delhi-demo.csv", DELHI_CSV, "text/csv")},
        data={"title": "Delhi follow-up 2025", "site": "Synthetic Delhi clinic"},
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["status"] == "Checked"
    return resp.json()["dataset_id"]


def test_validate_single_answer_term_and_mymemory_unit(monkeypatch: pytest.MonkeyPatch):
    # Clean validation + HTML entity unescaping
    assert validate_single_answer_term(" जी हाँ ", "HI") == ("जी हाँ", "hi")
    assert normalize_translation_text("Hell yeah.&#10;  &amp; sure") == "Hell yeah. & sure"

    # Rejects empty, CSV rows / newlines / overly long payloads, or unsupported languages (prevents PII leakage)
    with pytest.raises(DomainValidationError):
        validate_single_answer_term("   ", "hi")
    with pytest.raises(DomainValidationError):
        validate_single_answer_term("DEL-01,Wanjiku Oloo,+254717", "hi")
    with pytest.raises(DomainValidationError):
        validate_single_answer_term("line1\nline2", "sw")
    with pytest.raises(DomainValidationError):
        validate_single_answer_term("x" * 81, "sw")
    with pytest.raises(DomainValidationError):
        validate_single_answer_term("Ndiyo", "en")

    # Mocked httpx responses for LocalClinicalTranslationService.suggest_answer
    svc = LocalClinicalTranslationService(
        Settings(translation_api_url="https://api.mymemory.translated.net/get", require_https_externals=True)
    )
    captured: dict[str, object] = {}

    class _FakeResp:
        def __init__(self, payload: dict) -> None:
            self._payload = payload

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return self._payload

    def _ok_get(url, params=None, timeout=None, **kwargs):
        captured["url"] = url
        captured["params"] = params
        captured["follow_redirects"] = kwargs.get("follow_redirects")
        return _FakeResp({"responseStatus": 200, "responseData": {"translatedText": "Hell yeah.&#10;"}})

    monkeypatch.setattr("app.services.translation.httpx.get", _ok_get)
    assert svc.suggest_answer("जी हाँ", "hi") == "Hell yeah."
    assert captured["params"] == {"q": "जी हाँ", "langpair": "hi|en"}
    assert captured["follow_redirects"] is False

    # Quota finished -> 503 ServiceUnavailableError
    monkeypatch.setattr(
        "app.services.translation.httpx.get",
        lambda url, params=None, timeout=None, **kwargs: _FakeResp({"quotaFinished": True, "responseStatus": 429}),
    )
    with pytest.raises(ServiceUnavailableError, match="daily limit"):
        svc.suggest_answer("जी हाँ", "hi")

    # Non-200 / empty translation -> 503
    monkeypatch.setattr(
        "app.services.translation.httpx.get",
        lambda url, params=None, timeout=None, **kwargs: _FakeResp({"responseStatus": 500, "responseData": {}}),
    )
    with pytest.raises(ServiceUnavailableError):
        svc.suggest_answer("जी हाँ", "hi")

    monkeypatch.setattr(
        "app.services.translation.httpx.get",
        lambda url, params=None, timeout=None, **kwargs: _FakeResp({"responseStatus": 200, "responseData": {"translatedText": "   "}}),
    )
    with pytest.raises(ServiceUnavailableError):
        svc.suggest_answer("जी हाँ", "hi")

    # Network failure -> 503
    def _boom(*args, **kwargs):
        raise RuntimeError("network down")

    monkeypatch.setattr("app.services.translation.httpx.get", _boom)
    with pytest.raises(ServiceUnavailableError, match="could not be reached"):
        svc.suggest_answer("जी हाँ", "hi")

    # Misconfigured / non-HTTPS URL rejected
    with pytest.raises(ServiceUnavailableError):
        LocalClinicalTranslationService(Settings(translation_api_url="")).suggest_answer("Ndiyo", "sw")
    with pytest.raises(ServiceUnavailableError):
        LocalClinicalTranslationService(
            Settings(translation_api_url="http://insecure.example/get", require_https_externals=True)
        ).suggest_answer("Ndiyo", "sw")


def test_answer_translations_end_to_end_proxy_audit_and_processing(test_env, tokens):
    c = test_env["client"]
    stub = _StubTranslator("Hell yeah.")
    c.app.dependency_overrides[get_translator] = lambda: stub

    ds_id = _upload_delhi(c, tokens["coordinator"])

    # 1. Server-side single-word suggest proxy
    sug = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations/suggest",
        headers=tokens["coordinator"],
        json={"value": "जी हाँ", "language": "hi"},
    )
    assert sug.status_code == 200, sug.text
    assert sug.json() == {"translated_text": "Hell yeah."}
    assert stub.calls == [("जी हाँ", "hi")]

    # Researcher cannot invoke coordinator translation endpoints
    forb = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations/suggest",
        headers=tokens["researcher"],
        json={"value": "जी हाँ", "language": "hi"},
    )
    assert forb.status_code == 403

    # Multi-cell/CSV payload rejected with 422 and audited as failed
    bad = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations/suggest",
        headers=tokens["coordinator"],
        json={"value": "DEL-01,John Doe,Yes", "language": "hi"},
    )
    assert bad.status_code == 422

    # 2. Save initial detected answers (unanswered) then confirm Yes / No / Unknown / Keep
    items_payload = [
        {
            "value": "हाँ",
            "columns": {"on_art": 1, "ltfu_flag": 1},
            "total": 2,
            "language": "hi",
            "suggestion": "Yes",
            "suggested_by": "built-in dictionary",
            "answer": "Yes",
            "decided_by": "built-in dictionary, confirmed by Dr. Amina Kamau",
        },
        {
            "value": "नहीं",
            "columns": {"ltfu_flag": 3},
            "total": 3,
            "language": "hi",
            "suggestion": "No",
            "suggested_by": "built-in dictionary",
            "answer": "No",
            "decided_by": "built-in dictionary, confirmed by Dr. Amina Kamau",
        },
        {
            "value": "जी हाँ",
            "columns": {"on_art": 1},
            "total": 1,
            "language": "hi",
            "suggestion": "Yes",
            "suggested_by": "online translator",
            "online_text": "Hell yeah.",
            "answer": "Yes",
            "decided_by": "online translator, confirmed by Dr. Amina Kamau",
        },
        {
            "value": "पता नहीं",
            "columns": {"on_art": 1},
            "total": 1,
            "language": "hi",
            "suggestion": "Unknown",
            "suggested_by": "built-in dictionary",
            "answer": "Unknown",
            "decided_by": "Dr. Amina Kamau",
        },
        {
            "value": "शायद",
            "columns": {"on_art": 1},
            "total": 1,
            "language": "hi",
            "answer": "Keep",
            "decided_by": "Dr. Amina Kamau",
        },
    ]
    saved = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations",
        headers=tokens["coordinator"],
        json={"items": items_payload},
    )
    assert saved.status_code == 200, saved.text
    assert saved.json()["dataset_id"] == ds_id
    assert len(saved.json()["items"]) == 5

    # Coordinator detail returns saved answer_translations; researcher detail redacts them
    coord_detail = c.get(f"/api/v1/coordinator/datasets/{ds_id}", headers=tokens["coordinator"])
    assert coord_detail.status_code == 200
    assert len(coord_detail.json()["answer_translations"]) == 5
    res_detail = c.get(f"/api/v1/datasets/{ds_id}", headers=tokens["researcher"])
    assert res_detail.status_code == 200
    assert res_detail.json()["answer_translations"] == []

    # 3. Process dataset -> confirmed answers applied per column before built-in normalization
    prepare_dataset(c, tokens["coordinator"], ds_id)
    proc = c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={"identifier_mode": "drop"})
    assert proc.status_code == 200, proc.text
    analysis_obj_id = proc.json()["analysis_object_id"]
    raw_analysis = test_env["storage"].get(analysis_obj_id).decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(raw_analysis)))
    assert [(r["on_art"], r["ltfu_flag"]) for r in rows] == [
        ("Yes", "No"),      # हाँ -> Yes, नहीं -> No
        ("Yes", "No"),      # जी हाँ -> Yes, नहीं -> No
        ("", "Yes"),        # पता नहीं -> Unknown (blank), हाँ -> Yes
        ("शायद", "No"),     # शायद -> Keep as written, नहीं -> No
    ]

    # 4. Once AnalysisReady (no longer Checked), save/suggest must return 409 StateConflictError
    conflict_save = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations",
        headers=tokens["coordinator"],
        json={"items": items_payload},
    )
    assert conflict_save.status_code == 409
    conflict_suggest = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations/suggest",
        headers=tokens["coordinator"],
        json={"value": "जी हाँ", "language": "hi"},
    )
    assert conflict_suggest.status_code == 409

    # 5. Audit trail recorded both online translation requests and confirmed answer translations
    activity = c.get(f"/api/v1/coordinator/datasets/{ds_id}/activity?page=1&pageSize=25", headers=tokens["coordinator"])
    assert activity.status_code == 200
    actions = {ev["action"] for ev in activity.json()["items"]}
    assert "online_translation_requested" in actions
    assert "answer_translations_confirmed" in actions


def test_suggest_proxy_returns_503_when_upstream_fails(test_env, tokens):
    c = test_env["client"]
    c.app.dependency_overrides[get_translator] = lambda: _StubTranslator(
        ServiceUnavailableError("The online translator's free daily limit is used up. Choose the answer yourself.")
    )
    ds_id = _upload_delhi(c, tokens["coordinator"])
    resp = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations/suggest",
        headers=tokens["coordinator"],
        json={"value": "जी हाँ", "language": "hi"},
    )
    assert resp.status_code == 503
    assert "daily limit" in resp.json()["error"]["message"]


def test_option_b_import_preserves_existing_definitions_and_dict_keeps_suggestions_unaccepted(test_env, tokens):
    c = test_env["client"]
    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        files={"file": ("kisumu.csv", KISUMU_RAW_CSV, "text/csv")},
        data={"title": "Kisumu Option B", "site": "Kisumu"},
    )
    assert up.status_code == 201
    ds_id = up.json()["dataset_id"]

    # Define LDL manually first
    define = c.post(
        f"/api/v1/datasets/{ds_id}/local-terms",
        headers=tokens["coordinator"],
        json={"term": "LDL", "definition": "Coordinator custom LDL definition"},
    )
    assert define.status_code == 201

    # Import CSV where LDL has empty definition -> existing coordinator definition MUST be preserved
    csv_with_blank = b"term,definition\nLDL,\nCCC,Comprehensive Care Centre\n"
    imp = c.post(
        f"/api/v1/datasets/{ds_id}/local-terms/import",
        headers=tokens["coordinator"],
        files={"file": ("terms.csv", csv_with_blank, "text/csv")},
    )
    assert imp.status_code == 200
    by_term = {t["term"]: t["definition"] for t in imp.json()}
    assert by_term["LDL"] == "Coordinator custom LDL definition"
    assert by_term["CCC"] == "Comprehensive Care Centre"

    # Dictionary import must NOT auto-accept machine translation suggestions
    dict_imp = c.post(
        f"/api/v1/datasets/{ds_id}/dictionary/import",
        headers=tokens["coordinator"],
        files={"file": ("dict.csv", KISUMU_DICTIONARY_CSV, "text/csv")},
    )
    assert dict_imp.status_code == 200
    on_art = next(f for f in dict_imp.json() if f["field_name"] == "on_art")
    assert on_art["suggested_translation"] is not None
    assert on_art["translation_accepted"] is False


def test_deidentify_csv_bytes_rejects_hash_mode_and_keep_override():
    field = SimpleNamespace(field_name="patient_id", is_identifier=True, data_type="string")
    on_art = SimpleNamespace(field_name="on_art", is_identifier=False, data_type="boolean")
    raw = b"patient_id,on_art\nP-1,Ndiyo\n"
    # Hash mode was removed; identifier columns are always dropped
    with pytest.raises(DomainValidationError):
        deidentify_csv_bytes(raw, [field, on_art], identifier_mode="hash")
    with pytest.raises(DomainValidationError):
        transform_column_values(["P-1"], is_identifier=True, mode="hash")
    # Keep override bypasses built-in Ndiyo -> Yes normalization
    out_keep, _, _ = deidentify_csv_bytes(
        raw,
        [field, on_art],
        identifier_mode="drop",
        answer_translations=[{"value": "Ndiyo", "columns": {"on_art": 1}, "answer": "Keep"}],
    )
    rows = list(csv.DictReader(io.StringIO(out_keep.decode("utf-8"))))
    assert rows == [{"on_art": "Ndiyo"}]


def test_alembic_0003_upgrade_and_downgrade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from app.core.config import get_settings

    backend_dir = Path(__file__).resolve().parent.parent
    db_file = tmp_path / "alembic_0003.db"
    monkeypatch.setenv("TRE_DATABASE_URL", f"sqlite:///{db_file}")
    get_settings.cache_clear()
    try:
        cfg = Config(str(backend_dir / "alembic.ini"))
        cfg.set_main_option("script_location", str(backend_dir / "alembic"))

        command.upgrade(cfg, "head")
        eng = create_engine(f"sqlite:///{db_file}")
        cols = {c["name"] for c in inspect(eng).get_columns("datasets")}
        assert "answer_translations_json" in cols
        eng.dispose()

        command.downgrade(cfg, "0002_accounts_profile")
        eng2 = create_engine(f"sqlite:///{db_file}")
        cols_after = {c["name"] for c in inspect(eng2).get_columns("datasets")}
        assert "answer_translations_json" not in cols_after
        eng2.dispose()

        command.upgrade(cfg, "head")
    finally:
        monkeypatch.delenv("TRE_DATABASE_URL", raising=False)
        get_settings.cache_clear()


def test_translation_privacy_boundaries_type_upgrade_and_dictionary_redaction(test_env, tokens):
    """Verify server-side PII protection on online translation, post-translation filterable types, and TRE-08 redaction."""
    c = test_env["client"]
    stub = _StubTranslator("Yes")
    c.app.dependency_overrides[get_translator] = lambda: stub

    # Upload CSV containing both an identifier column (participant_name) and non-English boolean columns
    csv_with_pii = (
        "patient_id,age,visit_date,participant_name,on_art,ltfu_flag\n"
        "DEL-01,34,2025-04-01,Wanjiku Oloo,हाँ,नहीं\n"
        "DEL-02,41,2025-04-02,Priya Sharma,जी हाँ,नहीं\n"
        "DEL-03,29,2025-04-03,Amit Patel,पता नहीं,हाँ\n"
        "DEL-04,52,2025-04-04,Neha Verma,शायद,नहीं\n"
    ).encode("utf-8")
    up = c.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        files={"file": ("delhi-pii.csv", csv_with_pii, "text/csv")},
        data={"title": "Delhi Privacy Check", "site": "Delhi"},
    )
    assert up.status_code == 201, up.text
    ds_id = up.json()["dataset_id"]

    # 1. Attempting to send an identifier value ("Wanjiku Oloo") or arbitrary string to MyMemory MUST fail (422)
    #    and MUST NOT reach the upstream translator or store raw PII in the audit ledger
    pii_req = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations/suggest",
        headers=tokens["coordinator"],
        json={"value": "Wanjiku Oloo", "language": "hi"},
    )
    assert pii_req.status_code == 422
    assert stub.calls == []

    # Verify rejected PII text was NOT written to audit details
    audit_rows = c.get("/api/v1/audit?action=online_translation_requested", headers=tokens["custodian"])
    assert audit_rows.status_code == 200
    assert "Wanjiku Oloo" not in audit_rows.text

    # 2. Attempting to save answer translations targeting an identifier column MUST fail (422)
    bad_col = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations",
        headers=tokens["coordinator"],
        json={
            "items": [
                {"value": "Wanjiku Oloo", "columns": {"participant_name": 1}, "total": 1, "language": "hi", "answer": "Keep"}
            ]
        },
    )
    assert bad_col.status_code == 422

    # 3. Valid non-identifier term succeeds -> confirm answers -> process upgrades data_type for Explore filtering
    ok_sug = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations/suggest",
        headers=tokens["coordinator"],
        json={"value": "जी हाँ", "language": "hi"},
    )
    assert ok_sug.status_code == 200
    assert stub.calls == [("जी हाँ", "hi")]

    save_ok = c.post(
        f"/api/v1/datasets/{ds_id}/answer-translations",
        headers=tokens["coordinator"],
        json={
            "items": [
                {"value": "हाँ", "columns": {"on_art": 1, "ltfu_flag": 1}, "total": 2, "language": "hi", "answer": "Yes"},
                {"value": "नहीं", "columns": {"ltfu_flag": 3}, "total": 3, "language": "hi", "answer": "No"},
                {"value": "जी हाँ", "columns": {"on_art": 1}, "total": 1, "language": "hi", "answer": "Yes"},
                {"value": "पता नहीं", "columns": {"on_art": 1}, "total": 1, "language": "hi", "answer": "Unknown"},
                {"value": "शायद", "columns": {"on_art": 1}, "total": 1, "language": "hi", "answer": "Keep"},
            ]
        },
    )
    assert save_ok.status_code == 200

    prepare_dataset(c, tokens["coordinator"], ds_id)
    proc = c.post(f"/api/v1/datasets/{ds_id}/process", headers=tokens["coordinator"], json={"identifier_mode": "drop"})
    assert proc.status_code == 200, proc.text
    fields_by_name = {f["field_name"]: f for f in proc.json()["fields"]}
    # ltfu_flag is now pure Yes/No -> upgraded from string to boolean so researchers can filter it
    assert fields_by_name["ltfu_flag"]["data_type"] == "boolean"
    # on_art has Yes + Keep('शायद') -> upgraded from string to category with allowed_values
    assert fields_by_name["on_art"]["data_type"] == "category"
    assert "Yes" in fields_by_name["on_art"]["allowed_values"]
    assert "शायद" in fields_by_name["on_art"]["allowed_values"]

    # 4. FAIR dictionary translation acceptance promotion & un-acceptance redaction (TRE-08)
    accept = c.patch(
        f"/api/v1/datasets/{ds_id}/dictionary/on_art",
        headers=tokens["coordinator"],
        json={"suggested_translation": "Currently on ART", "translation_accepted": True},
    )
    assert accept.status_code == 200
    assert accept.json()["accepted_translation"] == "Currently on ART"
    assert accept.json()["translation_accepted"] is True

    # Un-accept -> researcher MUST NOT see accepted_translation or suggested_translation
    unaccept = c.patch(
        f"/api/v1/datasets/{ds_id}/dictionary/on_art",
        headers=tokens["coordinator"],
        json={"translation_accepted": False},
    )
    assert unaccept.status_code == 200
    res_view = c.get(f"/api/v1/datasets/{ds_id}", headers=tokens["researcher"])
    assert res_view.status_code == 200
    res_on_art = next(f for f in res_view.json()["fields"] if f["field_name"] == "on_art")
    assert res_on_art["suggested_translation"] is None
    assert res_on_art["accepted_translation"] is None

