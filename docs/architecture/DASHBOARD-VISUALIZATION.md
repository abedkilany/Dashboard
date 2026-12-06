# Dashboard visualization contract

**Task:** `P06-T02-L01` (25 points).
**Status:** registry, engine-neutral render models, Flutter widgets and synthetic tests authored.
**Execution:** **NOT_RUN**.
**Engine/chart package:** not selected or required.

`DashboardTile.visualization_key` selects a stable renderer key; the default
`kpi` preserves compatibility with layouts saved before this field existed.
`VisualizationRegistry` dispatches registered renderer implementations by key
and rejects duplicate or unknown keys. Built-ins provide `kpi`, `chart`, and
`table` paths. Additional renderers implement the same small registry protocol
without adding an analytics engine or a chart-library dependency. Extensions
must check cancellation during long transformations and obey the request's
item/byte ceilings; the registry also enforces serialized request and view
byte ceilings.

KPI rendering accepts a `SemanticResult` only when its KPI ID and immutable
version match the tile binding. Its state, scalar, freshness, invalid code,
and provenance remain intact. Chart and table renderers consume a bounded
`AnalyticsQueryPage`; they preserve complete/partial/unavailable status,
issues, dataset/source revisions, snapshot time, row IDs, and each tagged
cell. Opaque next-page cursors remain attached for the downstream interaction
contract. Chart points require a categorical field and numeric measure field.
Missing, null, stale, unavailable, unsupported, and invalid states never
become numeric zero. A zero value remains a value. Page shape and canonical
encoded-byte accounting are checked before rendering.

`DashboardVisualizationService` first reads the persisted dashboard through
the existing `DashboardService`, whose current authorization policy is
deny-by-default and whose adapter enforces tenant RLS. It dispatches only when
the requested widget ID, KPI ID/version, and visualization key match the
saved tile; returned views must keep the same widget and KPI binding. Built-in
renderers enforce at most 1,000 result items and 10 MiB per request, reject
oversized views rather than truncating, and check cancellation before,
during, and after iteration.

The Python models carry stable localization keys only. The reusable Flutter
widgets in `apps/dashboard/lib/widgets/dashboard_visualizations.dart` render
KPI cards, custom-painted bar/line plots, and column-labeled tables. They accept
a message-key resolver and locale-aware scalar formatter from their caller;
they contain no user-facing English copy or locale formatting policy. They
display partial/unavailable states and mark stale values separately. T04 owns
generated resources, expanded accessibility, and locale/RTL behavior; T03 owns
filters and drill-down; T05 owns export.

Synthetic tests specify stable registry dispatch, exact KPI revision binding,
value-state/provenance preservation, chart/table field shape, bounds,
cancellation, authorized saved-tile dispatch, and zero render calls on denied
tenant reads. Flutter widget cases cover zero, missing, stale, partial, and
unavailable display. Tests are authored and remain **NOT_RUN** pending owner
authorization.
