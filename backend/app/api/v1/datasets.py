"""FAIR Metadata Catalogue, Inbound Airlock Upload (UC-1/2), Local Terms (UC-3), De-id (UC-4) & Prepare (UC-5)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Header, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user, get_storage
from app.core.config import Settings
from app.core.database import get_db
from app.core.exceptions import DomainValidationError
from app.core.security import AuthenticatedPrincipal, require_roles
from app.models.entities import Dataset, UserRole
from app.schemas.datasets import (
    DatasetDetailOut,
    DatasetGovernanceUpdate,
    DatasetSummaryOut,
    FieldDefinitionOut,
    FieldDefinitionUpdate,
    LocalTermCreate,
    LocalTermOut,
    ProcessDatasetRequest,
)
from app.services.audit import AuditService
from app.services.intake import DEFAULT_REQUIRED_COLUMNS, IntakeService
from app.services.processing import ProcessingService
from app.services.storage import ObjectStorage

router = APIRouter(prefix="/api/v1", tags=["FAIR Catalogue & Inbound Airlock"])


def _serialize_dataset_summary(ds: Dataset) -> DatasetSummaryOut:
    return DatasetSummaryOut(
        dataset_id=ds.dataset_id,
        title=ds.title,
        description=ds.description,
        site=ds.site,
        tags=json.loads(ds.tags_json or "[]"),
        data_model=ds.data_model,
        status=ds.status,
        file_name=ds.file_name,
        origin_object_id=ds.origin_object_id,
        origin_sha256=ds.origin_sha256,
        analysis_object_id=ds.analysis_object_id,
        analysis_sha256=ds.analysis_sha256,
        row_count=ds.row_count,
        column_count=ds.column_count,
        cohort_builder_enabled=ds.cohort_builder_enabled,
        min_cohort_size=ds.min_cohort_size,
        is_prepared=ds.is_prepared,
        uploaded_by=ds.uploaded_by,
        created_at=ds.created_at,
    )


def _serialize_dataset_detail(ds: Dataset, principal: AuthenticatedPrincipal) -> DatasetDetailOut:
    # TRE-08 / S2-IT-08: hide unreviewed machine-suggested translations from Researchers
    fields_out: list[FieldDefinitionOut] = []
    for f in ds.fields:
        out = FieldDefinitionOut.model_validate(f)
        if principal.role == UserRole.RESEARCHER and not f.translation_accepted:
            out.suggested_translation = None
        fields_out.append(out)

    summary = _serialize_dataset_summary(ds)
    return DatasetDetailOut(
        **summary.model_dump(),
        check_report=json.loads(ds.check_report_json or "{}"),
        fields=fields_out,
        local_terms=[LocalTermOut.model_validate(t) for t in ds.local_terms],
    )


@router.post(
    "/datasets/upload",
    response_model=DatasetDetailOut,
    status_code=201,
    summary="UC-1/UC-2 Inbound Airlock upload (Soft WORM putNew + automatic Check)",
)
@router.post(
    "/airlock/inbound/upload",
    response_model=DatasetDetailOut,
    status_code=201,
    summary="Alias: Inbound Airlock upload",
)
async def upload_dataset(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(default=""),
    site: str = Form(default="Kisumu"),
    tags: str = Form(default=""),
    object_id: str | None = Form(default=None),
    enforce_clinical_schema: bool = Form(default=True),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    settings: Settings = Depends(get_app_settings),
) -> DatasetDetailOut:
    raw_bytes = await file.read()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    req_cols = DEFAULT_REQUIRED_COLUMNS if enforce_clinical_schema else ()
    service = IntakeService(storage=storage, settings=settings)
    ds = service.upload_dataset(
        db,
        principal,
        title=title,
        file_name=file.filename or "upload.csv",
        file_bytes=raw_bytes,
        description=description,
        site=site,
        tags=tag_list,
        object_id=object_id,
        idempotency_key=idempotency_key,
        required_columns=req_cols,
    )
    return _serialize_dataset_detail(ds, principal)


@router.get("/datasets", response_model=list[DatasetSummaryOut], summary="FAIR Catalogue browse & filter")
@router.get("/search", response_model=list[DatasetSummaryOut], summary="Metadata Catalogue Search API")
def list_or_search_datasets(
    q: str | None = Query(default=None, description="Keyword search across title, description, site, tags"),
    status: str | None = Query(default=None),
    site: str | None = Query(default=None),
    _principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> list[DatasetSummaryOut]:
    service = IntakeService(storage=storage)
    datasets = service.list_datasets(db, query=q, status=status, site=site)
    return [_serialize_dataset_summary(d) for d in datasets]


@router.get("/datasets/{dataset_id}", response_model=DatasetDetailOut, summary="Inspect dataset metadata, check report & FAIR dictionary")
def get_dataset_detail(
    dataset_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> DatasetDetailOut:
    service = IntakeService(storage=storage)
    ds = service.get_dataset(db, dataset_id)
    return _serialize_dataset_detail(ds, principal)


@router.post(
    "/datasets/{dataset_id}/local-terms",
    response_model=LocalTermOut,
    status_code=201,
    summary="UC-3 Document (or flag) a site LocalTerm",
)
def document_local_term(
    dataset_id: str,
    body: LocalTermCreate,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> LocalTermOut:
    service = IntakeService(storage=storage)
    term = service.flag_or_define_local_term(
        db,
        principal,
        dataset_id,
        term=body.term,
        definition=body.definition,
        flag_only=body.flag_only,
    )
    return LocalTermOut.model_validate(term)


@router.post(
    "/datasets/{dataset_id}/local-terms/import",
    response_model=list[LocalTermOut],
    summary="Bulk import local terms CSV (e.g. kisumu_local_terms.csv)",
)
async def import_local_terms(
    dataset_id: str,
    file: UploadFile = File(...),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> list[LocalTermOut]:
    service = IntakeService(storage=storage)
    terms = service.import_local_terms_csv(db, principal, dataset_id, await file.read())
    return [LocalTermOut.model_validate(t) for t in terms]


@router.post(
    "/datasets/{dataset_id}/dictionary/import",
    response_model=list[FieldDefinitionOut],
    summary="Bulk import FAIR dictionary CSV (e.g. kisumu_baseline_dictionary.csv)",
)
async def import_dictionary(
    dataset_id: str,
    file: UploadFile = File(...),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> list[FieldDefinitionOut]:
    service = IntakeService(storage=storage)
    fields = service.import_dictionary_csv(db, principal, dataset_id, await file.read())
    return [FieldDefinitionOut.model_validate(f) for f in fields]


@router.patch(
    "/datasets/{dataset_id}/dictionary/{field_name}",
    response_model=FieldDefinitionOut,
    summary="Update FAIR field definition, identifier flag, translation acceptance (TRE-08), or cohort filter toggle",
)
def update_dictionary_field(
    dataset_id: str,
    field_name: str,
    body: FieldDefinitionUpdate,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> FieldDefinitionOut:
    service = IntakeService(storage=storage)
    field_def = service.update_field_definition(
        db,
        principal,
        dataset_id,
        field_name,
        label=body.label,
        is_identifier=body.is_identifier,
        suggested_translation=body.suggested_translation,
        accepted_translation=body.accepted_translation,
        translation_accepted=body.translation_accepted,
        cohort_filter_enabled=body.cohort_filter_enabled,
    )
    return FieldDefinitionOut.model_validate(field_def)


@router.patch(
    "/datasets/{dataset_id}/governance",
    response_model=DatasetSummaryOut,
    summary="Configure Cohort Builder permissions & minimum cohort size",
)
def update_dataset_governance(
    dataset_id: str,
    body: DatasetGovernanceUpdate,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> DatasetSummaryOut:
    require_roles(principal, {UserRole.CUSTODIAN, UserRole.ADMIN, UserRole.COORDINATOR})
    ds = IntakeService(storage=storage).get_dataset(db, dataset_id)
    if body.cohort_builder_enabled is not None:
        ds.cohort_builder_enabled = body.cohort_builder_enabled
    if body.min_cohort_size is not None:
        if body.min_cohort_size < 1:
            raise DomainValidationError("min_cohort_size must be >= 1")
        ds.min_cohort_size = body.min_cohort_size
    AuditService.record(
        db,
        action="dataset_governance_updated",
        actor_id=principal.user_id,
        actor_role=principal.role.value,
        resource_type="dataset",
        resource_id=ds.dataset_id,
        details={"cohort_builder_enabled": ds.cohort_builder_enabled, "min_cohort_size": ds.min_cohort_size},
        commit=True,
    )
    db.refresh(ds)
    return _serialize_dataset_summary(ds)


@router.post(
    "/datasets/{dataset_id}/process",
    response_model=DatasetDetailOut,
    summary="UC-4 Read-only de-identification -> new analysisObjectId (originObjectId untouched)",
)
def process_dataset(
    dataset_id: str,
    body: ProcessDatasetRequest = ProcessDatasetRequest(),
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> DatasetDetailOut:
    service = ProcessingService(storage=storage)
    ds = service.process_and_deidentify(
        db,
        principal,
        dataset_id,
        identifier_mode=body.identifier_mode,
    )
    return _serialize_dataset_detail(ds, principal)


@router.post(
    "/datasets/{dataset_id}/prepare",
    summary="UC-5 Prepare analysis dataset (verifies LocalTerms & dictionary readiness)",
)
def prepare_dataset(
    dataset_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> dict[str, Any]:
    service = ProcessingService(storage=storage)
    return service.prepare_analysis_dataset(db, principal, dataset_id)
