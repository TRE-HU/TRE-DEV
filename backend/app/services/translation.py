"""TranslationService abstraction (UC-5 / TRE-08) with built-in Kisumu Swahili clinical glossary."""

from __future__ import annotations

from typing import Protocol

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


class TranslationProvider(Protocol):
    def suggest(self, source_label: str, field_name: str) -> str: ...


class LocalClinicalTranslationService:
    """Provides machine-suggested English translations for Swahili/local field labels (must be explicitly accepted)."""

    def suggest(self, source_label: str, field_name: str) -> str:
        key = (source_label or "").strip().lower()
        if key in SWAHILI_CLINICAL_GLOSSARY:
            return SWAHILI_CLINICAL_GLOSSARY[key]
        if key:
            return f"Suggested English label for '{source_label.strip()}'"
        return field_name.replace("_", " ").strip().title()
