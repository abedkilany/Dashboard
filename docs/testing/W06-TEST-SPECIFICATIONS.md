# W06 integrated test specifications

**Task:** `P06-T06-L01` (20 points). The cases below are synthetic, source
specifications only, and remain **NOT_RUN**. No test discovery, execution,
build, localization generation, lint, type check, benchmark, CI, database, live
source, or customer-data operation is authorized or claimed here.

The specifications integrate reviewed W06 seams using deterministic in-memory
ports and synthetic tenant, dashboard, KPI, semantic, source, row, lineage, and
error values. The fake ports prove only the supplied contract composition;
they do not prove production identity, durable persistence, database RLS,
source behavior, application hosting, or usability with a real screen reader.

## Behavior-to-test map

| Boundary | Integrated regression specification |
|---|---|
| P07-T03 security | `test_tenant_and_revision_denials_and_lowered_page_bounds_prevent_dispatch` rejects a foreign/denied tenant and a stale semantic model before query dispatch. `test_semantic_http_denial_and_provider_error_use_stable_safe_envelopes` checks concealed reads, stable public error codes, correlation IDs, and no provider diagnostics in responses. |
| P06-T01 layout | `test_interaction_render_export_preserves_revision_scope_states_and_allowlists` reads persisted dashboard revision 5, carries it into the interaction plan, binds exact widget/KPI revisions, and verifies stable widget IDs through table/chart render paths. The layout contract's separate persistence/CAS cases remain alongside T01. |
| P06-T02 visualization | The integrated flow renders table and chart views with exact saved bindings and preserves dataset/source revisions and tagged cells. `test_kpi_visualization_keeps_zero_missing_invalid_stale_and_unavailable` checks each KPI state, including numeric zero, without state coercion. |
| P06-T03 interactions | The integrated flow maps a typed region filter and drill dimension to opaque field IDs, carries the trusted tenant scope and pinned dashboard/KPI/model revisions, and preserves a partial bounded result. The negative test lowers the page-size limit and asserts no dispatch; stale bindings and denied reads also assert no dispatch. |
| P06-T04 localization/RTL | `dashboard_w06_accessibility_test.dart` injects stable message keys, verifies RTL directionality, exposes Arabic/translated state/status text through a safe resolver fallback, and confirms raw issue/message keys are not shown as user text. Locale-specific formatting/generation cases remain in T04. |
| P06-T05 export/provenance | The integrated flow exports JSON through a current policy grant, keeps only the allowlisted measure, omits the formula-like unapproved category and cursor, and preserves dashboard/KPI/model/source revisions plus lineage IDs. A stale KPI binding is denied. Detailed CSV injection and byte-bound cases remain in the T05 leaf specification. |
| P06-T06 keyboard/accessibility | The widget cases check forward Tab and reverse Shift+Tab focus traversal across stable KPI/table targets, focusable and focused semantics, RTL layout inheritance, live partial-status announcement, discoverability of zero/missing/invalid/stale/unavailable cells, and visible revision/provenance metadata. |

## Files and execution status

- `tests/dashboard/test_w06_integration_specification.py` composes the
  interaction, visualization, export, semantic API, and safe-error contracts
  through synthetic ports. It includes denial, revision mismatch, allowlist,
  status/state, and lowered-bound cases.
- `apps/dashboard/test/widget/dashboard_w06_accessibility_test.dart` covers
  keyboard traversal, RTL, status and tagged-value semantics, safe labels, and
  visible provenance revisions.
- Both files are authored only and **NOT_RUN**. Dashboard interaction has a
  service contract but no HTTP route in the current composition; the direct
  interaction service specification is paired with an HTTP semantic error
  contract case, not described as a production dashboard endpoint.

W02-DEBT-01–04 remain **OPEN**. The analytical engine remains unselected.
