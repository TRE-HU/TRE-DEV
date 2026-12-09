# Global Health TRE — Backend API

Modular-monolith FastAPI backend implementing **UC-1 through UC-10**, grounded in the team's UML/ADR (`docs/models/`, `docs/architecture/`), Sprint Test Plan (`assignment3/`), and the Kisumu synthetic clinical dataset.

## Core Modules & API Surface

- **Metadata Catalogue & Search** → `/api/v1/datasets`, `/api/v1/search`, `/api/v1/datasets/{id}/dictionary/*`, `/api/v1/datasets/{id}/local-terms*`
- **Inbound Airlock + Soft WORM Vault** → `POST /api/v1/airlock/inbound/upload` (alias `/api/v1/datasets/upload`), `ObjectStorage.put_new()` rejecting overwrite (`409`), automatic `UC-2` Check Report, read-only `UC-4` De-identification writing a separate `analysisObjectId`
- **Data Access Requests (DAR) & Transfer Receipts** → `/api/v1/access-requests*`, Custodian-only `/queue` & `/review`, immutable `TransferReceipt` issued on approval + async non-blocking notifications
- **Workspaces & RBAC** → `/api/v1/projects*` (`workspace_admin`, `manager`, `standard_user`, `contributor`) + OIDC/JWT & Long-Life API Tokens (`/api/v1/auth/tokens`)
- **Cohort Builder, Explore & Charts** → `/api/v1/projects/{id}/views` (multi-clause `AND`/`OR` filters, server-side identifier blocking, configurable `min_cohort_size` privacy suppression) & `/views/{view_id}/charts` (`bar`, `line`, `scatter`, `pie`)
- **Outbound Airlock & Gated Downloads** → direct approval-gated `GET /api/v1/projects/{id}/datasets/{dataset_id}/download` (Prototype S-12) **and** Custodian-reviewed `POST /api/v1/projects/{id}/airlock/exports` → `/api/v1/airlock/exports/{id}/review` → `/download`
- **Audit Ledger & Metrics** → Custodian/Admin `GET /api/v1/audit`, `GET /api/v1/audit/export.csv`, and `GET /api/v1/metrics`
- **Interactive OpenAPI v3 Docs** → `/api/docs` (enabled outside `prod`)

## Run locally (no Docker required)

Defaults to local SQLite (`tre_local.db`) + atomic filesystem Soft-WORM vault (`.tre_vault/`):

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8080
```

Open **http://127.0.0.1:8080/api/docs** for interactive Swagger UI.

## Run with PostgreSQL (Docker / AWS EC2)

Docker Compose and the AWS deploy both use PostgreSQL with the local-disk Soft-WORM vault (`TRE_STORAGE_BACKEND=local`). To use an S3-compatible vault such as MinIO instead, set `TRE_STORAGE_BACKEND=s3` and the `TRE_S3_*` settings.

```bash
cd backend
docker compose up --build
```

## Seeded Dev/Staging Personas (`POST /api/v1/auth/dev-login`)

- `amina.kamau@hospital.ke` — **Coordinator** (Dr. Amina Kamau)
- `ezer.kang@howard.edu` — **Researcher** (Dr. Ezer Kang)
- `linnea.osei@research.example` — **Researcher B** (IDOR / cross-project test account)
- `daniel.okoro@nih.example` — **Custodian** (Daniel Okoro)
- `admin@globalhealthtre.org` — **Admin**

## Run tests & branch coverage

```bash
pytest --cov=app --cov-branch --cov-report=term-missing
```
