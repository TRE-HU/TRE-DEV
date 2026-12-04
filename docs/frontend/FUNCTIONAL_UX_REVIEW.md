# Phase 15 functional UX review

## Findings and verified requirements

The old demo upload selected between two canned reports. It never read the user's file. The project dataset API returned the same catalogue for every project, and a timer promoted a new request to approved without a custodian decision. Prepared coordinator uploads were absent from catalogue and analysis. These behaviors hid the difference between dataset discovery, project association and access.

The review used AGENTS.md, the Assignment 2 Charter and Sprint Plans, Prototype Flow and Traceability, TRE MVP and A1–A7 models, user-group matrix, personas, frontend design plan, and the existing frontend and its contract. The assignment brief and Business Model Canvas supply broader project context. The four Aridhia references informed the dense catalogue, metadata panels and split analysis layout. The charter originally assigned intake UI to Anu and upload/check acceptance to Manushi. Phase 15 assigns frontend delivery and QA to Manushi while data remains with Anu and services remain with their backend and infrastructure owners.

| Verified source | Requirement and frontend treatment |
|---|---|
| UC-1, PP-2, A3–A5, TRE-02/03/15 | A coordinator submits actual bytes. The service returns a new dataset and original object identity and writes the upload audit. S-03e shows an explicit overwrite rejection returned by the service. Matching filenames can belong to separate objects. |
| UC-2, PP-2, A2/A4/A6, TRE-04 | The included check runs after upload, yields Checked or CheckFailed, and blocks preparation after failure. The local demo precheck is supplemental to this lifecycle. |
| UC-3, PP-3, TRE-05 | Capture site terms when present and require definitions for unresolved terms before preparation. Accepted translations come from authorized metadata. |
| UC-4/5, PP-5, A5/A6, TRE-06/07 | Processing reads the original. A separate prepared object is required for AnalysisReady. Preparation and integrity are service responsibilities. |
| UC-6/7/10, PP-4, A5/A7, TRE-09/10/11/14/18 | Scope requests to project and dataset, capture purpose and benefit, require a reason for denial, and enforce current approval for governed download. Successful governed exports are audited by the service. |
| UC-8/9, PP-1, TRE-12/13a/19 | Approved and AnalysisReady are required. The table and chart use the authorized AnalysisView. Aggregation covers all filtered records. |

Independent discovery before project creation, a separate contributed-dataset index, empty-project onboarding, inline project creation during an access request, scoped activity tabs and demo switching/reset are Phase 15 UX decisions. The user-group matrix supports dataset search and review of origin. Specific route paths, search facets and permission DTOs are provisional. TRE-08 translation review remains a separate feature. TRE-20 remains deferred.

## Workflow and data handling

- Coordinator chooses or drops a CSV, reviews its name and size, enters optional metadata and submits. Demo mode also offers a local structural precheck. HTTP mode submits multipart bytes and uses server results. Check reports show actual and expected fields, shape, malformed rows, blocking errors and warnings. Corrected uploads get new demo object IDs. Local terms and preparation are separate actions.
- Demo Kisumu uses Anu's required headers `patient_id`, `age` and `visit_date` and a curated subset of the documented types and missing-value conventions. It omits pseudonyms, direct identifiers and free text from prepared analysis and preserves typed values for selected synthetic measures. General CSV checks structure and counts missing cells without imposing study-specific columns or guessing types. Its analysis contains synthetic row ordinals and populated-field counts. These fixtures and transformations demonstrate lineage and require synthetic input.
- Researcher discovery uses shared `datasetId` and permitted metadata. Projects start without requests, grants, views or associated datasets. The newest request for a project–dataset pair determines its displayed relationship status, while older decisions stay in history. Project ownership conveys no dataset grant.
- An assigned demo custodian decides the exact submitted request. A notification and scoped activity are recorded for that decision. Researcher analysis, full-view charting and simulated download resolve the uploaded dataset's prepared source. The demo download checks the source and shows its record count without issuing an attachment.
- Demo state is in memory for the current app instance. A persona switch in the account menu preserves the session's data, and reset or page reload clears uploaded inputs and derived data. Only the selected seeded persona can be stored in session storage. The production build uses the HTTP adapter.

## Evidence and remaining dependencies

The connected Playwright scenario exercises the native chooser, two different CSV inputs under the same filename, check failure and recovery, actual uploaded values, scoped approval and denial, full-view chart counts and simulated download history at both desktop sizes. Focused cases cover quoted multiline data, file drop, overwrite rejection and processing failure. See [QA execution](QA_TEST_RESULTS.md) and the [screenshot index](screenshots/README.md).

Staging requires the backend and data teams to confirm upload and version policy, authoritative schema, catalogue and dictionary disclosure policy, scoped grants, prepared-object lineage, export policy and audit evidence. [Backend handoff](BACKEND_HANDOFF.md)
