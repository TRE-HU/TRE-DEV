# Coordinator upload options: answer translation and local definitions

Owner: Anu Upadhyaya (PO, frontend/UX). Front-end only: no backend files change. Covers UC-3/TRE-05 (local terms), TRE-08 (accept translations), PP-3 and PP-5.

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
| Option B: definitions file | Yes | Yes: uses the existing `POST /datasets/{id}/local-terms/import` route |
| Pop-up questions about local terms | Yes | Yes: flagged terms, plus `check_report.detected_site_terms` not yet documented; answers saved with the existing `POST /local-terms` route |
| Option A: translate answers | Yes | **Hidden** until the backend supports it (the adapter does not offer `saveAnswers` / `translateAnswer`, so the screen does not show the option) |

## How a translation is decided (demo mode)

1. A built-in dictionary (`frontend/src/api/answers.ts`) suggests known words: Swahili (Ndiyo, La, Hapana, Sijui), Hindi in Devanagari and Latin letters (हाँ, नहीं, haan, nahi, पता नहीं), French, Spanish, Portuguese. The suggestion is preselected.
2. For any other word, the coordinator can click **Ask the online translator** ([MyMemory](https://mymemory.translated.net), free, no account or key). Only that one word and its language are sent.
3. The coordinator confirms Yes, No, Don't know (blank cell) or Keep as written. "Decided by" records the source and the person.

Machine output is never applied on its own. For example, MyMemory translates the polite Hindi "जी हाँ" as "Hell yeah." The app reads that as Yes but shows the raw text and requires confirmation.

## Proposal for backend support of Option A (for Jibek to decide)

The deployed SPA keeps `connect-src 'self'`, so the browser cannot call the translator itself. Real-server support would need, on the backend:

| Route | Body | Result |
|---|---|---|
| `POST /api/v1/datasets/{id}/answer-translations` | `{items: [{value, columns, total, language, suggestion, suggested_by, online_text, answer, decided_by}]}` | `{dataset_id, items}`; owner only; 409 unless `Checked` |
| `POST /api/v1/datasets/{id}/answer-translations/suggest` | `{value, language}` | `{translated_text}`; the server calls MyMemory with only that word; audited |
| `GET /api/v1/coordinator/datasets/{id}` | | adds `answer_translations` |

Processing would apply the confirmed answers per column before the built-in yes/no normalization. A tested reference implementation (service, routes, migration, 8 pytest tests) is available from Anu as a patch for review. The front-end adapter needs only two short methods once the routes exist.

## Tests

| Level | File | Covers |
|---|---|---|
| Unit | `tests/unit/answers.test.ts` | Detection (never identifier columns), suggestions, language guess, reading translator replies, definitions files, CSV reader |
| Browser | `tests/e2e/upload-options.spec.ts` | Option A with dictionary + online translator (only one word sent), Option B (wrong file refused, file answers terms up front), translator unreachable, reminder |
| Browser | `audit`, `functional-ux`, `onboarding` specs | One added step: `answerQuestionsLater()` closes the new pop-up, then the original steps run unchanged |

## Fixtures

- `frontend/tests/fixtures/delhi-demo.csv`: synthetic Delhi follow-up with Hindi answers.
- `frontend/tests/fixtures/local-terms.csv`: LDL and LTFU definitions in the `kisumu_local_terms.csv` format.
