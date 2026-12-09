"""FAIR Metadata Catalogue, Inbound Airlock Upload (UC-1/2), Local Terms (UC-3), De-id (UC-4) & Prepare (UC-5)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Header, Query, Request, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user, get_storage, get_translator
from app.core.config import Settings
from app.core.database import get_db
from app.core.exceptions import DomainValidationError, ForbiddenError, PayloadTooLargeError, StateConflictError
from app.core.rate_limit import enforce_rate_limit
from app.core.security import AuthenticatedPrincipal, require_roles
from app.models.entities import Dataset, DatasetStatus, UserRole
from app.schemas.datasets import (
    AnswerTranslationItem,
    AnswerTranslationsOut,
    AnswerTranslationsSaveRequest,
    AnswerTranslationSuggestOut,
    AnswerTranslationSuggestRequest,
    DatasetDetailOut,
    DatasetGovernanceUpdate,
    DatasetSummaryOut,
    FieldDefinitionOut,
    FieldDefinitionUpdate,
    LocalTermCreate,
    LocalTermOut,
    ProcessDatasetRequest,
    ProjectDictionaryOut,
)
from app.services.audit import AuditService
from app.services.governance import GovernanceService
from app.services.intake import DEFAULT_REQUIRED_COLUMNS, IntakeService
from app.services.processing import ProcessingService
from app.services.storage import ObjectStorage
from app.services.translation import TranslationProvider

router = APIRouter(prefix="/api/v1", tags=["FAIR Catalogue & Inbound Airlock"])

_UPLOAD_CHUNK_BYTES = 64 * 1024


async def _read_upload_bounded(upload: UploadFile, max_bytes: int) -> bytes:
    """Read an uploaded file in bounded chunks, rejecting oversized bodies before exhausting RAM (OWASP API4)."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(_UPLOAD_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise PayloadTooLargeError(f"File exceeds maximum allowed size of {max_bytes} bytes")
        chunks.append(chunk)
    return b"".join(chunks)


def _can_see_intake_internals(principal: AuthenticatedPrincipal, ds: Dataset) -> bool:
    """Server-side disclosure boundary: only owning Coordinator, Custodian, or Admin sees intake/origin internals."""
    if principal.role in {UserRole.ADMIN, UserRole.CUSTODIAN}:
        return True
    if principal.role == UserRole.COORDINATOR and ds.uploaded_by == principal.user_id:
        return True
    return False


def _serialize_dataset_summary(
    ds: Dataset,
    principal: AuthenticatedPrincipal | None = None,
) -> DatasetSummaryOut:
    include_internals = principal is None or _can_see_intake_internals(principal, ds)
    return DatasetSummaryOut(
        dataset_id=ds.dataset_id,
        title=ds.title,
        description=ds.description,
        site=ds.site,
        tags=json.loads(ds.tags_json or "[]"),
        data_model=ds.data_model,
        status=ds.status,
        file_name=ds.file_name,
        origin_object_id=ds.origin_object_id if include_internals else "",
        origin_sha256=ds.origin_sha256 if include_internals else "",
        analysis_object_id=ds.analysis_object_id if include_internals else None,
        analysis_sha256=ds.analysis_sha256 if include_internals else None,
        row_count=ds.row_count,
        column_count=ds.column_count,
        cohort_builder_enabled=ds.cohort_builder_enabled,
        min_cohort_size=ds.min_cohort_size,
        is_prepared=ds.is_prepared,
        uploaded_by=ds.uploaded_by,
        created_at=ds.created_at,
    )


def _serialize_dataset_detail(ds: Dataset, principal: AuthenticatedPrincipal) -> DatasetDetailOut:
    include_internals = _can_see_intake_internals(principal, ds)
    fields_out: list[FieldDefinitionOut] = []
    for f in ds.fields:
        # Server-side identifier & unaccepted-translation redaction outside intake/governance roles (TRE-08)
        if not include_internals and f.is_identifier:
            continue
        out = FieldDefinitionOut.model_validate(f)
        if not include_internals and not f.translation_accepted:
            out.suggested_translation = None
            out.accepted_translation = None
        fields_out.append(out)

    summary = _serialize_dataset_summary(ds, principal)
    raw_answers = json.loads(ds.answer_translations_json or "[]") if include_internals else []
    return DatasetDetailOut(
        **summary.model_dump(),
        check_report=json.loads(ds.check_report_json or "{}") if include_internals else {},
        fields=fields_out,
        local_terms=[LocalTermOut.model_validate(t) for t in ds.local_terms],
        answer_translations=[AnswerTranslationItem.model_validate(a) for a in raw_answers],
    )


UPLOAD_RESPONSES: dict[int | str, dict[str, str]] = {
    409: {
        "description": (
            "Idempotency-Key conflict: the key was already used by another user's upload. "
            "The same user (or an admin) sending a key again gets the original dataset back with 201."
        )
    },
    413: {"description": "File is larger than the upload limit (10 MB by default)."},
}


