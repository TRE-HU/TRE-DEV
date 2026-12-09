"""Processing & Preparation module: UC-4 Read-only De-identification + UC-5 Prepare Analysis Dataset."""

from __future__ import annotations

import csv
import io
import json
import re
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import DomainValidationError, ForbiddenError, NotFoundError, StateConflictError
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

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%b-%y", "%d-%b-%Y", "%m/%d/%Y")
_NEG_NUMBER_RE = re.compile(r"^-\d+(\.\d+)?$")


def _csv_safe_cell(val: str) -> str:
    """Neutralize spreadsheet formula injection (=, +, @, tab, CR, non-numeric leading -) in exported CSVs (OWASP A05)."""
    if not val:
        return val
    first = val[0]
    if first in ("=", "+", "@", "\t", "\r"):
        return "'" + val
    if first == "-" and not _NEG_NUMBER_RE.match(val):
        return "'" + val
    return val


def normalize_date(raw: str) -> str:
    val = (raw or "").strip()
    if not val:
        return ""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(val, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return val


def normalize_cell(field_name: str, raw: str, data_type: str = "string") -> str:
    """Normalize Swahili Yes/No, sex, mixed dates, and Kisumu lab sentinels (LDL, 99999, N/A)."""
    val = (raw or "").strip()
    if not val:
        return ""
    low = val.lower()

    if low in {"n/a", "na"}:
        return ""
    if field_name == "sex":
        if low in {"mwanamke", "f", "female"}:
            return "F"
        if low in {"mwanaume", "m", "male"}:
            return "M"
    if data_type == "boolean" or field_name in {"on_art", "pmtct_enrolled", "ltfu_flag"}:
        if low in {"ndiyo", "yes", "true", "1"}:
            return "Yes"
        if low in {"la", "no", "false", "0"}:
            return "No"
    if field_name == "cd4_count" and val == "99999":
        return ""
    if field_name == "viral_load_copies_ml" and low == "ldl":
        return ""
    if data_type == "date" or field_name.endswith("_date"):
        return normalize_date(val)
    return val


def phq9_severity(total: int) -> str:
    if total <= 4:
        return "None-minimal"
    if total <= 9:
        return "Mild"
    if total <= 14:
        return "Moderate"
    if total <= 19:
        return "Moderately severe"
    return "Severe"


def has_english_label(field: Any) -> bool:
    """A field has an English label unless its label is blank, the raw column name, or the local-language text.

    A dictionary import with an empty label column stores the raw column name (e.g. 'viral_load'), so that
    counts as missing. A readable label such as 'Sex' or 'Age (years)' counts as English.
    """
    label = (getattr(field, "label", "") or "").strip()
    if not label or label == (getattr(field, "field_name", "") or "").strip():
        return False
    source = (getattr(field, "source_label", "") or "").strip().lower()
    return not (source and label.lower() == source)


def needs_required_translation(field: Any) -> bool:
    """A translation is required when it would be the only English text researchers see for a field.

    Identifier columns are excluded because they are dropped before analysis.
    """
    return (
        not getattr(field, "is_identifier", False)
        and bool(getattr(field, "suggested_translation", None))
        and not getattr(field, "translation_accepted", False)
        and not has_english_label(field)
    )


SUPPORTED_IDENTIFIER_MODES: set[str] = {"drop"}


def validate_identifier_mode(mode: str | None) -> str:
    """Only 'drop' is supported. Hashing was removed: a salted hash of a phone number or CCC
    number can be reversed by hashing every possible value, so identifier columns are always dropped."""
    norm = (mode or "drop").strip().lower()
    if norm not in SUPPORTED_IDENTIFIER_MODES:
        raise DomainValidationError(
            f"Unsupported de-identification mode '{mode}'. Identifier columns are always dropped (mode 'drop')."
        )
    return norm


def transform_column_values(
    values: list[str],
    *,
    is_identifier: bool,
    mode: str = "drop",
) -> list[str] | None:
    """Unit-testable UC-4 de-identification transform (S2-UT-03 / S2-UT-04).

    Non-identifier values pass through unchanged; identifier columns are dropped (returns None).
    """
    validate_identifier_mode(mode)
    if not is_identifier:
        return list(values)
    return None


def _build_answer_override_map(
    answer_translations: list[dict[str, Any]] | None,
) -> dict[tuple[str, str], str]:
    """Build (column_name, trimmed_raw_value) -> confirmed answer action ('Yes'|'No'|'Unknown'|'Keep')."""
    overrides: dict[tuple[str, str], str] = {}
    if not answer_translations:
        return overrides
    for item in answer_translations:
        if not isinstance(item, dict):
            continue
        answer = item.get("answer")
        raw_val = str(item.get("value") or "").strip()
        if answer not in {"Yes", "No", "Unknown", "Keep"} or not raw_val:
            continue
        cols = item.get("columns") or {}
        if isinstance(cols, dict):
            for col_name in cols.keys():
                c = str(col_name).strip()
                if c:
                    overrides[(c, raw_val)] = answer
    return overrides


def deidentify_csv_bytes(
    raw_bytes: bytes,
    field_defs: list[FieldDefinition],
    *,
    identifier_mode: str = "drop",
    answer_translations: list[dict[str, Any]] | None = None,
) -> tuple[bytes, list[str], int]:
    """Read raw CSV bytes and return (deidentified_csv_bytes, output_headers, row_count).

    Every column marked is_identifier is dropped from the output.
    """
    validate_identifier_mode(identifier_mode)
    text = raw_bytes.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise DomainValidationError("Source CSV has no header")

    def_map = {f.field_name: f for f in field_defs}
    identifier_cols = {f.field_name for f in field_defs if f.is_identifier}
    answer_overrides = _build_answer_override_map(answer_translations)

    kept_headers: list[str] = []
    for col in reader.fieldnames:
        if col in identifier_cols:
            continue
        kept_headers.append(col)

    rows = list(reader)
    has_vl = "viral_load_copies_ml" in reader.fieldnames
    phq_cols = [f"phq9_q{i}" for i in range(1, 10)]
    has_phq = all(c in reader.fieldnames for c in phq_cols)

    out_headers = list(kept_headers)
    if has_vl and "vl_suppressed" not in out_headers:
        out_headers.append("vl_suppressed")
    if has_phq:
        for derived in ("phq9_total", "phq9_severity"):
            if derived not in out_headers:
                out_headers.append(derived)

    out_buf = io.StringIO()
    writer = csv.DictWriter(out_buf, fieldnames=out_headers, lineterminator="\n")
    writer.writeheader()

    for row in rows:
        out_row: dict[str, str] = {}
        for col in kept_headers:
            raw_val = row.get(col, "")
            trimmed = (raw_val or "").strip()
            override = answer_overrides.get((col, trimmed))
            if override == "Yes":
                out_row[col] = "Yes"
            elif override == "No":
                out_row[col] = "No"
            elif override == "Unknown":
                out_row[col] = ""
            elif override == "Keep":
                out_row[col] = trimmed
            else:
                dtype = def_map[col].data_type if col in def_map else "string"
                out_row[col] = _csv_safe_cell(normalize_cell(col, raw_val, dtype))
            if override in {"Yes", "No", "Unknown", "Keep"}:
                out_row[col] = _csv_safe_cell(out_row[col])

        if has_vl:
            raw_vl = (row.get("viral_load_copies_ml") or "").strip()
            if raw_vl.lower() == "ldl":
                out_row["vl_suppressed"] = "Yes"
            elif raw_vl.isdigit():
                out_row["vl_suppressed"] = "Yes" if int(raw_vl) < 1000 else "No"
            else:
                out_row["vl_suppressed"] = ""

        if has_phq:
            scores: list[int] = []
            valid_phq = True
            for c in phq_cols:
                raw_q = (row.get(c) or "").strip()
                if raw_q.isdigit():
                    scores.append(int(raw_q))
                else:
                    valid_phq = False
                    break
            if valid_phq:
                total = sum(scores)
                out_row["phq9_total"] = str(total)
                out_row["phq9_severity"] = phq9_severity(total)
            else:
                out_row["phq9_total"] = ""
                out_row["phq9_severity"] = ""

        writer.writerow(out_row)

    return out_buf.getvalue().encode("utf-8"), out_headers, len(rows)


class ProcessingService:
    """Implements UC-4 Process & De-identify (read-only origin -> new analysisObjectId) and UC-5 Prepare."""

    def __init__(self, storage: ObjectStorage, settings: Settings | None = None) -> None:
        self.storage = storage
        self.settings = settings or get_settings()

    def process_and_deidentify(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        dataset_id: str,
        *,
        identifier_mode: str = "drop",
        force_blocking_error: bool = False,
    ) -> Dataset:
        """A6 transition: Checked -> Processing -> AnalysisReady (or ProcessFailed). Never modifies originObjectId.

        Re-processing an AnalysisReady dataset that fails restores the previous analysis copy and
        stays AnalysisReady, so approved researchers keep access to the last good version.
        """
        require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN})
        identifier_mode = validate_identifier_mode(identifier_mode)

        ds = db.get(Dataset, dataset_id)
        if ds is None:
            raise NotFoundError(f"Dataset '{dataset_id}' not found")
        if principal.role == UserRole.COORDINATOR and ds.uploaded_by != principal.user_id:
            raise ForbiddenError("Coordinators may only process datasets they uploaded")
        if ds.status not in {DatasetStatus.CHECKED.value, DatasetStatus.ANALYSIS_READY.value}:
            raise StateConflictError(
                f"Dataset must be in 'Checked' state to process (current state: '{ds.status}')"
            )

        # UC-3 / PP-3 guard: prevent bypassing unresolved flagged local terms via direct /process API call
        unresolved_terms = [
            t.term
            for t in db.scalars(select(LocalTerm).where(LocalTerm.dataset_id == ds.dataset_id)).all()
            if t.is_flagged and (not t.is_resolved or not (t.definition or "").strip())
        ]
        if unresolved_terms:
            raise DomainValidationError(
                f"Processing blocked: unresolved local term(s) require definitions: {', '.join(unresolved_terms)}"
            )

        # UC-5 gate: the coordinator prepares the dictionary before processing (screen S-06 order)
        if not ds.is_prepared:
            raise StateConflictError(
                "Prepare the dataset before processing: call POST /datasets/{id}/prepare first (UC-5)"
            )

        # Remember the last good analysis copy so a failed re-process can restore it (gap 6)
        previous_status = ds.status
        previous_analysis_object_id = ds.analysis_object_id
        previous_analysis_sha256 = ds.analysis_sha256

        # Transition to Processing
        ds.status = DatasetStatus.PROCESSING.value
        db.flush()

        try:
            if force_blocking_error:
                raise DomainValidationError("Blocking de-identification error triggered")

            # Read-only fetch of vaulted origin using authoritative server-side origin_object_id (A08)
            raw_bytes = self.storage.get(ds.origin_object_id)
            if compute_sha256(raw_bytes) != ds.origin_sha256:
                raise DomainValidationError("Origin vault integrity check failed (SHA-256 mismatch)")

            confirmed_translations = json.loads(ds.answer_translations_json or "[]")
            analysis_bytes, out_headers, row_count = deidentify_csv_bytes(
                raw_bytes,
                list(ds.fields),
                identifier_mode=identifier_mode,
                answer_translations=confirmed_translations,
            )

            # Write brand-new analysis object via Soft WORM put_new; originObjectId is never touched
            analysis_object_id = f"analysis/{ds.dataset_id}/{uuid.uuid4()}.csv"
            stored_analysis = self.storage.put_new(analysis_object_id, analysis_bytes)

            # Register derived columns in FieldDefinition dictionary & refresh types of translated columns
            existing_fields = {f.field_name: f for f in ds.fields}
            translated_cols = {
                str(col).strip()
                for entry in confirmed_translations
                if isinstance(entry, dict) and entry.get("answer") in {"Yes", "No", "Unknown", "Keep"}
                for col in (entry.get("columns") or {}).keys()
                if str(col).strip()
            }
            if translated_cols:
                out_reader = csv.DictReader(io.StringIO(analysis_bytes.decode("utf-8-sig")))
                col_vals: dict[str, list[str]] = {c: [] for c in translated_cols if c in existing_fields}
                for out_row in out_reader:
                    for col in col_vals:
                        v = (out_row.get(col) or "").strip()
                        if v:
                            col_vals[col].append(v)
                for col, vals in col_vals.items():
                    fdef = existing_fields[col]
                    if fdef.is_identifier or not vals:
                        continue
                    distinct = sorted(set(vals))
                    if all(v.lower() in {"yes", "no"} for v in distinct):
                        fdef.data_type = "boolean"
                    elif fdef.data_type == "string" and 2 <= len(distinct) <= 8:
                        fdef.data_type = "category"
                        if not fdef.allowed_values:
                            fdef.allowed_values = ", ".join(distinct)

            existing_names = set(existing_fields.keys())
            derived_meta = {
                "vl_suppressed": ("Viral load suppressed (<1000 copies/mL)", "boolean"),
                "phq9_total": ("PHQ-9 total depression score (0-27)", "integer"),
                "phq9_severity": ("PHQ-9 severity category", "category"),
            }
            for col in out_headers:
                if col not in existing_names:
                    label, dtype = derived_meta.get(col, (col.replace("_", " ").title(), "string"))
                    db.add(
                        FieldDefinition(
                            dataset_id=ds.dataset_id,
                            field_name=col,
                            label=label,
                            data_type=dtype,
                            is_identifier=False,
                            cohort_filter_enabled=True,
                        )
                    )

            ds.analysis_object_id = stored_analysis.object_id
            ds.analysis_sha256 = stored_analysis.sha256
            ds.row_count = row_count
            ds.status = DatasetStatus.ANALYSIS_READY.value

            AuditService.record(
                db,
                action="deidentified",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="dataset",
                resource_id=ds.dataset_id,
                file_name=ds.file_name,
                details={
                    "origin_object_id": ds.origin_object_id,
                    "origin_sha256_verified": ds.origin_sha256,
                    "analysis_object_id": stored_analysis.object_id,
                    "analysis_sha256": stored_analysis.sha256,
                    "identifier_mode": identifier_mode,
                    "row_count": row_count,
                },
            )
            db.commit()
            db.refresh(ds)
            return ds
        except Exception as exc:
            # Discard any partial changes from this attempt (e.g. derived FieldDefinitions)
            db.rollback()
            ds = db.get(Dataset, dataset_id)
            assert ds is not None
            restored = (
                previous_status == DatasetStatus.ANALYSIS_READY.value
                and previous_analysis_object_id is not None
            )
            if restored:
                # A re-process of an AnalysisReady dataset failed: keep serving the last good copy
                ds.status = DatasetStatus.ANALYSIS_READY.value
                ds.analysis_object_id = previous_analysis_object_id
                ds.analysis_sha256 = previous_analysis_sha256
            else:
                ds.status = DatasetStatus.PROCESS_FAILED.value
                ds.analysis_object_id = None
                ds.analysis_sha256 = None
            AuditService.record(
                db,
                action="processFailed",
                actor_id=principal.user_id,
                actor_role=principal.role.value,
                resource_type="dataset",
                resource_id=ds.dataset_id,
                file_name=ds.file_name,
                outcome="failed",
                details={
                    "error": str(exc),
                    "restored_previous_analysis": restored,
                    "status_after_failure": ds.status,
                },
            )
            db.commit()
            if isinstance(exc, DomainValidationError):
                raise
            raise DomainValidationError(f"De-identification failed: {exc}") from exc

    def prepare_analysis_dataset(
        self,
        db: Session,
        principal: AuthenticatedPrincipal,
        dataset_id: str,
    ) -> dict[str, Any]:
        """UC-5 Prepare analysis dataset: verifies all flagged LocalTerms & translations, returns FAIR dictionary.

        Done by the dataset's coordinator (or an admin) before processing; processing requires it.
        Researchers read the prepared dictionary through their approved project instead.
        """
        require_roles(principal, {UserRole.COORDINATOR, UserRole.ADMIN})

        ds = db.get(Dataset, dataset_id)
        if ds is None:
            raise NotFoundError(f"Dataset '{dataset_id}' not found")
        if principal.role == UserRole.COORDINATOR and ds.uploaded_by != principal.user_id:
            raise ForbiddenError("Coordinators may only prepare datasets they uploaded")
        if ds.status not in {DatasetStatus.CHECKED.value, DatasetStatus.ANALYSIS_READY.value}:
            raise StateConflictError(
                f"Dataset must be Checked or AnalysisReady to prepare (current: '{ds.status}')"
            )

        # UC-3 / S2-UT-06 guard: every flagged local term MUST have a non-empty definition
        unresolved_terms = [
            t.term
            for t in db.scalars(select(LocalTerm).where(LocalTerm.dataset_id == ds.dataset_id)).all()
            if t.is_flagged and (not t.is_resolved or not (t.definition or "").strip())
        ]
        if unresolved_terms:
            raise DomainValidationError(
                f"Preparation blocked: unresolved local term(s) require definitions: {', '.join(unresolved_terms)}"
            )

        fields = list(db.scalars(select(FieldDefinition).where(FieldDefinition.dataset_id == ds.dataset_id)).all())
        if not fields:
            raise DomainValidationError("Preparation blocked: dataset has no dictionary field definitions")

        # S2-UT-06 / S2-IT-05: an unaccepted *required* translation blocks readiness, naming the field
        required_unaccepted = sorted(f.field_name for f in fields if needs_required_translation(f))
        if required_unaccepted:
            raise DomainValidationError(
                "Preparation blocked: translation not accepted for field(s) with no English label: "
                f"{', '.join(required_unaccepted)}. Accept the suggested translation or add an English label."
            )

        # TRE-08 / S2-IT-08: other unaccepted machine suggestions are NOT exposed to researchers
        unaccepted_translations = [
            f.field_name
            for f in fields
            if f.suggested_translation and not f.translation_accepted
        ]

        # Validation Report: check dictionary vs actual analysis CSV columns if AnalysisReady
        mismatches: list[str] = []
        if ds.analysis_object_id and self.storage.exists(ds.analysis_object_id):
            analysis_csv = self.storage.get(ds.analysis_object_id).decode("utf-8-sig")
            csv_cols = set(next(csv.reader(io.StringIO(analysis_csv)), []))
            non_id_dict_cols = {f.field_name for f in fields if not f.is_identifier}
            missing_in_dict = sorted(csv_cols - non_id_dict_cols)
            if missing_in_dict:
                mismatches.append(f"Field(s) in analysis data missing from dictionary: {', '.join(missing_in_dict)}")

        ds.is_prepared = True
        AuditService.record(
            db,
            action="prepared",
            actor_id=principal.user_id,
            actor_role=principal.role.value,
            resource_type="dataset",
            resource_id=ds.dataset_id,
            details={
                "field_count": len(fields),
                "unaccepted_translations_hidden": unaccepted_translations,
                "dictionary_mismatches": mismatches,
            },
        )
        db.commit()
        db.refresh(ds)

        return {
            "dataset_id": ds.dataset_id,
            "status": ds.status,
            "is_prepared": ds.is_prepared,
            "dictionary_count": len(fields),
            "unaccepted_translations_hidden": unaccepted_translations,
            "validation_mismatches": mismatches,
            "visible_fields": [
                {
                    "field_name": f.field_name,
                    "label": f.accepted_translation if (f.translation_accepted and f.accepted_translation) else f.label,
                    "data_type": f.data_type,
                    "is_identifier": f.is_identifier,
                    "cohort_filter_enabled": f.cohort_filter_enabled,
                    "translation_accepted": f.translation_accepted,
                }
                for f in fields
                if not f.is_identifier
            ],
        }
