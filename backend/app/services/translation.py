"""TranslationService abstraction (UC-5 / TRE-08): clinical glossary + server-side single-word MyMemory proxy."""

from __future__ import annotations

import html
import re
from typing import Protocol

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import DomainValidationError, ServiceUnavailableError

SWAHILI_CLINICAL_GLOSSARY: dict[str, str] = {
    "nambari ya ccc": "Clinic CCC number (Comprehensive Care Centre ID)",
    "jina": "Participant name",
    "simu": "Phone number",
    "kijiji": "Village",
    "tarehe ya kuzaliwa": "Date of birth",
    "umri": "Age (years)",
    "jinsia": "Sex (Female / Male)",
    "tarehe ya ziara": "Baseline visit date",
    "anatumia arv": "Currently on ART (Yes / No)",
    "tarehe ya kuanza arv": "ART start date",
    "dozi zilizokosa": "ART doses missed in last 7 days",
    "phq-9 swali 1": "PHQ-9 item 1: Little interest or pleasure in doing things",
    "phq-9 swali 2": "PHQ-9 item 2: Feeling down, depressed, or hopeless",
    "phq-9 swali 3": "PHQ-9 item 3: Trouble falling/staying asleep or sleeping too much",
    "phq-9 swali 4": "PHQ-9 item 4: Feeling tired or having little energy",
    "phq-9 swali 5": "PHQ-9 item 5: Poor appetite or overeating",
    "phq-9 swali 6": "PHQ-9 item 6: Feeling bad about yourself",
    "phq-9 swali 7": "PHQ-9 item 7: Trouble concentrating on things",
    "phq-9 swali 8": "PHQ-9 item 8: Moving/speaking slowly or being fidgety/restless",
    "phq-9 swali 9": "PHQ-9 item 9: Thoughts of being better off dead or self-harm",
}

SUPPORTED_ANSWER_LANGUAGES: set[str] = {"sw", "hi", "am", "fr", "es", "pt"}
_WHITESPACE_RE = re.compile(r"\s+")


def normalize_translation_text(raw: str) -> str:
    """Decode HTML entities (e.g. &#10;) and collapse whitespace from online translator responses."""
    return _WHITESPACE_RE.sub(" ", html.unescape(raw or "")).strip()


def validate_single_answer_term(value: str, language: str) -> tuple[str, str]:
    """Ensure only one short answer value and a supported language code leave the TRE (never rows/PII)."""
    clean_val = (value or "").strip()
    if not clean_val:
        raise DomainValidationError("Answer value to translate must not be empty")
    if len(clean_val) > 80 or any(ch in clean_val for ch in (",", "\n", "\r", "\t")):
        raise DomainValidationError("Only a single short answer value may be sent to the online translator")
    clean_lang = (language or "").strip().lower()
    if clean_lang not in SUPPORTED_ANSWER_LANGUAGES:
        raise DomainValidationError(
            f"Unsupported translation language '{language}'. Supported codes: {', '.join(sorted(SUPPORTED_ANSWER_LANGUAGES))}"
        )
    return clean_val, clean_lang


class TranslationProvider(Protocol):
    def suggest(self, source_label: str, field_name: str) -> str: ...
    def suggest_answer(self, value: str, language: str) -> str: ...


class LocalClinicalTranslationService:
    """Provides local glossary suggestions + server-side single-word MyMemory proxy (human confirmation required)."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def suggest(self, source_label: str, field_name: str) -> str:
        key = (source_label or "").strip().lower()
        if key in SWAHILI_CLINICAL_GLOSSARY:
            return SWAHILI_CLINICAL_GLOSSARY[key]
        if key:
            return f"Suggested English label for '{source_label.strip()}'"
        return field_name.replace("_", " ").strip().title()

    def suggest_answer(self, value: str, language: str) -> str:
        clean_val, clean_lang = validate_single_answer_term(value, language)
        api_url = (self.settings.translation_api_url or "").strip()
        if not api_url:
            raise ServiceUnavailableError("Online translator endpoint is not configured.")
        if self.settings.require_https_externals and not api_url.startswith("https://"):
            raise ServiceUnavailableError("Online translator endpoint must use HTTPS.")
        try:
            resp = httpx.get(
                api_url,
                params={"q": clean_val, "langpair": f"{clean_lang}|en"},
                timeout=6.0,
                follow_redirects=False,
            )
            resp.raise_for_status()
            body = resp.json()
        except Exception as exc:
            raise ServiceUnavailableError("The online translator could not be reached.") from exc

        if body.get("quotaFinished"):
            raise ServiceUnavailableError(
                "The online translator's free daily limit is used up. Choose the answer yourself."
            )
        status = body.get("responseStatus")
        data = body.get("responseData")
        if str(status) != "200" or not isinstance(data, dict):
            raise ServiceUnavailableError("The online translator could not translate this word.")
        translated = normalize_translation_text(str(data.get("translatedText") or ""))
        if not translated:
            raise ServiceUnavailableError("The online translator could not translate this word.")
        return translated
