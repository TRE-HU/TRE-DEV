"""Intake module: UC-1 Upload (Inbound Airlock + Soft WORM), UC-2 Check Dataset, UC-3 Local Terms, FAIR Search."""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import (
    DomainValidationError,
    ForbiddenError,
    NotFoundError,
    OverwriteRejectedError,
    PayloadTooLargeError,
    StateConflictError,
)
from app.core.security import AuthenticatedPrincipal, require_roles
from app.models.entities import (
    Dataset,
    DatasetStatus,
    FieldDefinition,
    LocalTerm,
    UserRole,
)
from app.services.audit import AuditService
from app.services.storage import ObjectStorage, compute_sha256
from app.services.translation import (
    SUPPORTED_ANSWER_LANGUAGES,
    LocalClinicalTranslationService,
    TranslationProvider,
    validate_single_answer_term,
)

DEFAULT_REQUIRED_COLUMNS: tuple[str, ...] = ("patient_id", "age", "visit_date")

KNOWN_IDENTIFIER_COLUMNS: set[str] = {
    "ccc_number",
    "participant_name",
    "patient_name",
    "full_name",
    "first_name",
    "last_name",
    "given_name",
    "surname",
    "family_name",
    "middle_name",
    "name",
    "phone_number",
    "phone",
    "mobile",
    "email",
    "email_address",
    "village",
    "address",
    "street_address",
    "home_address",
    "zip_code",
    "postal_code",
    "date_of_birth",
    "dob",
    "ssn",
    "national_id",
    "mrn",
}

MIN_UNMARK_REASON_LENGTH = 10

SITE_TERM_PATTERNS: dict[str, set[str]] = {
    "LDL": {"ldl"},
    "TI": {"ti"},
    "TO": {"to"},
    "Ndiyo / La": {"ndiyo", "la"},
    "Mwanamke / Mwanaume": {"mwanamke", "mwanaume"},
    "99999": {"99999"},
}

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._\-]")


def sanitize_filename(raw_name: str) -> str:
    """Strip path traversal, SQL/HTML metacharacters, keeping an auditable safe basename (A05:2025)."""
    base = (raw_name or "upload.csv").replace("\\", "/").split("/")[-1].strip()
    cleaned = SAFE_FILENAME_RE.sub("_", base)
    if not cleaned or cleaned in {".", ".."}:
        return "upload.csv"
    return cleaned[:180]


def infer_data_type(values: list[str]) -> str:
    non_empty = [v.strip() for v in values if v and v.strip() and v.strip().lower() not in {"n/a", "na", "ldl", "99999"}]
    if not non_empty:
        return "string"
    if all(v.lower() in {"yes", "no", "true", "false", "ndiyo", "la"} for v in non_empty):
        return "boolean"
    if all(re.fullmatch(r"-?\d+", v) for v in non_empty):
        return "integer"
    if all(re.fullmatch(r"-?\d+(\.\d+)?", v) for v in non_empty):
        return "float"
    if all(re.fullmatch(r"(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|\d{1,2}-[A-Za-z]{3}-\d{2,4})", v) for v in non_empty):
        return "date"
    return "string"


@dataclass
class CheckResult:
    passed: bool
    status: DatasetStatus
    row_count: int
    column_count: int
    headers: list[str]
    blocking_errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    missing_value_counts: dict[str, int] = field(default_factory=dict)
    detected_identifiers: list[str] = field(default_factory=list)
    detected_site_terms: list[str] = field(default_factory=list)
    inferred_types: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "status": self.status.value,
            "row_count": self.row_count,
            "column_count": self.column_count,
            "headers": self.headers,
            "blocking_errors": self.blocking_errors,
            "warnings": self.warnings,
            "missing_value_counts": self.missing_value_counts,
            "detected_identifiers": self.detected_identifiers,
            "detected_site_terms": self.detected_site_terms,
            "inferred_types": self.inferred_types,
        }


