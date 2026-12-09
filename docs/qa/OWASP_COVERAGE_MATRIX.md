# OWASP coverage for local TRE QA

December 8, 2026 · `9aeb9b1` baseline · S2-SEC-03 retest at `e6eb1b1`

The backend hardening suite identifies OWASP Top 10:2025 as its baseline and also uses `API4` for resource limits. This report maps the exercised controls to that baseline. [Backend hardening tests](../../backend/tests/test_security_hardening.py) · [OWASP Top 10:2025](https://top10.owasp.org/2025/) · [OWASP API Security Top 10:2023](https://api-security.owasp.org/editions/2023/en/0x11-t10/)

## Original Assignment 3 §6.2 mapping

| Original category | Original case IDs |
|---|---|
| A01 Broken Access Control | S1-SEC-02; S2-SEC-01; S3-SEC-01 |
| A02 Security Misconfiguration | S3-SEC-03 |
| A03 Software Supply Chain Failures | S3-SEC-04 |
| A04 Cryptographic Failures | S2-SEC-04 |
| A05 Injection | S1-SEC-03 |
| A06 Insecure Design | S3-SEC-05 |
| A07 Authentication Failures | S1-SEC-01 |
| A08 Software or Data Integrity Failures | S2-SEC-02; S3-SEC-02 |
| A09 Security Logging and Alerting Failures | S2-SEC-03 |

The assignment evidence covers these exact 12 cases. The local closeout verified S2-SEC-02. On `e6eb1b1`, S2-SEC-03 passed its rejected-review audit assertions. A03 has partial evidence covering backend advisory findings and frontend lockfile scan and SBOM evidence. Its required CI gate remains unmet. The tables that follow preserve the earlier local baseline scope and classifications. A10 and API4 were supplemental to the original assignment inventory. [Original plan](TRE_Team_TestPlan.pdf) · [Current per-case security results](SECURITY_TOOLING_RESULTS.md#all-12-original-security-cases)

## Project security requirements

| Control and project trace | Status | Executed evidence |
|---|---|---|
| Authentication · TRE-01 / R01 · S1-IT-04, S1-SEC-01 | Passed locally | Missing, forged and expired credentials denied. Auth failure/logout audit and mocked OIDC callback and PKCE paths passed. Live institutional OIDC is blocked. [Sprint 1](../../backend/tests/test_sprint1_intake.py) · [Hardening](../../backend/tests/test_security_hardening.py) · [Handoff tests](../../backend/tests/test_handoff_alignment.py) |
| Role authorization · R02/R20/R21 · S1-SEC-02, S2-SEC-01, S3-PT-01 | Passed locally | Researcher upload and self-approval denied. Coordinator/admin Prepare role boundaries and researcher/custodian denial passed. [Sprint 1](../../backend/tests/test_sprint1_intake.py) · [Sprint 2](../../backend/tests/test_sprint2_governance.py) · [Prepare tests](../../backend/tests/test_prepare_gate.py) |
| Cross-researcher · UC-6/8–10 · R09/R15/R21 · S3-SEC-01/S3-PT-01 | Passed locally | Unrelated researcher denied DAR detail, project dictionary, Explore, chart, direct download and receipt access in the tested scopes. [DAR tests](../../backend/tests/test_dar_details.py) · [Sprint 3](../../backend/tests/test_sprint3_analysis_airlock.py) · [Handoff tests](../../backend/tests/test_handoff_alignment.py) |
| Cross-coordinator · UC-1/3/5 · R19/R21 | Passed locally | Non-owner denied detail, terms, Prepare, Process and governance mutations. Own-contribution listing was scoped. [Handoff tests](../../backend/tests/test_handoff_alignment.py) |
| Cookie and header CSRF · R01/R21 | Passed locally | Existing tests verify cross-origin cookie writes and mismatched token rejection and matching token acceptance. Under strict mode the probe verified missing cookie and missing header each return 403. Browser writes succeeded with strict mode on. [Handoff tests](../../backend/tests/test_handoff_alignment.py) · [Results](QA_TEST_RESULTS.md) |
| Explicit CORS · R21 | Passed locally | Allowed preflight and receipt/checksum response exposure passed. Probe denied unrelated origin (400 with no allow-origin header). Production startup rejected `*`. [Handoff tests](../../backend/tests/test_handoff_alignment.py) · [Hardening](../../backend/tests/test_security_hardening.py) |
| Rate limit and 429 · API4 / R21 | Passed locally | The dev-login limit test asserts HTTP 429 and `too_many_requests` after the configured limit. [Hardening](../../backend/tests/test_security_hardening.py) |
| Oversized upload and 413 · API4 / UC-1 · R19 | Passed locally | Oversized dictionary and local-terms imports return 413. A separate probe verified 413 on the primary dataset upload route. [Hardening](../../backend/tests/test_security_hardening.py) · [Probe results](QA_TEST_RESULTS.md) |
| Cross-coordinator `Idempotency-Key` · LB-01 / S1-RT-03 / UC-1 | Runtime passed, documentation incomplete | Same coordinator replay returns the same dataset at 201. Different coordinator reusing the key gets 409. The hardening test documents the conflict. The runtime OpenAPI response map omits it. [Hardening](../../backend/tests/test_security_hardening.py) · [Defects](DEFECT_REGISTER.md) |
| Minimum cohort size · UC-8/10 · R09/R15, TRE-12/14 | Passed locally | Suppression and export bounds checked for preview, outbound export and direct download. [Hardening](../../backend/tests/test_security_hardening.py) |
| Spreadsheet formula protection · UC-4/10 · R21 | Passed locally | Export transform neutralizes tested formula prefixes and preserves negative numeric data. [Hardening](../../backend/tests/test_security_hardening.py) |
| Identifier values rejected before external translation · UC-3/4/5 · R06/R21 | Passed locally | Proxy returns 422 and the mocked upstream remains uncalled for the identifier value. Valid non-identifier text is accepted in the same test. [Translation tests](../../backend/tests/test_answer_translations.py) |
| Identifier exclusion from audit · R21/R28 | Passed for the tested translation path | Scoped audit response excludes the submitted identifier value. This evidence covers the tested rejection, with other event payloads outside that assertion. [Translation tests](../../backend/tests/test_answer_translations.py) |
| Unauthorized downloads and governed export · UC-10 · R15/R16/R30 · S3-IT-08, S3-SEC-05 | Passed locally | No cross-project download, grant required, export approval and denied/revoked replay rejected. Authorized browser download and server receipt verification passed. [Sprint 3](../../backend/tests/test_sprint3_analysis_airlock.py) · [Airlock edge cases](../../backend/tests/test_coverage_and_edge_cases.py) · [Results](QA_TEST_RESULTS.md) |
| Audit integrity · R21/R28–R30 · S1-UT-05/06, S2-SEC-03 | Partially verified | Actor validation, persisted events, scoped histories, receipt access and verification passed. The `e6eb1b1` regression also verified persisted audit for rejected review with the request unchanged. Independent append-only/tamper evidence, retention and alert delivery remain open. [Rejected review test](../../backend/tests/test_review_audit.py#L41) [Sprint 1](../../backend/tests/test_sprint1_intake.py) · [Sprint 2](../../backend/tests/test_sprint2_governance.py) · [Handoff tests](../../backend/tests/test_handoff_alignment.py) · [Audit requirements](../frontend/AUDIT_AND_PROVENANCE.md) |
| Production safeguards · R03/R21 · QA-23 | Passed locally for asserted guards | Startup rejected the development auth stub, default JWT secret and wildcard CORS. HSTS header checked. Supplemental probe rejected HTTP translation configuration. SPA CSP and asset isolation passed. Deployed config and TLS are blocked. [Hardening](../../backend/tests/test_security_hardening.py) · [SPA tests](../../backend/tests/test_spa_serving.py) · [Results](QA_TEST_RESULTS.md) |

## OWASP category reconciliation

| ID and official category | Assessment | Evidence and limits |
|---|---|---|
| A01 · Broken Access Control | Partially verified | Local role boundaries, cross-owner/project scope, CSRF and governed download checks passed. Deployed authorization remains blocked. |
| A02 · Security Misconfiguration | Partially verified | Explicit CORS, startup guards, CSP, HSTS and production bundle checks passed locally. Cloud configuration and deployed controls remain blocked. |
| A03 · Software Supply Chain Failures | Not tested | No dependency vulnerability assessment, artifact provenance verification or supply-chain review ran in this pass. |
| A04 · Cryptographic Failures | Partially verified | Forged/expired JWT rejection and configured key guard passed. Deployed TLS, key management and encryption at rest lack evidence. |
| A05 · Injection | Partially verified | S1-SEC-03 asserts sanitized filename for the tested input. Spreadsheet-formula neutralization tests passed. No broad injection assessment. |
| A06 · Insecure Design | Partially verified | Prepare prerequisite, readiness, suppression and revalidation at download passed. Design gaps in recovery and governance presentation are tracked. |
| A07 · Authentication Failures | Partially verified | Missing/forged/expired token, role mapping and mocked PKCE/callback cases passed. Real institutional login, lifecycle and claims remain blocked. |
| A08 · Software or Data Integrity Failures | Partially verified | Checked-in tests verify origin object retention and checksum behavior, server-owned chart fields, and receipts. Mocked storage and application assertions provide no independent proof of deployed immutability or artifact provenance. |
| A09 · Security Logging and Alerting Failures | Partially verified | Audit actor and failure-event checks, scoped histories, authorization and receipts passed. Independent tamper, retention, monitoring and alerting verification remain open. |
| A10 · Mishandling of Exceptional Conditions | Partially verified | Invalid CSV inputs, 409/413 handling, the predictable 500 envelope and state rollback behavior passed. Deployed failure modes remain untested. |
| API4:2023 | Partially verified | 413 and 429 passed at application scope. No deployed rate-limit, load or resource-consumption exercise ran. |

The tests retain sprint identifiers even where older comments group checks differently. This matrix uses the 2025 category meanings above and cites the assertion that ran. [Backend results and exclusions](QA_TEST_RESULTS.md)
