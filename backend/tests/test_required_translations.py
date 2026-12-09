"""S2-UT-06 / S2-IT-05 (UC-5, TRE-07/08): an unaccepted *required* translation blocks Prepare, naming the field.

A translation is required when it would be the only English text researchers see: the field has no English
label (blank, the raw column name, or the local-language text). Identifier columns are dropped, so excluded.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.services.processing import needs_required_translation
from tests.conftest import KISUMU_DICTIONARY_CSV, KISUMU_RAW_CSV


def _field(**overrides):
    base = {
        "field_name": "on_art",
        "label": "on_art",
        "source_label": "Anatumia ARV",
        "is_identifier": False,
        "suggested_translation": "Currently on ART",
        "translation_accepted": False,
    }
    return SimpleNamespace(**{**base, **overrides})


@pytest.mark.parametrize(
    ("overrides", "required"),
    [
        ({}, True),  # label is the raw column name
        ({"label": ""}, True),
        ({"label": "Anatumia ARV"}, True),  # label is the local-language text
        ({"label": "Currently on ART"}, False),  # English label present
        ({"label": "On Art", "field_name": "on_art"}, False),  # readable upload default counts as English
        ({"translation_accepted": True}, False),
        ({"suggested_translation": None}, False),
        ({"is_identifier": True}, False),  # dropped before analysis
    ],
)
def test_s2_ut_06_required_translation_condition(overrides, required):
    assert needs_required_translation(_field(**overrides)) is required


def _upload_with_dictionary(client, tokens, dictionary_csv: bytes) -> str:
    up = client.post(
        "/api/v1/datasets/upload",
        headers=tokens["coordinator"],
        data={"title": "Required Translation Study"},
        files={"file": ("raw.csv", KISUMU_RAW_CSV, "text/csv")},
    )
    assert up.status_code == 201
    ds_id = up.json()["dataset_id"]
    imp = client.post(
        f"/api/v1/datasets/{ds_id}/dictionary/import",
        headers=tokens["coordinator"],
        files={"file": ("dict.csv", dictionary_csv, "text/csv")},
    )
    assert imp.status_code == 200
    return ds_id


def test_s2_it_05_unaccepted_required_translation_blocks_prepare(test_env, tokens):
    c = test_env["client"]
    # on_art has no English label (blank -> raw column name); visit_date's label is the Swahili text;
    # village (an identifier) also has no English label but is dropped, so it never blocks
    dictionary = (
        KISUMU_DICTIONARY_CSV.replace(b"on_art,Currently on ART,Anatumia ARV", b"on_art,,Anatumia ARV")
        .replace(b"visit_date,Baseline visit date,Tarehe ya ziara", b"visit_date,Tarehe ya ziara,Tarehe ya ziara")
        .replace(b"village,Village,Kijiji", b"village,,Kijiji")
    )
    assert dictionary.count(b"\n") == KISUMU_DICTIONARY_CSV.count(b"\n")
    ds_id = _upload_with_dictionary(c, tokens, dictionary)
    prepare = f"/api/v1/datasets/{ds_id}/prepare"
    coordinator = tokens["coordinator"]

    blocked = c.post(prepare, headers=coordinator)
    assert blocked.status_code == 422
    message = blocked.json()["error"]["message"]
    assert "on_art" in message and "visit_date" in message
    assert "village" not in message and "age" not in message
    assert c.get(f"/api/v1/datasets/{ds_id}", headers=coordinator).json()["is_prepared"] is False

    # Accepting the suggestion resolves on_art; visit_date still blocks
    accept = c.patch(
        f"/api/v1/datasets/{ds_id}/dictionary/on_art", headers=coordinator, json={"translation_accepted": True}
    )
    assert accept.status_code == 200
    still = c.post(prepare, headers=coordinator)
    assert still.status_code == 422
    assert "visit_date" in still.json()["error"]["message"] and "on_art" not in still.json()["error"]["message"]

    # Adding an English label also resolves it, without accepting the machine suggestion
    label = c.patch(
        f"/api/v1/datasets/{ds_id}/dictionary/visit_date", headers=coordinator, json={"label": "Baseline visit date"}
    )
    assert label.status_code == 200
    ready = c.post(prepare, headers=coordinator)
    assert ready.status_code == 200
    assert ready.json()["is_prepared"] is True


def test_fully_labelled_dictionary_prepares_with_unaccepted_suggestions(test_env, tokens):
    """Every Kisumu field has an English label, so its machine suggestions are optional and do not block."""
    c = test_env["client"]
    ds_id = _upload_with_dictionary(c, tokens, KISUMU_DICTIONARY_CSV)
    fields = c.get(f"/api/v1/datasets/{ds_id}", headers=tokens["coordinator"]).json()["fields"]
    assert any(f["suggested_translation"] and not f["translation_accepted"] for f in fields)
    ready = c.post(f"/api/v1/datasets/{ds_id}/prepare", headers=tokens["coordinator"])
    assert ready.status_code == 200