class DatasetChecker:
    """UC-2 Check Dataset — validates CSV shape, required columns, missing values, identifiers & local terms."""

    @staticmethod
    def check(
        raw_bytes: bytes,
        *,
        required_columns: tuple[str, ...] = DEFAULT_REQUIRED_COLUMNS,
    ) -> CheckResult:
        if not raw_bytes or not raw_bytes.strip():
            return CheckResult(
                passed=False,
                status=DatasetStatus.CHECK_FAILED,
                row_count=0,
                column_count=0,
                headers=[],
                blocking_errors=["File is empty (0 usable columns)"],
            )

        try:
            text = raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            return CheckResult(
                passed=False,
                status=DatasetStatus.CHECK_FAILED,
                row_count=0,
                column_count=0,
                headers=[],
                blocking_errors=["File is not valid UTF-8 CSV"],
            )

        try:
            reader = csv.reader(io.StringIO(text))
            rows = list(reader)
        except csv.Error as exc:
            return CheckResult(
                passed=False,
                status=DatasetStatus.CHECK_FAILED,
                row_count=0,
                column_count=0,
                headers=[],
                blocking_errors=[f"Malformed CSV syntax: {exc}"],
            )

        if not rows or not any(cell.strip() for cell in rows[0]):
            return CheckResult(
                passed=False,
                status=DatasetStatus.CHECK_FAILED,
                row_count=0,
                column_count=0,
                headers=[],
                blocking_errors=["CSV header has 0 columns"],
            )

        headers = [h.strip() for h in rows[0]]
        data_rows = [r for r in rows[1:] if any(c.strip() for c in r)]

        blocking: list[str] = []
        warnings: list[str] = []

        if any(not h for h in headers):
            blocking.append("CSV header contains a blank column name")
        if len(set(headers)) != len(headers):
            blocking.append("CSV header contains duplicate column names")
        if len(data_rows) == 0:
            blocking.append("CSV contains header only and 0 data rows")

        header_set = set(headers)
        for req in required_columns:
            if req not in header_set:
                blocking.append(f"Required column '{req}' is missing")

        # Check inconsistent row lengths (truncated/corrupted rows)
        bad_len_rows = [idx + 2 for idx, r in enumerate(data_rows) if len(r) != len(headers)]
        if bad_len_rows:
            blocking.append(
                f"Malformed CSV row width mismatch at line(s): {bad_len_rows[:5]}"
            )

        col_values: dict[str, list[str]] = {h: [] for h in headers if h}
        missing_counts: dict[str, int] = {h: 0 for h in headers if h}
        detected_terms: set[str] = set()

        for row in data_rows:
            if len(row) != len(headers):
                continue
            for col_name, cell in zip(headers, row):
                if not col_name:
                    continue
                val = cell.strip()
                col_values[col_name].append(val)
                if not val or val.lower() in {"n/a", "na"}:
                    missing_counts[col_name] += 1
                low = val.lower()
                for term_label, triggers in SITE_TERM_PATTERNS.items():
                    if low in triggers:
                        detected_terms.add(term_label)

        # Also check header-based abbreviations
        for h in headers:
            if "ccc" in h.lower():
                detected_terms.add("CCC")
            if "ltfu" in h.lower():
                detected_terms.add("LTFU")
            if "pmtct" in h.lower():
                detected_terms.add("PMTCT")

        detected_identifiers = [h for h in headers if h.lower() in KNOWN_IDENTIFIER_COLUMNS]
        inferred_types = {h: infer_data_type(vals) for h, vals in col_values.items()}

        cols_with_missing = [c for c, cnt in missing_counts.items() if cnt > 0]
        if cols_with_missing:
            warnings.append(f"{len(cols_with_missing)} column(s) contain missing values (non-blocking)")
        if detected_identifiers:
            warnings.append(
                f"{len(detected_identifiers)} potential identifier column(s) flagged for de-identification: "
                + ", ".join(detected_identifiers)
            )
        if detected_terms:
            warnings.append(
                f"Site terminology detected (consider documenting via Local Terms): {', '.join(sorted(detected_terms))}"
            )

        passed = len(blocking) == 0
        return CheckResult(
            passed=passed,
            status=DatasetStatus.CHECKED if passed else DatasetStatus.CHECK_FAILED,
            row_count=len(data_rows),
            column_count=len(headers),
            headers=headers,
            blocking_errors=blocking,
            warnings=warnings,
            missing_value_counts=missing_counts,
            detected_identifiers=detected_identifiers,
            detected_site_terms=sorted(detected_terms),
            inferred_types=inferred_types,
        )


