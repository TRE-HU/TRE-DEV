# Assignment 3 Sprint Test Plan compliance

December 8, 2026 · isolated TRE-DEV/main retest at `e6eb1b183c8422a96e6ead0c12876a31904c4b8c`

**Decision.** The original assignment exit criteria are not fully satisfied. Conditional local QA acceptance for submission remains in effect. Formal deployed TRE-QA and production acceptance remain pending. The November 4 plan governs what counts as assignment evidence. [Original plan](TRE_Team_TestPlan.pdf) · [Execution matrix](ORIGINAL_TEST_PLAN_EXECUTION_MATRIX.md)

## Original case completion

Counts are per original case. Partial and Blocked cases remain unmet. The three conditional RT-04 IDs are outside the denominator. The six white-box cases with explicit PostgreSQL or MinIO requirements have local equivalents and remain partial. Black-box passes below describe the asserted local behavior. Full staging execution is a separate exit gate.

The `9aeb9b1` delivery record had 52 Passed, 3 Failed, 11 Partial and 5 Blocked. The `e6eb1b1` retest moved S2-SEC-03 to Passed. S2-UT-06 and S2-IT-05 still fail. The combined suite passed 92 tests at 94.27% combined and 86.85% branch coverage. [Targeted retest evidence](evidence/ASSIGNMENT3_EXECUTION.md#ade-fix-retest) · [Defect register](DEFECT_REGISTER.md) · [Sign-off](QA_SIGN_OFF.md)

| Sprint | Planned | Passed | Failed | Partial | Not Tested | Blocked | Approved N/A |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sprint 1 | 21 | 15 | 0 | 5 | 0 | 1 | 0 |
| Sprint 2 | 25 | 18 | 2 | 3 | 0 | 2 | 0 |
| Sprint 3 | 25 | 20 | 0 | 3 | 0 | 2 | 0 |
| Total | 71 | **53** | **2** | **11** | **0** | **5** | **0** |

| Original group | Planned | Passed | Failed | Partial | Not Tested | Blocked |
|---|---:|---:|---:|---:|---:|---:|
| Unit | 24 | 23 | 1 | 0 | 0 | 0 |
| White-box integration | 6 | 0 | 0 | 6 | 0 | 0 |
| Black-box integration | 17 | 16 | 1 | 0 | 0 | 0 |
| Regression | 9 | 9 | 0 | 0 | 0 | 0 |
| Security | 12 | 5 | 0 | 5 | 0 | 2 |
| Manual penetration | 3 | 0 | 0 | 0 | 0 | 3 |

### Exact unmet cases

- **Failed:** S2-UT-06 and S2-IT-05.
- **Partial:** S1-IT-01, S1-IT-02, S1-SEC-01, S1-SEC-02, S1-SEC-03, S2-IT-01, S2-IT-02, S2-SEC-01, S3-IT-01, S3-IT-02 and S3-SEC-04.
- **Blocked:** S1-PT-01, S2-SEC-04, S2-PT-01, S3-SEC-03 and S3-PT-01.

## Original §1.3 entry criteria

| Original criterion | Status and evidence | Missing work | Proposed owner |
|---|---|---|---|
| Stories meet Definition of Ready | Unverified. Submitted plan maps stories and acceptance scenarios. | Obtain approved backlog readiness per sprint. | Scrum Master / PO |
| Use-case/story IDs and acceptance criteria frozen for the sprint | Partial. Original PDF supplies the fixed IDs. A2 records a later Prepare order and actor change. | Confirm the sprint baselines and disposition of revised UC-5 acceptance. | Scrum Master / PO |
| Branch builds locally | Passed locally. The `e6eb1b1` production build and combined backend suite passed. The earlier bundle guard result is archived. | Attach build evidence to the release record. | Frontend / QA |
| Synthetic fixtures and coordinator, researcher and custodian accounts exist | Passed locally. Seeded synthetic personas and isolated test fixtures exercised. | Confirm staging-only identities and fixtures for deployed work. | QA / DevOps |
| Previous Done increment available on staging | Blocked. Team-owned QA staging baseline unavailable. | Provide approved previous baseline and deployment record for each increment. | DevOps |
| No open Sev-1/Critical blocker without PO waiver | Unverified. Local register is available. | Reconcile team severity backlog and any PO waiver. | PO / QA |

## Original §1.3 exit criteria

| Original criterion | Status and evidence | Missing work | Proposed owner |
|---|---|---|---|
| Every planned case for the sprint executed | Failed as a completion gate. 53 passed, 2 failed, 11 partial and 5 blocked. S2-SEC-03 passed on retest. | Complete the exact matrix gaps and retain per-case evidence. | QA / case owners |
| All main-flow black-box tests pass | Failed. UC-5 S2-IT-05 differs on required translation and preparation order. Other main flows have local functional evidence. | Resolve translation and readiness acceptance, then run staging black-box acceptance. | Dataset backend / PO / QA |
| Every submitted alternative/exception flow has a passing mapped test or documented blocked defect | Partial. Local checks cover shape, invalid auth, no approval and readiness, identifiers, unsupported chart and grant denials. The original translation exception remains failed. | Obtain PO disposition and attach required environment evidence. | QA / Dataset backend |
| Required audit rows verified | Passed for local audit assertions. S2-SEC-03 now verifies a persisted rejected-review event with actor, target, action, outcome and time alongside normal submission and decision evidence. | Verify deployed log integrity, retention and alerting. | Governance backend / QA |
| At least 85% branch coverage on changed application modules | Failed. Some changed modules remain below 85%. See the module-level report and scope. | Improve missing outcomes in covered modules and establish per-sprint baseline evidence. | Backend / QA |
| 100% branch coverage on critical authorization, WORM, identifier, state and download decisions | Failed. The original anchor audit found one unmet authorization arc. The retest confirms that the equivalent governance revocation fallback (`486 → 490`) remains uncovered. | Retain the shortfall in the assignment result and route the unreachable arm to backend review. PostgreSQL lifecycle evidence remains a separate deployed condition. | Backend / QA |
| Accumulated regression suite green on merge | Partial. All nine specified regression cases passed locally, including simulated post-commit response loss. The prior TRE-DEV workflow passed its existing backend suite. The `e6eb1b1` combined rerun was local. | Run the expanded regression assertions in CI and obtain section 3 staging/nightly evidence for the accumulated suite. | QA / DevOps |
| No open Critical/High security defect | Unverified. Proposed triage and local scan findings require team review. | Confirm severity, remediation or formal disposition in the team register. | PO / Security / QA |
| Sprint security tests pass in CI | Partial. The archived `9aeb9b1` CI functional jobs passed with zero retained artifacts. Prescribed security gates were not demonstrated. | Run the required CI scans, enforce configured thresholds and retain artifacts. | DevOps / Security |
| Penetration findings have fix and follow-up regression or accepted-risk note | Blocked. All three manual cases await team staging and approved time window. | Run authorized staging checks and apply the conditional RT-04 rule to fixed findings. | QA / Security / PO |
| Staging smoke demo accepted by PO | Blocked. The earlier full local strict-CSRF smoke passed. The `e6eb1b1` browser check was limited to coordinator translation and Prepare. | Demonstrate the promoted staging revision and retain PO acceptance. | PO / Frontend / DevOps |

## Priorities and ownership

1. **Satisfied locally.** Intake, shape and audit boundaries, golden-path processing, scoped governance decisions, Explore, all four backend chart types and authorized release behavior have cited evidence. All nine original regression cases passed locally on the integrated revision. Earlier frontend browser/visual suite results remain historical.
2. **Local gaps and limitations.** Resolve the required field-translation gate and coordinator acceptance control. The denied-review audit passed locally on retest. Decide the administrator exceptions against S1-SEC-02 and S2-SEC-01. S1-SEC-03 has sanitization and safe error evidence. Its required SAST and browser rendering evidence remain open. Broader modules still have missing branch outcomes. [Security tooling](SECURITY_TOOLING_RESULTS.md) · [Critical branches](BRANCH_COVERAGE_VERIFICATION.md)
3. **Deployment-dependent work.** Real PostgreSQL and MinIO paths, prior Done staging increment, staging TLS/OIDC and network checks, ZAP baseline, the three manual cases, nightly accumulated regression, audit retention and staging smoke. [Staging checklist](STAGING_PENETRATION_CHECKLIST.md)
4. **Team decisions.** PO confirms the original translation rule, recorded actor/order change, admin role exceptions, severity/waivers and staging acceptance. DevOps provides protected CI run and artifact evidence, the staging scope and the agreed window. The proposed backend and frontend owners address translation readiness and the coordinator control. QA verifies the original outcomes.
5. **Assignment release blockers.** Open original behavior mismatches, coverage gates, CI security evidence, untriaged backend dependency findings and unavailable deployment acceptance block an assignment-complete or formal deployed sign-off. [Defects and proposed disposition](DEFECT_REGISTER.md)