@router.post(
    "/datasets/upload",
    response_model=DatasetDetailOut,
    status_code=201,
    summary="UC-1/UC-2 Inbound Airlock upload (Soft WORM putNew + automatic Check)",
    responses=UPLOAD_RESPONSES,
)
@router.post(
    "/airlock/inbound/upload",
    response_model=DatasetDetailOut,
    status_code=201,
    summary="Alias: Inbound Airlock upload",
    responses=UPLOAD_RESPONSES,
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
    raw_bytes = await _read_upload_bounded(file, settings.max_upload_bytes)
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
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> list[DatasetSummaryOut]:
    service = IntakeService(storage=storage)
    datasets = service.list_datasets(db, query=q, status=status, site=site)
    return [_serialize_dataset_summary(d, principal) for d in datasets]


@router.get(
    "/coordinator/datasets",
    response_model=list[DatasetSummaryOut],
    summary="List datasets contributed by the authenticated Coordinator (owner-scoped server-side)",
)
def list_coordinator_datasets(
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> list[DatasetSummaryOut]:
    service = IntakeService(storage=storage)
    datasets = service.list_coordinator_datasets(db, principal)
    return [_serialize_dataset_summary(d, principal) for d in datasets]


@router.get(
    "/coordinator/datasets/{dataset_id}",
    response_model=DatasetDetailOut,
    summary="Inspect a Coordinator's own dataset intake detail, check report & dictionary",
)
def get_coordinator_dataset_detail(
    dataset_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> DatasetDetailOut:
    require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN})
    service = IntakeService(storage=storage)
    ds = service.get_dataset(db, dataset_id)
    service.assert_coordinator_owner(principal, ds)
    return _serialize_dataset_detail(ds, principal)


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


@router.get(
    "/projects/{project_id}/datasets/{dataset_id}/dictionary",
    response_model=ProjectDictionaryOut,
    summary="Project-scoped safe analysis dictionary (requires membership, Approved DAR & AnalysisReady; strips identifiers server-side)",
)
def get_project_dataset_dictionary(
    project_id: str,
    dataset_id: str,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
) -> ProjectDictionaryOut:
    gov = GovernanceService()
    gov.assert_project_member(db, principal, project_id, allow_custodian_read=True)
    approved = gov.get_approved_request(db, project_id=project_id, dataset_id=dataset_id)
    if approved is None:
        raise ForbiddenError("Dictionary access requires an Approved Data Access Request for this project and dataset")

    ds = IntakeService(storage=storage).get_dataset(db, dataset_id)
    if ds.status != DatasetStatus.ANALYSIS_READY.value:
        raise StateConflictError(f"Analysis dictionary unavailable: dataset status is '{ds.status}'")

    safe_fields: list[FieldDefinitionOut] = []
    for f in ds.fields:
        if f.is_identifier:
            continue
        out = FieldDefinitionOut.model_validate(f)
        if not f.translation_accepted:
            out.suggested_translation = None
            out.accepted_translation = None
        safe_fields.append(out)
    return ProjectDictionaryOut(project_id=project_id, dataset_id=dataset_id, fields=safe_fields)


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
    settings: Settings = Depends(get_app_settings),
) -> list[LocalTermOut]:
    service = IntakeService(storage=storage, settings=settings)
    raw = await _read_upload_bounded(file, settings.max_upload_bytes)
    terms = service.import_local_terms_csv(db, principal, dataset_id, raw)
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
    settings: Settings = Depends(get_app_settings),
) -> list[FieldDefinitionOut]:
    service = IntakeService(storage=storage, settings=settings)
    raw = await _read_upload_bounded(file, settings.max_upload_bytes)
    fields = service.import_dictionary_csv(db, principal, dataset_id, raw)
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
        reason=body.reason,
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
    intake = IntakeService(storage=storage)
    ds = intake.get_dataset(db, dataset_id)
    intake.assert_coordinator_owner(principal, ds)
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
    return _serialize_dataset_summary(ds, principal)


@router.post(
    "/datasets/{dataset_id}/answer-translations",
    response_model=AnswerTranslationsOut,
    summary="Option A (TRE-08): save coordinator-reviewed yes/no answer translations on a Checked dataset",
)
def save_answer_translations(
    dataset_id: str,
    body: AnswerTranslationsSaveRequest,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    settings: Settings = Depends(get_app_settings),
    translator: TranslationProvider = Depends(get_translator),
) -> AnswerTranslationsOut:
    service = IntakeService(storage=storage, settings=settings, translator=translator)
    saved = service.save_answer_translations(
        db,
        principal,
        dataset_id,
        [item.model_dump() for item in body.items],
    )
    return AnswerTranslationsOut(
        dataset_id=dataset_id,
        items=[AnswerTranslationItem.model_validate(item) for item in saved],
    )


@router.post(
    "/datasets/{dataset_id}/answer-translations/suggest",
    response_model=AnswerTranslationSuggestOut,
    summary="Option A (TRE-08): server-side online translation suggestion for one non-English answer value",
)
def suggest_answer_translation(
    dataset_id: str,
    body: AnswerTranslationSuggestRequest,
    request: Request,
    principal: AuthenticatedPrincipal = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: ObjectStorage = Depends(get_storage),
    settings: Settings = Depends(get_app_settings),
    translator: TranslationProvider = Depends(get_translator),
) -> AnswerTranslationSuggestOut:
    enforce_rate_limit(request, settings, scope="answer_suggest", subject=principal.user_id)
    service = IntakeService(storage=storage, settings=settings, translator=translator)
    translated = service.suggest_answer_translation(
        db,
        principal,
        dataset_id,
        value=body.value,
        language=body.language,
    )
    return AnswerTranslationSuggestOut(translated_text=translated)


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
    settings: Settings = Depends(get_app_settings),
) -> DatasetDetailOut:
    service = ProcessingService(storage=storage, settings=settings)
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
