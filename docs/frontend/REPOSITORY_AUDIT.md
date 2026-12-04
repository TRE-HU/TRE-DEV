# Phase 0 repository and requirements audit

Phase 16 fetched the newly published `origin/jibek-backend-api` branch at `576c7fe`. Its routes, models, identity and services were inspected read-only. The historical statements below describe the original refs. [Current backend operation inventory](BACKEND_HANDOFF.md)

Audit date: 2026-12-02. Snapshot: `feature/frontend-qa` at `d56cd6a`, with a clean tracked baseline. Evidence comes from the working tree and locally fetched refs. Live AWS, GitHub Actions and unfetched work were outside the audit.

## Source review

| Source | Verified findings |
|---|---|
| Local AGENTS.md | Researcher frontend and QA scope, priority backlog, supported screen IDs, mock and visual acceptance requirements. This file and the reference directory are excluded locally by .git/info/exclude. |
| Model and Architect Your MVP assignment (assignement (1).pdf) | Requires pain-point traceability through UML, architecture tradeoffs and a Kubernetes manifest. The modeling task itself does not require application code. |
| TRE-MVP (1).pdf and tracked docs/TRE-MVP.pdf | Identical SHA-256. Reviewed the scope, A1–A7 models, B1 ADR, B2 architecture, deployment model and contribution statement. Manushi led A5 domain classes and A6 dataset state machine. |
| Prototype Flow and Traceability | Confirms researcher screen IDs and TRE-01/09/10/12/13/14/19 links, including TRE-10 for S-08e and TRE-14 for S-12e. The document names Anu as PO for usability retesting before TRE-17 sign-off. Its usability section contains a planned date and placeholder tester wording, so this audit treats execution as unverified. |
| Persona worksheet, user group list and matrix | Kang's interview supports discoverability, useful dictionaries, clear provenance and in-TRE analysis. Kamau supplies data and local context. Okoro governs use and wants requester, purpose and benefit visible. Other groups inform design without expanding the three-persona MVP. |
| Business Model Canvas | Supports institutional attribution, discoverability and controlled access. Customer segments and revenue ideas are business context. |
| Repository docs and manifests | Reviewed the README and infrastructure README files, scope and contribution notes, A1–A7 sources and rendered diagrams, B1–B2 and Kubernetes design, plus static deployment and pipeline configuration. |

Phase 1 reconciliation reviewed the newly supplied Assignment 2 Charter and Sprint Plans (charter §5, Sprint 2 acceptance, and Sprint 3 plan pp. 14–16) and Frontend Design and Implementation Plan (discussion draft, 1 December 2026). The charter assigns Manushi Explore/chart UI, Playwright, acceptance testing and sprint-review QA. It commits TRE-12, TRE-13a (bar and line), TRE-14 and TRE-19 in Sprint 3 alongside TRE-08 and TRE-18. TRE-13b covers scatter and pie as stretch or deferred work. The frontend plan assigns Anu prototype and shared UX ownership, identifies project/request screens as shared, and proposes Manushi's governed-download integration. Adeoluwa owns access/process APIs and audit models. Jibek owns storage, CI/CD and staging. The authorized researcher implementation keeps supporting screens lightweight for shared ownership.

The Reflection Report, supplementary lecture decks and the referenced `assignment-2/prototype/index.html` were unavailable. The tracked models and prototype PDF remain the evidence for use-case and screen numbering. The charter associates TRE-19 with S-10e and references coordinator validation in its DoD. The researcher prototype explicitly maps S-08e to TRE-10 and S-12e to TRE-14.

## Fetched branches

Compared tip trees with HEAD using read-only Git commands. Local main and origin/main match HEAD. origin/HEAD points to origin/main.

| Ref | Tip | Contents or difference from audited baseline |
|---|---|---|
| origin/main | d56cd6a | Same tree |
| origin/Anu | d56cd6a | Same tree |
| origin/Anu9174-patch-1 | 946e29a | Adds five CSVs, a dataset README and an offline generator |
| origin/docs-part6 | 87a51f0 | Same tree as baseline at a different commit |
| origin/docs/aws-accounts-and-oidc | e842a6a | Earlier README, evidence, Hello World and app deployment workflow state |
| origin/infrastructure | 67948e8 | Infrastructure, AWS OIDC and deployment changes relative to baseline |
| origin/jibek | a702560 | Same tree as origin/infrastructure |
| origin/part5-deploy | dd3ce22 | Earlier delivery documentation, evidence and static greeting |

The root HTML is a greeting. The Hello World directory has static HTML/CSS and two smoke tests, and the Nginx Dockerfile serves that directory with a build SHA. Local Compose runs only the static web image. No functional TRE frontend, backend application, application API specification, package manifest or referenced clickable prototype was found in the inspected trees.

## Architecture and delivery

B1 specifies one modular monolith with intake, process, dictionary/prepare, project access and analysis modules. B2 places PostgreSQL and S3-compatible storage behind the application boundary. OIDC is the planned end-user identity mechanism, and notifications are asynchronous. A3–A7 require approved researcher/project/dataset access plus `AnalysisReady` for exploration and reject identifier columns. Charts use the current AnalysisView. Governed download checks approval and generates an audit record on the backend.

The Kubernetes manifest specifies a modeled deployment, service, autoscaling and network policy. The course dev deployment uses EC2, ECR and an Nginx static image, with PostgreSQL and MinIO provisioned in EC2 bootstrap Compose. GitHub Actions uses AWS OIDC for deployment identity. `main` runs Hello World checks and deploys via ECR/SSM. `infrastructure` drives Terraform planning and apply. QA/prod directories document separate accounts without app deployments. These files establish intended delivery behavior. Running services and integration were not verified.

## Synthetic schema

Read the dataset README, CSV headers, dictionary flags and relevant generator assignments from the fetched ref. Analysis has 24 columns and the README lists 240 synthetic rows. The 26-field dictionary describes the raw schema. The malformed file contains only `patient_id` and `age`, omitting required `visit_date`. The local-term schema is `term,definition`.

| Field | Observed type or encoding |
|---|---|
| age | Dictionary integer |
| sex | Dictionary category, F/M |
| visit_date | Dictionary date, ISO in the analysis file |
| cd4_count | Dictionary integer, with missingness handling to agree in the API |
| vl_suppressed | Derived Yes/No/blank, may map to nullable boolean |
| phq9_total | Derived integer or blank |
| phq9_severity | Derived categorical label or blank |

Dictionary flags exclude `ccc_number`, `participant_name`, `phone_number`, `village` and `date_of_birth`, all absent from the analysis header. The analysis header retains `patient_id`, which the dictionary marks false and describes as a join pseudonym. Omit it from initial UI fixtures and ask backend owners to explicitly confirm its permissible visibility and a safe row identity strategy. Derived fields lack dictionary entries, so obtain their typed analysis metadata from the API. The audit copied no patient rows into project files.

## Phase outcome

React, TypeScript and Vite fit a local frontend in `frontend/` and can later provide static assets for the monolith. Release integration requires a separate decision with the deployment owner. All four reference screenshots were inspected. The existing static Hello World Node and Python smoke scripts and the Phase 0 document checks passed. Phase 1 authorization approved this architecture and local development. See [implementation status](IMPLEMENTATION_STATUS.md) for current frontend and QA evidence.
