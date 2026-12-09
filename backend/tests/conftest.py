"""Shared pytest fixtures: isolated DB, Soft-WORM storage, FastAPI TestClient, personas, and Kisumu CSV fixtures."""

from __future__ import annotations

import atexit
import os
import shutil
import tempfile
from pathlib import Path

# D05 test isolation: app.core.database builds its default engine at import time, and a TestClient started
# without the test_env fixture uses it. Point the defaults at a throwaway folder *before* importing the app,
# so tests never touch the developer's tre_local.db or .tre_vault.
_DEFAULT_STATE_DIR = tempfile.mkdtemp(prefix="tre-tests-")
os.environ["TRE_DATABASE_URL"] = f"sqlite:///{_DEFAULT_STATE_DIR}/default.db"
os.environ["TRE_LOCAL_STORAGE_DIR"] = f"{_DEFAULT_STATE_DIR}/vault"
atexit.register(shutil.rmtree, _DEFAULT_STATE_DIR, ignore_errors=True)

import pytest  # noqa: E402
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.deps import get_app_settings, get_identity_provider, get_notification_service, get_storage
from app.core.config import Settings
from app.core.database import Base, get_db
from app.core.rate_limit import rate_limiter
from app.core.security import TREIdentityProvider
from app.main import create_app
from app.services.notifications import AsyncNotificationService
from app.services.seed import seed_demo_users
from app.services.storage import LocalWormStorage

# Matches Anu's synthetic Kisumu HIV + PHQ-9 dataset schema (identifiers + Swahili + mixed dates + LDL/99999)
KISUMU_RAW_CSV = (
    "patient_id,ccc_number,participant_name,phone_number,village,date_of_birth,age,sex,visit_date,"
    "on_art,art_start_date,viral_load_copies_ml,cd4_count,missed_doses_7d,pmtct_enrolled,ltfu_flag,"
    "transfer_status,phq9_q1,phq9_q2,phq9_q3,phq9_q4,phq9_q5,phq9_q6,phq9_q7,phq9_q8,phq9_q9\n"
    "KSM-0001,13939-47649,Wanjiku Oloo,+254717075364,Bandani,17-Feb-74,50,F,2025-06-21,No,,236766,268,,La,No,,2,2,1,2,2,2,2,2,3\n"
    "KSM-0002,13939-77233,Achieng Wekesa,+254709320819,Migosi,13/07/1961,63,Mwanamke,18/04/2025,Ndiyo,12/02/2024,LDL,1100,3,No,No,,2,1,3,3,1,2,3,3,1\n"
    "KSM-0003,13939-77012,Kiprono Owuor,+254776804571,Kolwa,17/05/1962,62,Mwanaume,14/06/2025,No,,118525,99999,,,No,,0,0,0,0,0,0,0,0,0\n"
    "KSM-0004,13939-30284,Akinyi Okoth,+254759972837,Usoma,13/06/1994,30,F,21/03/2025,Ndiyo,24/11/2024,LDL,1004,1,Ndiyo,No,TI,2,1,1,1,0,0,0,2,1\n"
    "KSM-0005,13939-70138,Akinyi Mutua,+254731860320,Dunga,6-Dec-82,42,Mwanamke,2025-03-09,Yes,10/10/2017,820,132,1,La,La,TO,0,0,1,0,0,0,0,0,0\n"
).encode("utf-8")

KISUMU_BAD_SHAPE_CSV = (
    "patient_id,age\n"
    "KSM-0001,50\n"
    "KSM-0002,63\n"
).encode("utf-8")

KISUMU_DICTIONARY_CSV = (
    "field_name,label,source_label,data_type,is_identifier,allowed_values,notes\n"
    "patient_id,Study participant ID,PID,string,false,KSM-0001..,Study pseudonym\n"
    "ccc_number,Clinic CCC number,Nambari ya CCC,string,true,,Direct identifier\n"
    "participant_name,Participant name,Jina,string,true,,Direct identifier\n"
    "phone_number,Phone number,Simu,string,true,,Direct identifier\n"
    "village,Village,Kijiji,string,true,,Quasi-identifier\n"
    "date_of_birth,Date of birth,Tarehe ya kuzaliwa,date,true,,Quasi-identifier\n"
    "age,Age (years),Umri,integer,false,18-64,\n"
    "sex,Sex,Jinsia,category,false,\"F, M\",Site writes Mwanamke/Mwanaume\n"
    "visit_date,Baseline visit date,Tarehe ya ziara,date,false,2025,\n"
    "on_art,Currently on ART,Anatumia ARV,boolean,false,\"Yes, No\",\n"
).encode("utf-8")

KISUMU_LOCAL_TERMS_CSV = (
    "term,definition\n"
    "CCC,Comprehensive Care Centre: HIV clinic within a Kenyan health facility.\n"
    "LDL,Lower than Detectable Limit: lab could not detect virus.\n"
    "99999,Site code meaning test not done.\n"
).encode("utf-8")


@pytest.fixture()
def test_env(tmp_path: Path):
    rate_limiter.reset()
    db_file = tmp_path / "test_tre.db"
    vault_dir = tmp_path / "vault"
    settings = Settings(
        environment="test",
        database_url=f"sqlite:///{db_file}",
        storage_backend="local",
        local_storage_dir=str(vault_dir),
        auth_mode="dev_stub",
        jwt_secret="test-only-jwt-secret-key-32-bytes-minimum!",
        default_min_cohort_size=1,
    )
    engine = create_engine(settings.database_url, connect_args={"check_same_thread": False}, future=True)
    SessionTesting = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    import app.models.entities  # noqa: F401

    Base.metadata.create_all(bind=engine)
    db = SessionTesting()
    seed_demo_users(db)
    db.close()

    storage = LocalWormStorage(vault_dir)
    idp = TREIdentityProvider(settings)
    notifs = AsyncNotificationService(settings)

    app = create_app(settings=settings, seed_on_startup=False)

    def override_get_db():
        session = SessionTesting()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_identity_provider] = lambda: idp
    app.dependency_overrides[get_notification_service] = lambda: notifs
    app.dependency_overrides[get_app_settings] = lambda: settings

    client = TestClient(app, raise_server_exceptions=False)
    yield {
        "client": client,
        "session_factory": SessionTesting,
        "storage": storage,
        "idp": idp,
        "notifications": notifs,
        "settings": settings,
    }
    rate_limiter.reset()
    engine.dispose()


def auth_headers(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/dev-login", json={"email": email})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    # Clear dev-login HttpOnly cookie so shared TestClient only authenticates via explicit Bearer headers
    client.cookies.clear()
    return {"Authorization": f"Bearer {token}"}


def prepare_dataset(client: TestClient, headers: dict[str, str], dataset_id: str) -> None:
    """UC-5: the coordinator prepares the dictionary; processing requires it (screen S-06 order)."""
    resp = client.post(f"/api/v1/datasets/{dataset_id}/prepare", headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["is_prepared"] is True


@pytest.fixture()
def tokens(test_env):
    c = test_env["client"]
    return {
        "coordinator": auth_headers(c, "amina.kamau@hospital.ke"),
        "researcher": auth_headers(c, "ezer.kang@howard.edu"),
        "researcher_b": auth_headers(c, "linnea.osei@research.example"),
        "custodian": auth_headers(c, "daniel.okoro@nih.example"),
        "admin": auth_headers(c, "admin@globalhealthtre.org"),
    }
