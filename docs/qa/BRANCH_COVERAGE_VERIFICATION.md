# Assignment 3 branch coverage verification

December 8, 2026 · `9aeb9b1` branch audit · `e6eb1b1` regression measurement

**The original coverage exit gates remain unmet.** Overall branch coverage reached **86.85%** on `e6eb1b1`. The plan also requires at least 85% on changed modules individually and 100% on critical decisions. Coverage.py reports arcs separately from combined statement and branch coverage. [Original plan §1.3 and §6](TRE_Team_TestPlan.pdf) · [Archived arc evidence](evidence/ASSIGNMENT3_BRANCH_ARCS.json) · [Targeted retest evidence](evidence/ASSIGNMENT3_EXECUTION.md#ade-fix-retest)

| Run | Branch opportunities | Covered branches | Missing branches | Branch only | Combined |
|---|---:|---:|---:|---:|---:|
| 55-test baseline | 1,108 | 880 | 228 | **79.42%** | 90.51% |
| 62-test assignment audit | 1,108 | 887 | 221 | **80.05%** | 90.79% |
| 82-test local closeout | 1,108 | 950 | 158 | **85.74%** | 93.85% |
| 86-test final delivery at `9aeb9b1` | 1,108 | 961 | 147 | **86.73%** | 94.23% |
| 92-test regression at `e6eb1b1` | 1,118 | 971 | 147 | **86.85%** | 94.27% |

The prior closeout added 63 measured arcs. The four delivery tests added **11 more**, including the dataset-disappearance guard. The configured threshold, omissions and denominators stayed in effect.

## Updated revision coverage

The three application modules changed since the prior QA delivery meet the individual 85% branch threshold. `airlock.py` reached **60/64 (93.75%)**, `analysis.py` reached **111/128 (86.72%)**, and `governance.py` reached **83/92 (90.22%)**. The original integrated-scope shortfall in `core/exceptions.py` remains **2/4 (50.00%)**. The broader scope still contains `core/security.py` **37/58 (63.79%)**, `services/notifications.py` **5/6 (83.33%)**, and `services/seed.py` **6/14 (42.86%)**.

The regression result confirms the two previously reviewed critical outcomes at the updated revision. The equivalent governance false revocation fallback is now `486 → 490` and remains uncovered. The validator still returns one of Approved, Denied and Revoked or raises, leaving no supported decision to take the false arm. The dataset-disappearance guard `analysis.py:260 → 261` remains covered by the existing interleaved SQLite regression. The historical critical group totals below describe the original anchor inventory. The regression did not extend that inventory to the newly merged guards. [Governance decision](../../backend/app/services/governance.py#L486) · [Analysis guard](../../backend/app/services/analysis.py#L260) · [Targeted retest evidence](evidence/ASSIGNMENT3_EXECUTION.md#ade-fix-retest)

## Changed application modules at `9aeb9b1`

PR #16 scope uses `HEAD^1..HEAD` and contains `processing.py`. The integrated change scope uses `e396b28^1..HEAD`. The broader backend delivery scope uses `d56cd6a..HEAD`. Git history did not establish a separately tested delivery revision for each sprint. Modules with zero branch opportunities are listed in the JSON. The existing configuration omits `app/__init__.py` and `app/core/database.py`, so neither has a verified branch percentage. [Coverage configuration](../../backend/pyproject.toml)

| Module | Scope | Prior assignment audit | Final delivery | 85% branch gate |
|---|---|---:|---:|---|
| `app/api/deps.py` | Backend delivery | 6/6 (100.00%) | 6/6 (100.00%) | Meets |
| `app/api/v1/access_requests.py` | Integrated changes | 9/10 (90.00%) | 9/10 (90.00%) | Meets |
| `app/api/v1/accounts.py` | Integrated changes | 2/4 (50.00%) | 4/4 (100.00%) | Meets |
| `app/api/v1/auth.py` | Integrated changes | 31/42 (73.81%) | 36/42 (85.71%) | Meets |
| `app/api/v1/datasets.py` | Integrated changes | 27/30 (90.00%) | 27/30 (90.00%) | Meets |
| `app/core/config.py` | Integrated changes | 1/2 (50.00%) | 2/2 (100.00%) | Meets |
| `app/core/exceptions.py` | Integrated changes | 2/4 (50.00%) | 2/4 (50.00%) | Below |
| `app/core/rate_limit.py` | Integrated changes | 5/10 (50.00%) | 9/10 (90.00%) | Meets |
| `app/core/security.py` | Backend delivery | 37/58 (63.79%) | 37/58 (63.79%) | Below |
| `app/main.py` | Integrated changes | 45/48 (93.75%) | 45/48 (93.75%) | Meets |
| `app/services/accounts.py` | Backend delivery | 84/98 (85.71%) | 86/98 (87.76%) | Meets |
| `app/services/airlock.py` | Integrated changes | 47/64 (73.44%) | 60/64 (93.75%) | Meets |
| `app/services/analysis.py` | Integrated changes | 109/128 (85.16%) | 111/128 (86.72%) | Meets |
| `app/services/audit.py` | Integrated changes | 71/84 (84.52%) | 72/84 (85.71%) | Meets |
| `app/services/governance.py` | Integrated changes | 57/82 (69.51%) | 73/82 (89.02%) | Meets |
| `app/services/intake.py` | Integrated changes | 158/196 (80.61%) | 171/196 (87.24%) | Meets |
| `app/services/notifications.py` | Backend delivery | 5/6 (83.33%) | 5/6 (83.33%) | Below |
| `app/services/processing.py` | PR #16 | 134/154 (87.01%) | 140/154 (90.91%) | Meets |
| `app/services/seed.py` | Backend delivery | 6/14 (42.86%) | 6/14 (42.86%) | Below |
| `app/services/storage.py` | Integrated changes | 29/44 (65.91%) | 38/44 (86.36%) | Meets |
| `app/services/translation.py` | Integrated changes | 22/24 (91.67%) | 22/24 (91.67%) | Meets |

Four integrated-scope modules were below 85% at the 82-test closeout. The delivery tests verify OIDC-mode suppression of development login and verification-token headers, rejected browser login with an audit record, and address selection from a forwarded list. `api/v1/accounts.py`, `api/v1/auth.py` and `core/rate_limit.py` now meet the threshold. `core/exceptions.py` remains at **2/4 (50.00%)**. Its unmet arcs are `19 → 20` for a caller-supplied error code and `21 → 22` for a caller-supplied status. The application raises concrete exception subclasses with their established codes and statuses. No production callers of those two generic overrides were found, so the delivery does not add an artificial endpoint or synthetic exception solely to raise the figure. The broader backend scope also has shortfalls in core identity verification, notifications and seeding. Every remaining arc is listed in `files.*.missing_branches` in the JSON.

## Critical decisions at `9aeb9b1`

| Group | Prior assignment audit | Final delivery | Added since assignment audit |
|---|---:|---:|---:|
| [Role and approval authorization](#role-and-approval-authorization) | 26/32 | 31/32 (96.88%) | 5 |
| [Soft-WORM overwrite prevention](#soft-worm-overwrite-prevention) | 15/18 | 18/18 (100.00%) | 3 |
| [Identifier handling](#identifier-handling) | 25/28 | 28/28 (100.00%) | 3 |
| [Dataset state gates](#dataset-state-gates) | 26/32 | 32/32 (100.00%) | 6 |
| [Download authorization](#download-authorization) | 17/24 | 24/24 (100.00%) | 7 |

Four groups have complete **measured local** arcs for the listed anchors. Authorization remains at 31/32, so the original 100% critical gate remains unmet. Deployment and provider behavior require separate evidence. [Execution matrix](ORIGINAL_TEST_PLAN_EXECUTION_MATRIX.md)

### Delivery review of the two closeout gaps

- **Unmet** `governance.py:391 → 395`. The real validator returns Approved, Denied or Revoked, or raises before this point. Approved and Denied take the preceding arm, leaving only Revoked at line 391. Reaching the false arm would require replacing that validated decision with an unsupported value. The arc remains in the denominator.
- **Covered** `analysis.py:260 → 261`. The test keeps the real approval query and commits deletion of the synthetic dataset in a second SQLite transaction between the approval and Dataset reads. Foreign keys are enabled for the deletion, and the approved request is actually cascaded. The client receives 404 with no storage read, persisted view or Explore audit event. Both stored objects remain in place. This demonstrates a defensive stale-read outcome under interleaved transactions in the local fixture. The application has no dataset-delete route, and PostgreSQL staging behavior still requires its own evidence. [Focused test](../../backend/tests/test_assignment3_critical_paths.py)

The source links below cover the existing assignment decision anchors. Each arc is a source line and a destination line. The JSON records both covered outcomes for each predicate in addition to the remaining misses.

### Role and approval authorization

| Source decision | Condition | Newly covered arcs | Remaining arcs |
|---|---|---|---|
| [`require_roles:201`](../../backend/app/core/security.py#L201) | `if principal.role not in allowed:` | — | — |
| [`assert_coordinator_owner:463`](../../backend/app/services/intake.py#L463) | `if principal.role == UserRole.COORDINATOR and ds.uploaded_by != principal.user_id:` | — | — |
| [`assert_project_member:131`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/governance.py#L131) | `if project is None:` | 131 → 132 | — |
| [`assert_project_member:133`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/governance.py#L133) | `if principal.role == UserRole.ADMIN:` | 133 → 134 | — |
| [`assert_project_member:135`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/governance.py#L135) | `if allow_custodian_read and principal.role == UserRole.CUSTODIAN:` | 135 → 136 | — |
| [`assert_project_member:139`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/governance.py#L139) | `if member is None:` | — | — |
| [`assert_project_member:141`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/governance.py#L141) | `if disallow_contributor and member.workspace_role == WorkspaceRole.CONTRIBUTOR.value:` | — | — |
| [`review_access_request:375`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/governance.py#L375) | `if req is None:` | 375 → 376 | — |
| [`review_access_request:388`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/governance.py#L388) | `if new_status in {AccessRequestStatus.APPROVED, AccessRequestStatus.DENIED}:` | — | — |
| [`review_access_request:389`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/governance.py#L389) | `if req.status not in {AccessRequestStatus.SUBMITTED.value, AccessRequestStatus.IN_REVIEW.value}:` | — | — |
| [`review_access_request:391`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/governance.py#L391) | `elif new_status == AccessRequestStatus.REVOKED:` | — | 391 → 395 |
| [`review_access_request:392`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/governance.py#L392) | `if req.status != AccessRequestStatus.APPROVED.value:` | 392 → 393 | — |
| [`process_and_deidentify:273`](../../backend/app/services/processing.py#L273) | `if principal.role == UserRole.COORDINATOR and ds.uploaded_by != principal.user_id:` | — | — |
| [`prepare_analysis_dataset:455`](../../backend/app/services/processing.py#L455) | `if principal.role == UserRole.COORDINATOR and ds.uploaded_by != principal.user_id:` | — | — |
| [`_authorize_and_load_analysis_dataset:255`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/analysis.py#L255) | `if approved is None:` | — | — |
| [`create_chart:493`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/analysis.py#L493) | `if view is None or view.project_id != project_id:` | — | — |

### Soft-WORM overwrite prevention

| Source decision | Condition | Newly covered arcs | Remaining arcs |
|---|---|---|---|
| [`put_new:55`](../../backend/app/services/storage.py#L55) | `if key in self._objects:` | — | — |
| [`put_new:106`](../../backend/app/services/storage.py#L106) | `if target.exists():` | 106 → 107, 106 → 109 | — |
| [`put_new:186`](../../backend/app/services/storage.py#L186) | `if self.exists(key):` | — | — |
| [`put_new:199`](../../backend/app/services/storage.py#L199) | `if code in {"PreconditionFailed", "412"}:` | 199 → 203 | — |
| [`upload_dataset:334`](../../backend/app/services/intake.py#L334) | `if clean_idem:` | — | — |
| [`upload_dataset:336`](../../backend/app/services/intake.py#L336) | `if existing_idem is not None:` | — | — |
| [`upload_dataset:337`](../../backend/app/services/intake.py#L337) | `if existing_idem.uploaded_by != principal.user_id and principal.role != UserRole.ADMIN:` | — | — |
| [`upload_dataset:345`](../../backend/app/services/intake.py#L345) | `if object_id and object_id.strip():` | — | — |
| [`upload_dataset:353`](../../backend/app/services/intake.py#L353) | `if db.scalar(select(Dataset).where(Dataset.origin_object_id == target_object_id)) is not None:` | — | — |

### Identifier handling

| Source decision | Condition | Newly covered arcs | Remaining arcs |
|---|---|---|---|
| [`validate_identifier_mode:104`](../../backend/app/services/processing.py#L104) | `if norm not in SUPPORTED_IDENTIFIER_MODES:` | — | — |
| [`transform_column_values:122`](../../backend/app/services/processing.py#L122) | `if not is_identifier:` | — | — |
| [`deidentify_csv_bytes:173`](../../backend/app/services/processing.py#L173) | `if col in identifier_cols:` | — | — |
| [`process_and_deidentify:346`](../../backend/app/services/processing.py#L346) | `if fdef.is_identifier or not vals:` | 346 → 347 | — |
| [`validate_unmark_reason:478`](../../backend/app/services/intake.py#L478) | `if len(clean) < MIN_UNMARK_REASON_LENGTH:` | — | — |
| [`require_reprocess_after_identifier_change:497`](../../backend/app/services/intake.py#L497) | `if not changed_fields or ds.status != DatasetStatus.ANALYSIS_READY.value:` | — | — |
| [`update_field_definition:752`](../../backend/app/services/intake.py#L752) | `if identifier_changed:` | — | — |
| [`update_field_definition:754`](../../backend/app/services/intake.py#L754) | `if not is_identifier:` | — | — |
| [`update_field_definition:759`](../../backend/app/services/intake.py#L759) | `if is_identifier is not None:` | — | — |
| [`update_field_definition:761`](../../backend/app/services/intake.py#L761) | `if is_identifier:` | — | — |
| [`update_field_definition:783`](../../backend/app/services/intake.py#L783) | `if field_def.is_identifier and cohort_filter_enabled:` | 783 → 784 | — |
| [`update_field_definition:796`](../../backend/app/services/intake.py#L796) | `if identifier_changed:` | — | — |
| [`create_and_preview_view:330`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/analysis.py#L330) | `if fdef is not None and fdef.is_identifier:` | — | — |
| [`create_and_preview_view:342`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/analysis.py#L342) | `if fdef is not None and (fdef.is_identifier or not fdef.cohort_filter_enabled):` | 342 → 343 | — |

### Dataset state gates

| Source decision | Condition | Newly covered arcs | Remaining arcs |
|---|---|---|---|
| [`process_and_deidentify:271`](../../backend/app/services/processing.py#L271) | `if ds is None:` | — | — |
| [`process_and_deidentify:275`](../../backend/app/services/processing.py#L275) | `if ds.status not in {DatasetStatus.CHECKED.value, DatasetStatus.ANALYSIS_READY.value}:` | — | — |
| [`process_and_deidentify:286`](../../backend/app/services/processing.py#L286) | `if unresolved_terms:` | — | — |
| [`process_and_deidentify:292`](../../backend/app/services/processing.py#L292) | `if not ds.is_prepared:` | — | — |
| [`process_and_deidentify:307`](../../backend/app/services/processing.py#L307) | `if force_blocking_error:` | — | — |
| [`process_and_deidentify:312`](../../backend/app/services/processing.py#L312) | `if compute_sha256(raw_bytes) != ds.origin_sha256:` | 312 → 313 | — |
| [`process_and_deidentify:410`](../../backend/app/services/processing.py#L410) | `if restored:` | — | — |
| [`process_and_deidentify:435`](../../backend/app/services/processing.py#L435) | `if isinstance(exc, DomainValidationError):` | — | — |
| [`prepare_analysis_dataset:453`](../../backend/app/services/processing.py#L453) | `if ds is None:` | — | — |
| [`prepare_analysis_dataset:457`](../../backend/app/services/processing.py#L457) | `if ds.status not in {DatasetStatus.CHECKED.value, DatasetStatus.ANALYSIS_READY.value}:` | — | — |
| [`prepare_analysis_dataset:468`](../../backend/app/services/processing.py#L468) | `if unresolved_terms:` | — | — |
| [`prepare_analysis_dataset:474`](../../backend/app/services/processing.py#L474) | `if not fields:` | 474 → 475 | — |
| [`prepare_analysis_dataset:486`](../../backend/app/services/processing.py#L486) | `if ds.analysis_object_id and self.storage.exists(ds.analysis_object_id):` | 486 → 487 | — |
| [`prepare_analysis_dataset:491`](../../backend/app/services/processing.py#L491) | `if missing_in_dict:` | 491 → 492, 491 → 494 | — |
| [`_authorize_and_load_analysis_dataset:260`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/analysis.py#L260) | `if ds is None:` | 260 → 261 | — |
| [`_authorize_and_load_analysis_dataset:262`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/analysis.py#L262) | `if ds.status != DatasetStatus.ANALYSIS_READY.value or not ds.analysis_object_id:` | — | — |

### Download authorization

| Source decision | Condition | Newly covered arcs | Remaining arcs |
|---|---|---|---|
| [`check_download_gate:51`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L51) | `if access_request is None:` | — | — |
| [`download_gated_analysis_dataset:86`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L86) | `if ds is None:` | 86 → 87 | — |
| [`download_gated_analysis_dataset:90`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L90) | `if not check_download_gate(approved_req):` | — | — |
| [`download_gated_analysis_dataset:107`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L107) | `if ds.status != DatasetStatus.ANALYSIS_READY.value or not ds.analysis_object_id:` | — | — |
| [`download_gated_analysis_dataset:110`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L110) | `if 0 < ds.row_count < ds.min_cohort_size:` | — | — |
| [`download_gated_analysis_dataset:130`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L130) | `if ds.analysis_sha256 and actual_sha != ds.analysis_sha256:` | 130 → 131 | — |
| [`request_outbound_export:185`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L185) | `if approved_req is None:` | 185 → 186 | — |
| [`request_outbound_export:189`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L189) | `if ds is None or ds.status != DatasetStatus.ANALYSIS_READY.value:` | 189 → 190 | — |
| [`request_outbound_export:194`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L194) | `if view is None or view.project_id != project_id or view.dataset_id != dataset_id:` | 194 → 195 | — |
| [`download_outbound_export:315`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L315) | `if export_req is None:` | 315 → 316 | — |
| [`download_outbound_export:324`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L324) | `if export_req.status != OutboundAirlockStatus.APPROVED.value or underlying_dar is None:` | — | — |
| [`download_outbound_export:339`](https://github.com/TRE-HU/TRE-DEV/blob/9aeb9b195633f94b1e97995aeb8949a6916c4b24/backend/app/services/airlock.py#L339) | `if ds is None or ds.status != DatasetStatus.ANALYSIS_READY.value or not ds.analysis_object_id:` | 339 → 340 | — |
