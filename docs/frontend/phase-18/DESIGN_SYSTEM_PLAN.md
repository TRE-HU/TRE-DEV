# Authenticated design system proposal

Carry the sign-in's deep navy, teal accents and Global Health TRE mark into the workspace. Data, status and permitted next actions should establish the hierarchy. Use crisp rows, quiet surfaces and purposeful emphasis on analysis and governance. The Aridhia references inform table density, metadata grouping, chart selection and split analysis. TRE's brand, page composition and component styling should remain distinct. [Platform reference](https://aridhia.com/our-platform/)

## Color and contrast

| Token | Value | Use |
|---|---|---|
| Navy | #0D2D3D | Masthead and navigation anchor, drawn from sign-in |
| Teal | #176477 | Primary actions and selected links |
| Ink | #182230 | Main text |
| Secondary | #334155 | Labels and descriptions |
| Muted | #526275 | Help, dates and non-primary text |
| Canvas | #F5F7FA | Workspace |
| Surface | #FFFFFF | Panels and elevated popovers |
| Divider | #DDE4EC | Decorative row and section lines |
| Control edge | #75869A | Input, checkbox and required control boundaries |
| Focus | #005FCC / #BDEBFF | Light / dark background, 2 px with 2 px offset |
| Disabled | #526275 on #E8EDF3 | Inactive controls with actual disabled semantics |
| Success | #116044 on #E4F5ED | Approved, Analysis ready |
| Attention | #744500 on #FFF1D6 | Submitted, Pending, In review |
| Error | #9E303F on #FCEBED | Denied, Check failed, Processing failed |
| Information | #175775 on #E4F3FA | Processing, active informational messages |
| Neutral | #334155 on #E8EDF3 | Uploaded, Checked, no decision where applicable |

Use a white-on-teal primary button and a dark-on-white outlined secondary button. Use text links for tertiary actions, and an explicit red treatment for destructive choices where the current behavior warrants it. State paired colors target 4.5:1 for normal text, and focus/control boundaries target 3:1 against adjacent surfaces. Decorative dividers carry no meaning by themselves. Always show the existing status text. Reprocessing warnings use icon, headline and explanation. Computed WCAG contrast ratios are 6.72:1 for white on teal, 14.93:1 for ink on canvas, 5.82:1 for muted on canvas, 5.58:1 for light-surface focus, and 11.30:1 for dark-surface focus. Semantic text pairs range from 6.19:1 to 8.80:1. Disabled text is 5.30:1 against its background. Recheck the actual hover, disabled and focus combinations in browser before acceptance. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

## Type and geometry

Use the existing system sans stack. Set page titles at 26/34 px and 650 weight, section titles at 18/26 and 650, panel headings at 15/22 and 650, body at 14/22, field labels at 13/20 and 600, help and badges at 12/18, table headings at 12/18 and 650 and cells at 13/19. Use tabular figures for quantities and right-align comparable numbers. Preserve wrapping for evidence and meaningful identifiers where authorized.

Use 4, 8, 12, 16, 20, 24, 32 and 48 px spacing. Desktop workspace padding 24–32, sections 24, panels 16–20, fields 16 and table cells 8 × 12. Aim for 36–40 px rows with taller wrapped rows where needed. Use 1 px borders, 4 px control radii, 6 px panel radii and limited popover/dialog elevation. Default controls are 36–40 px tall with 16–18 px icons. On touch layouts aim for 44 px interactive areas. Keep an accessible name for every icon control and provide independent focus visibility.

## Shell and responsive behavior

Retain the horizontal shell. There is no authenticated sidebar today. A permanent sidebar would consume the width needed by denser tables and duplicate current navigation. Group existing role links visually with the project context in the masthead and context tabs below. Improve current-location treatment across route descendants while checking all link destinations and access-dependent disabled states. Brand, role, account and existing notifications remain in predictable locations. Keep account and notification popovers in the viewport and preserve Escape and focus restoration.

- **Desktop ≥1200 px**. Let catalogue and analysis use the full working width. Constrain form measure to about 48–56 rem and place existing context alongside it where useful. Use a page heading row with title, context and one visually prominent action when the flow has one.
- **Tablet 768–1199 px**. Reduce padding to 16–20 px. Wrap action groups, stack dependent controls at practical widths, and allow intentional horizontal scrolling within wide table containers. Review the split breakpoint with 1024 and 768 px captures.
- **Mobile ≤767 px**. Stack identity and context as needed and keep account and notification triggers reachable. Wrap or provide clearly indicated local scrolling for navigation with active items brought into view. Stack forms and chart preview in document order, constrain dialogs and popovers to viewport, and maintain access to all columns through labeled local scrolling. Test 390 px and 320 CSS px reflow, zoom and landscape.
- **Chart layout**. Preserve the data/configuration split and separator keyboard behavior on wide screens. Reflow controls and plot vertically when side-by-side widths are insufficient. Keep labels legible, place legends beneath narrow plots, preserve accessible summaries and underlying result values.

## Shared patterns

| Existing surface | Proposed pattern and implementation guard |
|---|---|
| PageTitle, panels and tabs | Title, scoped context and action group with variable width. Preserve heading order and current URLs. Section dividers, aligned inset padding and few independent cards. |
| Buttons and file actions | Primary, outlined secondary, quiet tertiary, danger and labeled icon variants. Loading pairs text and progress indicator with original busy behavior. Keep submit/disabled logic intact. |
| Forms | One visible label per control, required markers with text or programmatic semantics, helper and error adjacent and associated using existing IDs where possible. Group related choices using fieldsets where appropriate. Keep upload file input and drag acceptance equivalent. |
| Tables and Pager | Real headings and ordered columns, readable sticky headers where safe, visible sort state, quiet hover, wide identifiers wrapping where appropriate. Keep action rail, accessible pager names, scope, counts and explicit empty state. Make scroll region keyboard reachable only when needed. |
| Status and State | Text-backed tones and icons. Loading uses status announcements and stable geometry, errors use alerts and existing retry policy. Put suppression and permission messages in the affected panel and preserve access wording and confirmation provenance. |
| Question dialog and popovers | Clear title/body/actions, bounded content scrolling, visible close, focus containment for the modal, Escape and return to trigger. Treat header disclosures as nonmodal. Preserve dismissal and saved selections. |
| Chart and filters | Align labels and units, use compact configuration groups and clear applied-filter tags. Preserve view, types, aggregation and privacy gating. Respect reduced motion in spinners and any CSS transitions. |

## Isolation and cost

Add a dedicated authenticated scope in the future Shell and put new variables and token-dependent rules inside it in an authenticated stylesheet. A wrapper or equivalent scoped structure needs testing for flex, overflow, dialog placement, sticky positioning and skip-link anchoring. The pre-shell restricted account layout requires an opt-in variant if approved. Avoid changing global root variables, generic button rules, shared Brand defaults and sign-in CSS. Verify sign-in plus registration visually before and after at identical widths, data and browser settings.

Reuse React, Lucide, native tables and controls, and the existing SVG chart implementation. Avoid external fonts, chart dependencies, new network requests, duplicate layouts, and new application state for purely visual changes. Use the browser keyboard and accessibility tree to verify names, focus order, label associations, errors, sort state and chart summaries. Use a screen reader in future acceptance. The proposed target is WCAG 2.2 AA where applicable. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)
