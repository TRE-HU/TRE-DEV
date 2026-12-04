# Coordinator upload options: answer translation and local definitions

Frontend UX designed by Anu Upadhyaya; full-stack FastAPI endpoints, database migration, and processing integration wired across both demo and production modes. Covers UC-3/TRE-05 (local terms), TRE-08 (accept translations), PP-3 and PP-5.

## What the coordinator sees

| Where | Screen | Behavior |
|---|---|---|
| Upload | S-03 | **Option A · Translate answers to English** (on by default; language "work it out" or chosen). **Option B · Local definitions (optional)**: a CSV with `term,definition` columns, checked before upload; a wrong file shows S-03e. A blank template can be downloaded. |
| After upload | S-04 | A pop-up asks each open question one at a time: unanswered translations, then local terms without a definition (flagged terms and site terms the check detected). Every question can be skipped; **Finish later** closes it. It opens once per upload. |
| Check, local terms | S-04, S-05 | "Translations of yes/no answers" table (written answer, where found, language, English, decided by). An "Answer N open question(s)" reminder reopens the pop-up. S-05 can also import a definitions file. |
| Prepare | S-06 | **Unchanged rule:** preparation still waits until flagged local terms are defined (PP-3). Unanswered translations do not block. |

## Where each option works

| Feature | Demo mode (`npm run dev:demo`) | Real server (FastAPI adapter) |
|---|---|---|
| Option B: definitions file | Yes | Yes: `POST /api/v1/datasets/{id}/local-terms/import` |
| Pop-up questions about local terms | Yes | Yes: flagged terms + `check_report.detected_site_terms`; saved via `POST /api/v1/datasets/{id}/local-terms` |
| Option A: translate answers | Yes (browser demo adapter) | Yes: `POST /api/v1/datasets/{id}/answer-translations` and server-side proxy `POST /api/v1/datasets/{id}/answer-translations/suggest` |

## How a translation is decided

1. A built-in dictionary (`frontend/src/api/answers.ts`) suggests known words: Swahili (Ndiyo, La, Hapana, Sijui), Hindi in Devanagari and Latin letters (हाँ, नहीं, haan, nahi, पता नहीं), French, Spanish, Portuguese. The suggestion is preselected.
2. For any other word, the coordinator can click **Ask the online translator** ([MyMemory](https://mymemory.translated.net), free, no account or key). In production, the browser calls `POST /api/v1/datasets/{id}/answer-translations/suggest` under strict same-origin CSP (`connect-src 'self'`), and the FastAPI server validates and forwards only that single short word and its language code (never rows, IDs, or PII) and records an append-only `online_translation_requested` audit event.
3. The coordinator confirms Yes, No, Don't know (blank cell) or Keep as written. "Decided by" records the source and the person.
4. During `POST /api/v1/datasets/{id}/process`, confirmed answers are applied per column before built-in normalization (`Yes` → `Yes`, `No` → `No`, `Unknown` → blank, `Keep` → raw trimmed value).

Machine output is never applied on its own. For example, MyMemory translates the polite Hindi "जी हाँ" as "Hell yeah." The app reads that as Yes but shows the raw text and requires human confirmation.

## Backend API contract for Option A

| Route | Body | Result |
|---|---|---|
| `POST /api/v1/datasets/{id}/answer-translations` | `{items: [{value, columns, total, language, suggestion, suggested_by, online_text, answer, decided_by}]}` | `{dataset_id, items}`; owning coordinator or admin only; `409` unless `Checked` |
| `POST /api/v1/datasets/{id}/answer-translations/suggest` | `{value, language}` | `{translated_text}`; server validates a single short value, proxies MyMemory, audits `online_translation_requested`; `503` on quota/network error |
| `GET /api/v1/coordinator/datasets/{id}` | — | includes `answer_translations` (redacted from researchers) |

## Tests

| Level | File | Covers |
|---|---|---|
| Backend pytest | `backend/tests/test_answer_translations.py` | Option A save/confirm, server-side MyMemory proxy (mocked), PII/row rejection, 503 quota/network handling, owner/state guards, researcher redaction, de-identification rewrite (`Yes`/`No`/`Unknown`/`Keep`), Alembic `0003` upgrade/downgrade |
| Frontend unit | `frontend/tests/unit/answers.test.ts` | Detection (never identifier columns), suggestions, language guess, reading translator replies, definitions files, CSV reader |
| Frontend browser | `frontend/tests/e2e/upload-options.spec.ts` | Option A with dictionary + online translator (only one word sent), Option B (wrong file refused, file answers terms up front), translator unreachable, reminder |
| Frontend browser | `audit`, `functional-ux`, `onboarding` specs | `answerQuestionsLater()` closes the new pop-up, then original flows run unchanged |

## Fixtures

- `frontend/tests/fixtures/delhi-demo.csv`: synthetic Delhi follow-up with Hindi answers.
- `frontend/tests/fixtures/local-terms.csv`: LDL and LTFU definitions in the `kisumu_local_terms.csv` format.
