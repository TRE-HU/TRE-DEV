# Final frontend acceptance review

## Disposition

**Ready for frontend pull-request review on `feature/frontend-qa`.** The researcher journey works with deterministic demo data and the same-origin adapter's principal error and download states were exercised by the browser with intercepted HTTP. End-to-end MVP release and Sprint 3 staging acceptance remain blocked on live integration and team-owned workflows.

## Coverage and results

- 29 unique executable cases passed after fixes, with zero final failures. Four live acceptance cases were blocked and not executed. Build, TypeScript and ESLint checks passed separately.
- All active researcher screens, the role shells, project-scoped permission presentation, typed filtering and pagination, bar and line aggregation, governed download and the requested desktop widths have local evidence. Browser coverage includes keyboard navigation, popup focus return and narrow spreadsheet scrolling. See [QA execution results](QA_TEST_RESULTS.md) and the [requirements matrix](TRACEABILITY_MATRIX.md).
- 36 screenshots were captured and inspected at 1440 × 900 and 1920 × 1080. Eight priority screenshots are retained in the [gallery](screenshots/README.md#phase-12-acceptance).
- Production bundle checks found no demo adapter controls/fixtures, raw fixture/identifier signatures or common credential patterns listed by the safeguard test. The only frontend download byte path comes from the governed HTTP attachment. Local PDFs and third-party references remain excluded from Git. These are bounded source and bundle checks.

## Defects found and resolved

| Finding | Resolution | Regression evidence |
|---|---|---|
| Applying filters remounted the chart and discarded its configuration | Preserve the submitted chart and recalculate it from the current view. Clear stale output and reject selections that reference a removed column. | Exact fixture-derived bar/line values, empty-state refresh, column removal and highlighting in the chart scenario. |
| Escape could close the account popup without returning focus | Return focus to the associated popup trigger. | Tab through the account action, dismiss by Escape, then reopen and log out by keyboard. |
| Sparse or malformed fields could render misleading values such as object strings | Match cell formatting to schema type and render missing or incompatible values as a dash. Preserve numeric zero and false. | Intercepted HTTP dictionary/projection/grid test. |
| Loose attachment matching accepted any disposition beginning with the same prefix | Match the attachment directive before emitting the governed response as a file. | Intercepted HTTP download case covers failure, 403, valid attachment and audit-confirmation handling. |

No unresolved defect was observed in the exercised local acceptance paths after the focused rerun. Rendering with live metadata, other browser engines and broader assistive-technology coverage remain unverified. The coordinator and custodian workflow reservations are scoped integration work.

## Release blockers and next step

Confirm the API and role mapping, staging URL, prepared synthetic data and multi-role credentials. Integrate the team-owned workflow screens, verify the real authorization and audit behavior, and record staging evidence and PO acceptance. The proposed endpoint shapes and evidence owners are in the [backend handoff](BACKEND_HANDOFF.md).
