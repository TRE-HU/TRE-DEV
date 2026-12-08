"""FAIR Catalogue, Dataset Upload/Check, Dictionary, LocalTerm, and Processing schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class FieldDefinitionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    field_id: str
    field_name: str
    label: str
    source_label: str
    data_type: str
    is_identifier: bool
    allowed_values: str
    notes: str
    suggested_translation: str | None = None
    accepted_translation: str | None = None
    translation_accepted: bool
    cohort_filter_enabled: bool


class FieldDefinitionUpdate(BaseModel):
    label: str | None = None
    is_identifier: bool | None = None
    suggested_translation: str | None = None
    accepted_translation: str | None = None
    translation_accepted: bool | None = None
    cohort_filter_enabled: bool | None = None
    # Required (10+ characters) when is_identifier changes from true to false; stored in the audit log
    reason: str | None = None


class LocalTermCreate(BaseModel):
    term: str
    definition: str | None = None
    flag_only: bool = False


class LocalTermOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    term_id: str
    dataset_id: str
    site: str
    term: str
    definition: str
    is_flagged: bool
    is_resolved: bool
    defined_by: str | None = None
    updated_at: datetime


class DatasetSummaryOut(BaseModel):
    dataset_id: str
    title: str
    description: str
    site: str
    tags: list[str]
    data_model: str
    status: str
    file_name: str
    origin_object_id: str
    origin_sha256: str
    analysis_object_id: str | None = None
    analysis_sha256: str | None = None
    row_count: int
    column_count: int
    cohort_builder_enabled: bool
    min_cohort_size: int
    is_prepared: bool
    uploaded_by: str
    created_at: datetime


class AnswerTranslationItem(BaseModel):
    value: str
    columns: dict[str, int] = Field(default_factory=dict)
    total: int = 0
    language: str | None = None
    suggestion: Literal["Yes", "No", "Unknown"] | None = None
    suggested_by: Literal["built-in dictionary", "online translator"] | None = None
    online_text: str | None = None
    answer: Literal["Yes", "No", "Unknown", "Keep"] | None = None
    decided_by: str | None = None


class AnswerTranslationsSaveRequest(BaseModel):
    items: list[AnswerTranslationItem]


class AnswerTranslationsOut(BaseModel):
    dataset_id: str
    items: list[AnswerTranslationItem]


class AnswerTranslationSuggestRequest(BaseModel):
    value: str
    language: str


class AnswerTranslationSuggestOut(BaseModel):
    translated_text: str


class DatasetDetailOut(DatasetSummaryOut):
    check_report: dict[str, Any]
    fields: list[FieldDefinitionOut]
    local_terms: list[LocalTermOut]
    answer_translations: list[AnswerTranslationItem] = Field(default_factory=list)


class ProcessDatasetRequest(BaseModel):
    # Only "drop" is accepted; identifier columns are always removed (hash mode was removed).
    identifier_mode: str = "drop"
    # Note: client-supplied object IDs are intentionally ignored by the server (A08 integrity)


class DatasetGovernanceUpdate(BaseModel):
    cohort_builder_enabled: bool | None = None
    min_cohort_size: int | None = None


class ProjectDictionaryOut(BaseModel):
    project_id: str
    dataset_id: str
    fields: list[FieldDefinitionOut]