def validate_local_term(term: str, definition: str) -> tuple[str, str]:
    """UC-3 / S2-UT-01..02 pure domain validator for LocalTerm."""
    clean_term = (term or "").strip()
    clean_def = (definition or "").strip()
    if not clean_term:
        raise DomainValidationError("Local term name must not be empty")
    if not clean_def:
        raise DomainValidationError("A flagged local term cannot be saved without a definition")
    return clean_term, clean_def


class IntakeService:
    """Implements UC-1 Upload (Inbound Airlock), UC-2 Check, UC-3 LocalTerm, and FAIR Catalogue Search."""

    def __init__(
        self,
        storage: ObjectStorage,
        settings: Settings | None = None,
        translator: TranslationProvider | None = None,
    ) -> None:
        self.storage = storage
        self.settings = settings or get_settings()
        self.translator = translator or LocalClinicalTranslationService(self.settings)

    def upload_dataset(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        *,
        title: str,
        file_name: str,
        file_bytes: bytes,
        description: str = "",
        site: str = "Kisumu",
        tags: list[str] | None = None,
        object_id: str | None = None,
        idempotency_key: str | None = None,
        required_columns: tuple[str, ...] = DEFAULT_REQUIRED_COLUMNS,
    ) -> Dataset:
        """UC-1 Upload + included UC-2 Check with Soft WORM putNew and idempotency support (LB-01)."""
        require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN})

        clean_title = (title or "").strip()
        if not clean_title:
            raise DomainValidationError("Dataset title is required")
        if len(file_bytes) == 0:
            raise DomainValidationError("Uploaded file must not be empty (0 bytes)")
        if len(file_bytes) > self.settings.max_upload_bytes:
            raise PayloadTooLargeError(
                f"File exceeds maximum allowed size of {self.settings.max_upload_bytes} bytes"
            )

        # Idempotent retry guard (Test Plan LB-01 / S1-RT-03): strictly scoped to uploading owner (prevents cross-coordinator IDOR)
        clean_idem = idempotency_key.strip() if idempotency_key and idempotency_key.strip() else None
        if clean_idem:
            existing_idem = db.scalar(select(Dataset).where(Dataset.idempotency_key == clean_idem))
            if existing_idem is not None:
                if existing_idem.uploaded_by != principal.user_id and principal.role != UserRole.ADMIN:
                    raise OverwriteRejectedError("Idempotency-Key has already been used by another upload")
                return existing_idem

        safe_name = sanitize_filename(file_name)
        file_sha = compute_sha256(file_bytes)

        # Determine vault object key; if caller passes explicit object_id, Soft WORM enforces uniqueness
        if object_id and object_id.strip():
            target_object_id = object_id.strip()
        else:
            import uuid

            target_object_id = f"origin/{uuid.uuid4()}/{safe_name}"

        # Reject duplicate origin_object_id in DB or vault before creating any row (A10 clean rollback)
        if db.scalar(select(Dataset).where(Dataset.origin_object_id == target_object_id)) is not None:
            raise OverwriteRejectedError(
                f"Soft WORM violation: object '{target_object_id}' already exists and cannot be overwritten"
            )

        stored = self.storage.put_new(target_object_id, file_bytes)
        assert stored.sha256 == file_sha

        # Run included UC-2 Check immediately
        check = DatasetChecker.check(file_bytes, required_columns=required_columns)

        dataset = Dataset(
            title=clean_title,
            description=(description or "").strip(),
            site=(site or "Kisumu").strip(),
            tags_json=json.dumps(tags or []),
            status=DatasetStatus.UPLOADED.value,
            file_name=safe_name,
            idempotency_key=clean_idem,
            origin_object_id=stored.object_id,
            origin_sha256=stored.sha256,
            origin_size_bytes=stored.size_bytes,
            row_count=check.row_count,
            column_count=check.column_count,
            check_report_json=json.dumps(check.to_dict()),
            min_cohort_size=self.settings.default_min_cohort_size,
            uploaded_by=principal.user_id,
        )
        db.add(dataset)
        db.flush()

        # Audit 1: upload event (PP-2)
        AuditService.record(
            db,
            action="uploaded",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="dataset",
            resource_id=dataset.dataset_id,
            file_name=safe_name,
            details={"origin_object_id": stored.object_id, "sha256": stored.sha256, "bytes": stored.size_bytes},
        )

        # Populate initial FAIR FieldDefinitions for valid headers
        for col_name in check.headers:
            if not col_name:
                continue
            is_id = col_name.lower() in KNOWN_IDENTIFIER_COLUMNS
            field_def = FieldDefinition(
                dataset_id=dataset.dataset_id,
                field_name=col_name,
                label=col_name.replace("_", " ").title(),
                data_type=check.inferred_types.get(col_name, "string"),
                is_identifier=is_id,
                cohort_filter_enabled=not is_id,  # Hide identifiers from Cohort Builder by default
            )
            db.add(field_def)

        # Transition state per A6 state machine: Uploaded -> Checked | CheckFailed
        dataset.status = check.status.value
        AuditService.record(
            db,
            action="checked" if check.passed else "checkFailed",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="dataset",
            resource_id=dataset.dataset_id,
            file_name=safe_name,
            outcome="success" if check.passed else "failed",
            details={"blocking_errors": check.blocking_errors, "warnings": check.warnings},
        )

        db.commit()
        db.refresh(dataset)
        return dataset

    def list_datasets(
        self,
        db: Session,
        *,
        query: str | None = None,
        status: str | None = None,
        site: str | None = None,
    ) -> list[Dataset]:
        """Metadata Catalogue browse & search."""
        stmt = select(Dataset)
        if query and query.strip():
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Dataset.title.ilike(pattern),
                    Dataset.description.ilike(pattern),
                    Dataset.tags_json.ilike(pattern),
                    Dataset.site.ilike(pattern),
                )
            )
        if status:
            stmt = stmt.where(Dataset.status == status)
        if site:
            stmt = stmt.where(Dataset.site.ilike(f"%{site.strip()}%"))
        stmt = stmt.order_by(Dataset.created_at.desc())
        return list(db.scalars(stmt).all())

    def get_dataset(self, db: Session, dataset_id: str) -> Dataset:
        ds = db.get(Dataset, dataset_id)
        if ds is None:
            raise NotFoundError(f"Dataset '{dataset_id}' not found")
        return ds

    def assert_coordinator_owner(self, principal: AuthenticatedPrincipal, ds: Dataset) -> None:
        if principal.role == UserRole.COORDINATOR and ds.uploaded_by != principal.user_id:
            raise ForbiddenError("Coordinators may only manage datasets they uploaded")

    @staticmethod
    def assert_identifier_marks_editable(ds: Dataset) -> None:
        """Identifier marks cannot change while de-identification is running."""
        if ds.status == DatasetStatus.PROCESSING.value:
            raise StateConflictError(
                "Identifier marks cannot change while the dataset is being processed; try again when it finishes"
            )

    @staticmethod
    def validate_unmark_reason(field_name: str, reason: str | None) -> str:
        """Unmarking an identifier needs a written reason, which is stored in the audit log."""
        clean = (reason or "").strip()
        if len(clean) < MIN_UNMARK_REASON_LENGTH:
            raise DomainValidationError(
                f"Unmarking '{field_name}' as an identifier requires a reason of at least "
                f"{MIN_UNMARK_REASON_LENGTH} characters"
            )
        return clean

    def require_reprocess_after_identifier_change(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        ds: Dataset,
        changed_fields: list[str],
    ) -> None:
        """If the analysis copy was made with the old identifier marks, withdraw it.

        The dataset goes back to Checked and its analysis object is cleared, so Explore, charts and
        downloads stop until the coordinator re-processes with the new marks (PP-5).
        """
        if not changed_fields or ds.status != DatasetStatus.ANALYSIS_READY.value:
            return
        withdrawn_object_id = ds.analysis_object_id
        ds.status = DatasetStatus.CHECKED.value
        ds.analysis_object_id = None
        ds.analysis_sha256 = None
        ds.is_prepared = False
        AuditService.record(
            db,
            action="reprocess_required",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="dataset",
            resource_id=ds.dataset_id,
            file_name=ds.file_name,
            details={
                "reason": "identifier marks changed after processing",
                "changed_fields": sorted(changed_fields),
                "withdrawn_analysis_object_id": withdrawn_object_id,
            },
        )

    def list_coordinator_datasets(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
    ) -> list[Dataset]:
        require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN})
        stmt = select(Dataset)
        if principal.role == UserRole.COORDINATOR:
            stmt = stmt.where(Dataset.uploaded_by == principal.user_id)
        stmt = stmt.order_by(Dataset.created_at.desc())
        return list(db.scalars(stmt).all())

    def flag_or_define_local_term(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        dataset_id: str,
        *,
        term: str,
        definition: str | None,
        flag_only: bool = False,
    ) -> LocalTerm:
        """UC-3 Document local term: flag a site term (unresolved) or save a non-empty definition."""
        require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN})
        ds = self.get_dataset(db, dataset_id)
        self.assert_coordinator_owner(principal, ds)
        if ds.status != DatasetStatus.CHECKED.value:
            raise StateConflictError(
                f"Local terms can only be modified while dataset is Checked (current: '{ds.status}')"
            )

        clean_term = (term or "").strip()
        if not clean_term:
            raise DomainValidationError("Local term name must not be empty")

        if flag_only:
            clean_def = (definition or "").strip()
            is_resolved = bool(clean_def)
        else:
            clean_term, clean_def = validate_local_term(clean_term, definition or "")
            is_resolved = True

        existing = db.scalar(
            select(LocalTerm).where(LocalTerm.dataset_id == ds.dataset_id, LocalTerm.term == clean_term)
        )
        if existing is None:
            existing = LocalTerm(
                dataset_id=ds.dataset_id,
                site=ds.site,
                term=clean_term,
                definition=clean_def,
                is_flagged=True,
                is_resolved=is_resolved,
                defined_by=principal.user_id if is_resolved else None,
            )
            db.add(existing)
        else:
            existing.definition = clean_def
            existing.is_flagged = True
            existing.is_resolved = is_resolved
            if is_resolved:
                existing.defined_by = principal.user_id

        AuditService.record(
            db,
            action="local_term_documented" if is_resolved else "local_term_flagged",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="dataset",
            resource_id=ds.dataset_id,
            details={"term": clean_term, "resolved": is_resolved},
        )
        db.commit()
        db.refresh(existing)
        return existing

    def import_local_terms_csv(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        dataset_id: str,
        csv_bytes: bytes,
    ) -> list[LocalTerm]:
        """Bulk-import Anu's `kisumu_local_terms.csv` (term,definition) into UC-3 LocalTerms."""
        require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN})
        ds = self.get_dataset(db, dataset_id)
        self.assert_coordinator_owner(principal, ds)
        if ds.status != DatasetStatus.CHECKED.value:
            raise StateConflictError(
                f"Local terms can only be imported while dataset is Checked (current: '{ds.status}')"
            )
        try:
            reader = csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig")))
        except Exception as exc:
            raise DomainValidationError(f"Invalid local terms CSV: {exc}") from exc

        results: list[LocalTerm] = []
        for row in reader:
            t = (row.get("term") or "").strip()
            d = (row.get("definition") or "").strip()
            if not t:
                continue
            existing = db.scalar(
                select(LocalTerm).where(LocalTerm.dataset_id == ds.dataset_id, LocalTerm.term == t)
            )
            if existing is not None and existing.is_resolved and not d:
                results.append(existing)
                continue
            results.append(
                self.flag_or_define_local_term(
                    db, principal, ds.dataset_id, term=t, definition=d, flag_only=not bool(d)
                )
            )
        return results

    def import_dictionary_csv(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        dataset_id: str,
        csv_bytes: bytes,
    ) -> list[FieldDefinition]:
        """Bulk-import FAIR dictionary CSV (matches `kisumu_baseline_dictionary.csv`) & suggest translations."""
        require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN})
        ds = self.get_dataset(db, dataset_id)
        self.assert_coordinator_owner(principal, ds)
        self.assert_identifier_marks_editable(ds)
        try:
            rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
        except Exception as exc:
            raise DomainValidationError(f"Invalid dictionary CSV: {exc}") from exc

        def _row_is_identifier(row: dict[str, Any]) -> bool:
            return str(row.get("is_identifier", "")).strip().lower() in {"true", "1", "yes"}

        existing_map = {f.field_name: f for f in ds.fields}

        # A bulk import may mark identifiers but never unmark them; that needs PATCH with a reason
        would_unmark = sorted(
            {
                (row.get("field_name") or "").strip()
                for row in rows
                if (row.get("field_name") or "").strip() in existing_map
                and existing_map[(row.get("field_name") or "").strip()].is_identifier
                and not _row_is_identifier(row)
            }
        )
        if would_unmark:
            raise DomainValidationError(
                "Dictionary import cannot unmark identifier fields: "
                f"{', '.join(would_unmark)}. Use PATCH /datasets/{{id}}/dictionary/{{field}} with a reason instead."
            )

        identifier_changes: list[str] = []
        updated: list[FieldDefinition] = []
        for row in rows:
            fname = (row.get("field_name") or "").strip()
            if not fname:
                continue
            is_id = _row_is_identifier(row)
            src_label = (row.get("source_label") or "").strip()
            label = (row.get("label") or fname).strip()
            suggestion = self.translator.suggest(src_label, fname) if src_label else None

            field_def = existing_map.get(fname)
            if field_def is None:
                field_def = FieldDefinition(dataset_id=ds.dataset_id, field_name=fname, label=label)
                db.add(field_def)
                existing_map[fname] = field_def
            elif bool(field_def.is_identifier) != is_id:
                identifier_changes.append(fname)

            field_def.label = label
            field_def.source_label = src_label
            field_def.data_type = (row.get("data_type") or field_def.data_type or "string").strip()
            field_def.is_identifier = is_id
            field_def.allowed_values = (row.get("allowed_values") or "").strip()
            field_def.notes = (row.get("notes") or "").strip()
            field_def.cohort_filter_enabled = not is_id
            if suggestion:
                field_def.suggested_translation = suggestion
                if not field_def.accepted_translation:
                    field_def.translation_accepted = False
            updated.append(field_def)

        AuditService.record(
            db,
            action="dictionary_imported",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="dataset",
            resource_id=ds.dataset_id,
            details={"field_count": len(updated), "identifier_changes": sorted(identifier_changes)},
        )
        self.require_reprocess_after_identifier_change(db, principal, ds, identifier_changes)
        db.commit()
        db.refresh(ds)
        return list(ds.fields)

    def update_field_definition(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        dataset_id: str,
        field_name: str,
        *,
        label: str | None = None,
        is_identifier: bool | None = None,
        suggested_translation: str | None = None,
        accepted_translation: str | None = None,
        translation_accepted: bool | None = None,
        cohort_filter_enabled: bool | None = None,
        reason: str | None = None,
    ) -> FieldDefinition:
        """Update FAIR dictionary field metadata, identifier flag, translation acceptance (TRE-08), or cohort visibility.

        Unmarking an identifier needs a reason (audited). Changing an identifier mark after the dataset is
        AnalysisReady withdraws the analysis copy until it is re-processed.
        """
        require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN, UserRole.CUSTODIAN})
        ds = self.get_dataset(db, dataset_id)
        self.assert_coordinator_owner(principal, ds)
        field_def = db.scalar(
            select(FieldDefinition).where(
                FieldDefinition.dataset_id == ds.dataset_id,
                FieldDefinition.field_name == field_name,
            )
        )
        if field_def is None:
            raise NotFoundError(f"Field '{field_name}' not found in dataset '{dataset_id}'")

        identifier_changed = is_identifier is not None and bool(field_def.is_identifier) != is_identifier
        unmark_reason: str | None = None
        if identifier_changed:
            self.assert_identifier_marks_editable(ds)
            if not is_identifier:
                unmark_reason = self.validate_unmark_reason(field_name, reason)

        if label is not None:
            field_def.label = label.strip() or field_def.label
        if is_identifier is not None:
            field_def.is_identifier = is_identifier
            if is_identifier:
                field_def.cohort_filter_enabled = False
        if suggested_translation is not None:
            field_def.suggested_translation = suggested_translation.strip()
            if translation_accepted is None and accepted_translation is None:
                field_def.translation_accepted = False
        if accepted_translation is not None:
            clean_tr = accepted_translation.strip()
            if not clean_tr:
                raise DomainValidationError("Accepted translation text cannot be blank")
            field_def.accepted_translation = clean_tr
            field_def.translation_accepted = True
        if translation_accepted is not None:
            if translation_accepted and not field_def.accepted_translation:
                if field_def.suggested_translation:
                    field_def.accepted_translation = field_def.suggested_translation
                else:
                    raise DomainValidationError(
                        "Cannot mark translation_accepted=True without accepted_translation or suggested_translation"
                    )
            field_def.translation_accepted = translation_accepted
        if cohort_filter_enabled is not None:
            if field_def.is_identifier and cohort_filter_enabled:
                raise DomainValidationError("Identifier fields cannot be enabled in Cohort Builder")
            field_def.cohort_filter_enabled = cohort_filter_enabled

        AuditService.record(
            db,
            action="field_definition_updated",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="dataset",
            resource_id=ds.dataset_id,
            details={"field_name": field_name, "is_identifier": field_def.is_identifier},
        )
        if identifier_changed:
            AuditService.record(
                db,
                action="identifier_marked" if field_def.is_identifier else "identifier_unmarked",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="dataset",
                resource_id=ds.dataset_id,
                file_name=ds.file_name,
                details={"field_name": field_name, "reason": unmark_reason},
            )
            self.require_reprocess_after_identifier_change(db, principal, ds, [field_name])
        db.commit()
        db.refresh(field_def)
        return field_def

    def _non_identifier_cell_values(self, ds: Dataset) -> set[str]:
        """Read vaulted CSV read-only and return trimmed cell values from non-identifier columns only (PP-5)."""
        if not ds.origin_object_id or not self.storage.exists(ds.origin_object_id):
            return set()
        id_cols = {f.field_name for f in ds.fields if f.is_identifier}
        raw_text = self.storage.get(ds.origin_object_id).decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(raw_text))
        values: set[str] = set()
        for row in reader:
            for col, cell in row.items():
                if not col or col in id_cols:
                    continue
                val = (cell or "").strip()
                if val:
                    values.add(val)
        return values

    def save_answer_translations(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        dataset_id: str,
        items: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Option A (TRE-08): persist coordinator-reviewed yes/no answer translations on a Checked dataset."""
        require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN})
        ds = self.get_dataset(db, dataset_id)
        self.assert_coordinator_owner(principal, ds)
        if ds.status != DatasetStatus.CHECKED.value:
            raise StateConflictError(
                f"Answer translations can only be saved while dataset is Checked (current: '{ds.status}')"
            )

        field_map = {f.field_name: f for f in ds.fields}
        allowed_langs = SUPPORTED_ANSWER_LANGUAGES | {"en"}

        previous = json.loads(ds.answer_translations_json or "[]")
        prev_confirmed = {
            entry.get("value")
            for entry in previous
            if isinstance(entry, dict) and entry.get("answer")
        }

        cleaned: list[dict[str, Any]] = []
        seen: set[str] = set()
        for raw in items:
            val = str(raw.get("value") or "").strip()
            if not val or val in seen:
                continue
            seen.add(val)
            raw_cols = raw.get("columns") or {}
            cols: dict[str, int] = {}
            for k, v in raw_cols.items():
                col_name = str(k).strip()
                if not col_name:
                    continue
                fdef = field_map.get(col_name)
                if fdef is None:
                    raise DomainValidationError(f"Column '{col_name}' does not exist in dataset '{dataset_id}'")
                if fdef.is_identifier:
                    raise DomainValidationError(
                        f"Answer translations cannot target identifier column '{col_name}'"
                    )
                cnt = int(v)
                if cnt >= 0:
                    cols[col_name] = cnt

            lang = raw.get("language")
            clean_lang: str | None = None
            if lang is not None and str(lang).strip():
                clean_lang = str(lang).strip().lower()
                if clean_lang not in allowed_langs:
                    raise DomainValidationError(f"Unsupported translation language '{lang}'")

            cleaned.append(
                {
                    "value": val,
                    "columns": cols,
                    "total": int(raw.get("total") or sum(cols.values())),
                    "language": clean_lang,
                    "suggestion": raw.get("suggestion") or None,
                    "suggested_by": raw.get("suggested_by") or None,
                    "online_text": raw.get("online_text"),
                    "answer": raw.get("answer") or None,
                    "decided_by": raw.get("decided_by") or None,
                }
            )

        ds.answer_translations_json = json.dumps(cleaned, ensure_ascii=False)
        newly_confirmed = [entry["value"] for entry in cleaned if entry.get("answer") and entry["value"] not in prev_confirmed]
        AuditService.record(
            db,
            action="answer_translations_confirmed" if newly_confirmed else "answer_translations_saved",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="dataset",
            resource_id=ds.dataset_id,
            file_name=ds.file_name,
            details={
                "count": len(cleaned),
                "confirmed_count": sum(1 for e in cleaned if e.get("answer")),
                "newly_confirmed": newly_confirmed,
            },
        )
        db.commit()
        db.refresh(ds)
        return cleaned

    def suggest_answer_translation(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        dataset_id: str,
        *,
        value: str,
        language: str,
    ) -> str:
        """Option A (TRE-08): proxy a single non-English answer value to the online translator and audit the request."""
        require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN})
        ds = self.get_dataset(db, dataset_id)
        self.assert_coordinator_owner(principal, ds)
        if ds.status != DatasetStatus.CHECKED.value:
            raise StateConflictError(
                f"Translation suggestions require dataset to be in Checked state (current: '{ds.status}')"
            )

        try:
            clean_val, clean_lang = validate_single_answer_term(value, language)
            allowed_values = self._non_identifier_cell_values(ds)
            if clean_val not in allowed_values:
                raise DomainValidationError(
                    "Only answer values from non-identifier columns in this dataset may be sent to the online translator"
                )
            translated = self.translator.suggest_answer(clean_val, clean_lang)
        except Exception as exc:
            # Never persist rejected/unvalidated input text into the append-only audit log (prevents PII leakage)
            AuditService.record(
                db,
                action="online_translation_requested",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="dataset",
                resource_id=ds.dataset_id,
                file_name=ds.file_name,
                outcome="failed",
                details={
                    "value_length": len((value or "").strip()),
                    "language": (language or "").strip().lower(),
                    "error": str(exc),
                },
                commit=True,
            )
            raise

        AuditService.record(
            db,
            action="online_translation_requested",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="dataset",
            resource_id=ds.dataset_id,
            file_name=ds.file_name,
            details={"value": clean_val, "language": clean_lang, "translated_text": translated},
            commit=True,
        )
        return translated
