## Coordinator upload options (front end only): translate answers (A) and local definitions file (B)

**Base branch:** `feature/frontend-qa` · **Owner:** Anu (PO, frontend/UX) · **Reviewer:** Manushi (frontend/QA)
**No backend files change.** Only `frontend/` and `docs/frontend/` are touched.

### What changes for Dr. Kamau
- **S-03 Upload** gets two options:
  - **A · Translate answers to English:** finds yes/no answers written in other languages (Ndiyo, हाँ, nahi…). A built-in dictionary suggests known words, an online translator can be asked about others (one word at a time), and the coordinator confirms every answer.
  - **B · Local definitions (optional):** a `term,definition` CSV (same format as `kisumu_local_terms.csv`), checked before upload. A blank template can be downloaded.
- **After upload, a pop-up asks each open question one at a time:** translations, then local terms without a definition, including site terms the server's check detected. Skip and Finish later are always available, and an "Answer N open question(s)" reminder reopens it.
- **PP-3 is unchanged:** preparation still waits for flagged local terms to be defined.

### Where it works
| | Demo mode | Real server |
|---|---|---|
| Option B and the local-term questions | ✓ | ✓ (existing `/local-terms/import` and `/local-terms` routes) |
| Option A | ✓ | Hidden until the backend supports it. A proposal for Jibek is in `docs/frontend/UPLOAD_OPTIONS.md`. |

The real-server adapter (`fastapi.ts`) gains only `importTerms` (7 lines). `fastapi-models.ts` gains one line to read `detected_site_terms`, which the server already sends.

### Changes to existing tests
`audit`, `functional-ux` and `onboarding` specs each get **one line**, `await answerQuestionsLater(page)`, because uploads with open questions now open the pop-up. Their original steps are unchanged.

### Test results on this branch (2026-12-04)
type-check ✓ · lint ✓ · unit **13/13** · build ✓ · production bundle safeguard ✓ · browser **38/38** (1440) · visual **9/9** (1920)

The production bundle contains neither the translator address nor any new server route.

### Demo
_(drag `tre-frontend-upload-options-demo.mp4` here)_
