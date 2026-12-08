# Phase 21 implementation report

Phase 21 modernized the seven coordinator, three custodian and one shared authenticated profile templates from the [Phase 18 inventory](../phase-18/PAGE_REDESIGN_PLAN.md). Together with [Phase 20](../phase-20/IMPLEMENTATION_REPORT.md), this covers all 27 inventoried authenticated templates. The repository is `C:/Users/manus/Documents/TRE-DEV`. Branch `feature/inner-pages-redesign` remained at `970269fe69d8a69e3e28f43ba1f4fac9a10b1525` with the prior phases’ approved work in the working tree. Verification reused the existing localhost development frontend and FastAPI service.

## Page outcomes and traceability

| Stage | Template and route | Modernization | Existing trace |
|---|---|---|---|
| 21A | Coordinator home, `/` | Compact intake panel with prominent Upload and My datasets entries. | TRE-01/02, roles |
| 21A | My datasets, `/coordinator/datasets` | Grouped search, lifecycle filter and sort, named local table scroll and clearly spaced per-row links. All six lifecycle labels are textual. | R19, UC-1–5, functional-ux, audit |
| 21A | Upload, `/coordinator/uploads/new` | File chooser and study metadata side by side on desktop, stacked on mobile. Visible Option A/B instructions, selected-file controls, feedback and submission group. | S-03/e, TRE-02/03/15, UC-1, PP-2 |
| 21A | Check Report, `/coordinator/datasets/:datasetId/check` | Places the existing verdict, blocking issues and remediation before dimensions. Warnings have their own labeled treatment. Dataset provenance stays alongside the report. | S-04/e, TRE-04, UC-2, PP-2 |
| 21A | Local Terms, `/coordinator/datasets/:datasetId/local-terms` | Groups the term list and editing controls, preserves the dictionary and answer review, and restores focus to the persistent page heading after the dialog closes and the intake reloads. | S-05/e, TRE-05, UC-3, PP-3 |
| 21A | Prepare, `/coordinator/datasets/:datasetId/prepare` | Places the current lifecycle label, blocking issues, terms, preparation controls and existing prerequisites in the workflow column. Dictionary classifications and provenance remain visible when supplied. | S-06, TRE-06–08, UC-4/5, PP-5 |
| 21A | Dataset Activity, `/coordinator/datasets/:datasetId/activity` | Keeps the dataset tab context, aligns activity filters and supports keyboard scrolling of the dense history table. | R28, audit |
| 21B | Custodian home, `/` | Compact review panel with a direct queue entry and the existing project-scoped review description. | TRE-01/11, roles |
| 21B | Review Queue, `/custodian/requests` | Aligns search and status controls, emphasizes dataset links and retains statuses and pagination in a keyboard-scrollable table. | S-09, TRE-11/18, UC-7, PP-4 |
| 21B | Review Request, `/custodian/requests/:requestId` | Groups requester, project, dataset and rationale in the evidence panel. Pending decision controls sit alongside the evidence on desktop and follow it on mobile. Recorded outcomes and history have their own headings. | S-09b/e, TRE-11/18, UC-7, PP-4 |
| 21C | Account profile, `/account/profile` | Groups assigned identity, role and verification in a read-only panel. Department and position are editable in the professional details panel. Edit focuses Department. Cancel and a successful save return focus to Edit profile. | R24–R27, onboarding, roles |

## Checkpoints and source

- **21A** passed 28 targeted Playwright instances before custodian work. The browser review covered the Option A/B layout, file selection and removal, all six A6 state labels, a failed check, blocked and analysis-ready preparation, a translation dialog and scoped activity. Browser fixtures supplied populated states.
- **21B** passed 10 targeted Playwright instances before profile work. Synthetic screenshots exercised approval, optional grant, required denial feedback and recorded history. The screenshot run sent zero decision writes.
- **21C** used the three local seeded role profiles. Keyboard edits were canceled against live data. Profile saves were exercised in the isolated onboarding suite.

| Source file | Phase 21 change |
|---|---|
| [app.tsx](../../../frontend/src/app.tsx) | Coordinator and custodian home styling hook. |
| [workflow-pages.tsx](../../../frontend/src/workflow-pages.tsx) | Intake, report, terminology, preparation, queue and decision presentation. |
| [activity.tsx](../../../frontend/src/activity.tsx) | Dataset activity styling hook and named, focusable table scroll region. |
| [accounts.tsx](../../../frontend/src/accounts.tsx) | Authenticated profile markup and edit focus. |
| [main.tsx](../../../frontend/src/main.tsx) | Imports the scoped stylesheet. |
| [operations.css](../../../frontend/src/operations.css) | Layout, spacing, state styling and responsive behavior using existing tokens. |

Existing route and test identifiers remain in use. The source diff preserves form conditions and payloads, upload parsing, translation exclusions, preparation gates, role and ownership checks, review state eligibility, audit receipt handling and profile field limits. The presentation retains the A6 state machine’s `Uploaded`, `Checked`, `CheckFailed`, `Processing`, `AnalysisReady` and `ProcessFailed` representations. [A6 state machine](../../models/A6-state.md) · [API contract](../API_CONTRACT.md) · [Role matrix](../ROLE_PERMISSION_MATRIX.md) · [Traceability](../TRACEABILITY_MATRIX.md)

## Integration follow-ups

- **PR #13** The existing frontend displays classifications and existing preparation actions. It has no identifier unmarking form with an audited reason and no explicit last-good-copy status after a failed reprocess. The frontend adapter has no identifier mutation method. These backend paths were outside the visual phase. [Backend intake](../../../backend/app/services/intake.py) · [Backend processing](../../../backend/app/services/processing.py)
- **PR #14** The FastAPI frontend adapter still lists requests, resolves the detail’s project and dataset titles separately, and can display the project ID in the queue. Request dates remain in the detail. Researcher download intent has no distinct display. The existing optional custodian grant still represents the decision. [FastAPI adapter](../../../frontend/src/api/fastapi.ts) · [Phase 18 finding](../phase-18/DESIGN_AUDIT.md#integration-findings-requiring-separate-decisions)

The [verification report](VERIFICATION_REPORT.md) records the regression and scope checks. The [screenshot index](screenshots/README.md) links to the after captures and their available historical counterparts.
