# Assignment 3 staging penetration acceptance checklist

All three manual cases remain **Blocked**. Section 4 requires a team-owned staging deployment and a team-agreed security window. Existing local automated assertions are supporting evidence. [Sprint Test Plan §4, PDF p. 9](TRE_Team_TestPlan.pdf) · [Original case matrix](ORIGINAL_TEST_PLAN_EXECUTION_MATRIX.md)

## Authorization and prerequisites

- [ ] Record team approval, the staging revision, designated endpoints and components, tester, start and end times, and the team contact for stopping the exercise.
- [ ] Confirm the scope is the team-owned staging app/API and its staging PostgreSQL, S3-compatible store and staging-only OIDC identities. Use the coordinator, Researcher A, Researcher B and custodian accounts with least privilege.
- [ ] Use synthetic clinical fixtures. Exclude live or production sites, university systems, hospitals, government systems, other teams, external services and providers, personal or production credentials, destructive denial of service, and traffic beyond the team staging namespace.
- [ ] Record the gray-box scope. Testers may use the submitted architecture, roles and use cases. Evidence comes from the agreed staging UI/API and synthetic audit or integrity metadata.

| ID | Prerequisites and baseline evidence | Acceptance evidence | Conditional regression |
|---|---|---|---|
| S1-PT-01 | Coordinator and a stored synthetic origin with recorded checksum and audit baseline. | Original checksum and immutable origin retained. No conflicting upload/audit history. Record the synthetic before/after checksums and scoped audit references. | S1-RT-04, only for a finding that is fixed. |
| S2-PT-01 | Scoped researcher-owned project/request, test custodian identity and the pending state captured. | Researcher cannot self-approve or obtain governed access without a custodian decision. Record status, role and postcondition evidence. | S2-RT-04, only for a finding that is fixed. |
| S3-PT-01 | Distinct researcher roles, a synthetic dataset in Researcher A's approved scope, and Researcher B without that scope. | B cannot receive A's analysis rows, attachments or origin bytes. Retain scope, allowed and denied responses, and relevant audit metadata. | S3-RT-04, only for a finding that is fixed. |

## Stop and close

- [ ] Any team member may call stop. The plan names Anu Upadhyaya, Adeoluwa Adekanmbi, Manushi Khatri and Jibek Gupta. Stop immediately on exposure, instability, third-party traffic, off-scope infrastructure, or uncertainty about authorization or ownership.
- [ ] Keep synthetic request/response metadata and screenshots. Remove secrets and authentication material. Record impact, a controlled finding reference, fix or accepted risk, and the conditional regression ID in the team's approved record.
- [ ] Obtain the staging smoke walkthrough and Product Owner acceptance separately. [Assignment release assessment](ASSIGNMENT_COMPLIANCE_REPORT.md)
