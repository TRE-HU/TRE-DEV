# Assignment 3 Sprint Test Plan compliance

December 8, 2026 · `qa-preparation` · application revision `9aeb9b195633f94b1e97995aeb8949a6916c4b24`

**Decision.** The original assignment exit criteria are not fully satisfied. Conditional local QA acceptance for submission remains in effect. Formal deployed TRE-QA and production acceptance remain pending. The November 4 plan governs what counts as assignment evidence. [Original plan](TRE_Team_TestPlan.pdf) · [Execution matrix](ORIGINAL_TEST_PLAN_EXECUTION_MATRIX.md)

## Original case completion

Counts are per original case. Partial and Blocked cases remain unmet. The three conditional RT-04 IDs are outside the denominator. The six white-box cases with explicit PostgreSQL or MinIO requirements have local equivalents and remain partial. Black-box passes below describe the asserted local behavior. Full staging execution is a separate exit gate.

The four final-delivery tests strengthen local coverage. They do not change any of the 71 original case statuses. The matrix, defect register and sign-off reference the same three failed case IDs and the same deployment-dependent limitations. [Final delivery evidence](evidence/ASSIGNMENT3_EXECUTION.md#final-delivery-rerun) · [Defect register](DEFECT_REGISTER.md) · [Sign-off](QA_SIGN_OFF.md)

| Sprint | Planned | Passed | Failed | Partial | Not Tested | Blocked | Approved N/A |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sprint 1 | 21 | 15 | 0 | 5 | 0 | 1 | 0 |
| Sprint 2 | 25 | 17 | 3 | 3 | 0 | 2 | 0 |
| Sprint 3 | 25 | 20 | 0 | 3 | 0 | 2 | 0 |
| Total | 71 | **52** | **3** | **11** | **0** | **5** | **0** |

| Original group | Planned | Passed | Failed | Partial | Not Tested | Blocked |
|---|---:|---:|---:|---:|---:|---:|
| Unit | 24 | 23 | 1 | 0 | 0 | 0 |
| White-box integration | 6 | 0 | 0 | 6 | 0 | 0 |
| Black-box integration | 17 | 16 | 1 | 0 | 0 | 0 |
| Regression | 9 | 9 | 0 | 0 | 0 | 0 |
| Security | 12 | 4 | 1 | 5 | 0 | 2 |
| Manual penetration | 3 | 0 | 0 | 0 | 0 | 3 |

### Exact unmet cases

- **Failed:** S2-UT-06, S2-IT-05 and S2-SEC-03.
- **Partial:** S1-IT-01, S1-IT-02, S1-SEC-01, S1-SEC-02, S1-SEC-03, S2-IT-01, S2-IT-02, S2-SEC-01, S3-IT-01, S3-IT-02 and S3-SEC-04.
- **Blocked:** S1-PT-01, S2-SEC-04, S2-PT-01, S3-SEC-03 and S3-PT-01.

## Original §1.3 entry criteria

| Original criterion | Status and evidence | Missing work | Proposed owner |
|---|---|---|---|
| Stories meet Definition of Ready | Unverified. Submitted plan maps stories and acceptance scenarios. | Obtain approved backlog readiness per sprint. | Scrum Master / PO |
| Use-case/story IDs and acceptance criteria frozen for the sprint | Partial. Original PDF supplies the fixed IDs. A2 records a later Prepare order and actor change. | Confirm the sprint baselines and disposition of revised UC-5 acceptance. | Scrum Master / PO |
| Branch builds locally | Passed locally. Current-revision production build, bundle guard and backend suite evidence are recorded. | Attach build evidence to the release record. | Frontend / QA |
| Synthetic fixtures and coordinator, researcher and custodian accounts exist | Passed locally. Seeded synthetic personas and isolated test fixtures exercised. | Confirm staging-only identities and fixtures for deployed work. | QA / DevOps |
| Previous Done increment available on staging | Blocked. Team-owned QA staging baseline unavailable. | Provide approved previous baseline and deployment record for each increment. | DevOps |
| No open Sev-1/Critical blocker without PO waiver | Unverified. Local register is available. | Reconcile team severity backlog and any PO waiver. | PO / QA |

## Original §1.3 exit criteria

| Original criterion | Status and evidence | Missing work | Proposed owner |
|---|---|---|---|
| Every planned case for the sprint executed | Failed as a completion gate. 52 passed, 3 failed, 11 partial and 5 blocked. S2-SEC-02 passed in the local closeout. | Complete the exact matrix gaps and retain per-case evidence. | QA / case owners |
| All main-flow black-box tests pass | Failed. UC-5 S2-IT-05 differs on required translation and preparation order. Other main flows have local functional evidence. | Resolve translation and readiness acceptance, then run staging black-box acceptance. | Dataset backend / PO / QA |
| Every submitted alternative/exception flow has a passing mapped test or documented blocked defect | Partial. Local checks cover shape, invalid auth, no approval and readiness, identifiers, unsupported chart and grant denials. The original translation exception remains failed. | Obtain PO disposition and attach required environment evidence. | QA / Dataset backend |
| Required audit rows verified | Failed. Normal upload, process, Explore, request/review, export and download evidence exists. S2-SEC-03 lacks the rejected-review audit required by the plan. | Add or obtain approved change to the requirement for denied review audit, then verify actor, target, outcome and time. | Governance backend / QA |
| At least 85% branch coverage on changed application modules | Failed. Some changed modules remain below 85%. See the module-level report and scope. | Improve missing outcomes in covered modules and establish per-sprint baseline evidence. | Backend / QA |
| 100% branch coverage on critical authorization, WORM, identifier, state and download decisions | Failed. Four groups reached 100% over the measured anchors. Authorization reached 31/32. The only unmet outcome is the false revocation branch after validation, where the current contract supplies no fourth decision. | Retain the shortfall in the assignment result and route the unreachable arm to backend review. PostgreSQL lifecycle evidence remains a separate deployed condition. | Backend / QA |
| Accumulated regression suite green on merge | Partial. All nine specified regression cases passed locally, including simulated post-commit response loss. The exact-revision TRE-DEV merge workflow ran its existing backend suite successfully. | Run the expanded regression assertions in CI and obtain section 3 staging/nightly evidence for the accumulated suite. | QA / DevOps |
| No open Critical/High security defect | Unverified. Proposed triage and local scan findings require team review. | Confirm severity, remediation or formal disposition in the team register. | PO / Security / QA |
| Sprint security tests pass in CI | Partial. Exact-revision CI functional jobs passed. There were zero retained artifacts. Prescribed security gates were not demonstrated. | Run the required CI scans, enforce configured thresholds and retain artifacts. | DevOps / Security |
| Penetration findings have fix and follow-up regression or accepted-risk note | Blocked. All three manual cases await team staging and approved time window. | Run authorized staging checks and apply the conditional RT-04 rule to fixed findings. | QA / Security / PO |
| Staging smoke demo accepted by PO | Blocked. Local strict-CSRF browser smoke passed. | Demonstrate the promoted staging revision and retain PO acceptance. | PO / Frontend / DevOps |

## Priorities and ownership

1. **Satisfied locally.** Intake, shape and audit boundaries, golden-path processing, scoped governance decisions, Explore, all four backend chart types and authorized release behavior have cited evidence. All nine original regression cases passed locally on the integrated revision. Earlier frontend browser/visual suite results remain historical.
2. **Local gaps and limitations.** Resolve the required-translation and denied-review audit defects. Decide the administrator exceptions against S1-SEC-02 and S2-SEC-01. S1-SEC-03 has sanitization and safe error evidence. Its required SAST and browser rendering evidence remain open. Broader modules still have missing branch outcomes. [Security tooling](SECURITY_TOOLING_RESULTS.md) · [Critical branches](BRANCH_COVERAGE_VERIFICATION.md)
3. **Deployment-dependent work.** Real PostgreSQL and MinIO paths, prior Done staging increment, staging TLS/OIDC and network checks, ZAP baseline, the three manual cases, nightly accumulated regression, audit retention and staging smoke. [Staging checklist](STAGING_PENETRATION_CHECKLIST.md)
4. **Team decisions.** PO confirms the original translation rule, recorded actor/order change, admin role exceptions, severity/waivers and staging acceptance. DevOps provides protected CI run and artifact evidence, the staging scope and the agreed window. Backend owns readiness/audit fixes and QA verifies the original outcomes.
5. **Assignment release blockers.** Open original behavior mismatches, coverage gates, CI security evidence, untriaged backend dependency findings and unavailable deployment acceptance block an assignment-complete or formal deployed sign-off. [Defects and proposed disposition](DEFECT_REGISTER.md)
