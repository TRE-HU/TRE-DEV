# Audit history, provenance and accountability

## Source requirements

The charter commits successful upload audit (TRE-03), approval and denial audit (TRE-11), and successful governed download audit (TRE-14). The MVP models also specify some state-transition and exploration audit events. PP-2 requires write-once original storage. PP-4 requires traceable project-scoped decisions and exports. A5 describes the AuditRecord shape and associations. A6 describes dataset states and selected record actions. The original references do not require a UI receipt for every event.

| Operation | Audit generation classification | Evidence and presentation |
|---|---|---|
| Account registration and verification | Proposed | Phase 13 account lifecycle and policy are extensions. No account-history generation was added. |
| Authentication and logout | Not specified | TRE-01/B1 specifies OIDC/session behavior. Provider sign-in events and TRE retention need a policy. |
| Dataset upload | Explicit MVP | TRE-03, PP-2, UC-1 and A3/A4/A6 record actor, filename and time on success. Show backend receipt when returned. |
| Upload failure | Not specified | A3/A4 specify rejection and no overwrite; no failed-upload audit action is prescribed. |
| Original storage confirmation | Explicit storage guarantee; separate audit event proposed | PP-2 and UC-1 require write-once storage and upload audit. Display an original-storage confirmation or checksum only when the backend supplies it. |
| Dataset validation | Explicit in MVP model | A6 models records for checked and checkFailed; TRE-04 requires shape result and errors. |
| Local-term creation or modification | Proposed | UC-3/TRE-05 require definition and blocking validation, with no explicit record action. Demo activity reflects actual saves without storing term values in the event. |
| Translation acceptance | Proposed | UC-5 and TRE-08 require accepted translation; event generation is not specified. |
| Processing and preparation | Partial explicit coverage | A6 records processFailed; UC-4/5 and TRE-06/07 require separate analysis object and preparation. A distinct successful preparation audit is proposed. |
| Dataset readiness transitions | Partial explicit coverage | A6 records uploaded, checked, checkFailed and processFailed. Comprehensive transition history is proposed. |
| Project creation | Not specified | TRE-09 and A5 define ownership and project creation. |
| Dataset access request | Proposed separate audit event | PP-4, UC-6, A5 and TRE-10 require a persistent scoped request, purpose and benefit. A separate submission audit event is not explicitly prescribed. |
| Access approval | Explicit MVP | TRE-11 and A7 require recording decisions. |
| Access denial | Explicit MVP | TRE-11 requires a reason and decision audit. |
| Dataset exploration | Explicit MVP model | A3 UC-8 and A4 call for an explored event when the view is returned. |
| Chart creation | Not specified | UC-9/TRE-13 describe charting from the AnalysisView. |
| Governed download | Explicit MVP | PP-4/UC-10/TRE-14 require audit on successful download. Audit receipt presentation is an extension. |
| Denied download | Not specified for audit generation | TRE-14 and S-12e require 403 and no file. Recording attempts needs separate policy. |

Sources include [scope](../scope.md), [A3](../models/A3-textual-use-cases.md), [A4](../models/A4-sequences.md), [A5](../models/A5-classes.md), [A6](../models/A6-state.md), [A7](../models/A7-activity.md), [B1](../architecture/B1-adr.md) and local Assignment 2 Charter pp. 4–5, 9–11, 14–16. TRE-20 is in the later backlog.

## Frontend and visibility

- Coordinator intake shows dataset ID, upload acceptance, and supplied version, timestamp, upload receipt, original storage confirmation and checksum. The dataset activity tab requests history for that specific dataset. The API determines coordinator scope.
- Researchers can see submission and decision timestamps on their request list, open personal activity and governed download history, and view authorized dataset provenance. Governed download prints the actual returned receipt reference or says audit confirmation was unavailable.
- Custodians can open an individual request's read-only history and view supplied submission/decision times, decision actor and receipt. Denial reason validation remains in the decision form. The backend determines assigned review scope.
- The shared table lists returned events, presents the newest first, and supports server paging and text/action filters. HTTP failures and denials show an error instead of rows. A receipt verification control checks the same reference against the proposed read-only API.
- Development activity is kept in memory, labeled as simulated and generated from the tested workflow actions. It has no server receipt, real storage evidence or backend audit integrity. Account events, charts, failed uploads and denied downloads do not generate demo audit rows. Production bundles exclude the in-memory generator. No app-wide viewer or new admin role was added.

## Backend responsibilities and staging

Agree event names, actor/role attribution, resource linkage, server clock, pagination ordering with tie-breakers, permitted metadata and disclosure policy. Generate and retain the authoritative records server-side. Define transaction behavior for successful exports and decisions, immutable original storage, data retention, failure evidence and integrity checks. Treat receipts as opaque and scoped, and never interpret a client presentation as evidence of tamper resistance.

On staging, confirm that upload receipt and timestamp link to the stored original, an overwrite attempt leaves the original unchanged, validation outcomes and preparation provenance match service state, approval and denial link to their actual actors and reasons, exploration produces the modeled record, and a successful governed download and its receipt reconcile against the authorized audit evidence. Verify that unauthorized histories and receipts disclose no records and unauthorized download emits no file. Include multi-project and multi-user attempts and a paging/order check.

TRE-20 can reuse the read-only table if the team later approves a scoped audit search service, review authority, field redaction, retention and export policy. That backlog item remains separate from these resource-scoped views. See the [API contract](API_CONTRACT.md) and [role matrix](ROLE_PERMISSION_MATRIX.md).
