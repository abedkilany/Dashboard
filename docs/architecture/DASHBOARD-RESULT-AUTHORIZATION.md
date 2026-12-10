# Dashboard result authorization binding

The public visualization and export requests contain interaction choices only:
widget selector, typed filters, drilldown dimensions, page size/cursor and chart
presentation choices. They do not accept result pages, KPI identities/revisions,
tenant claims, or provenance objects.

`DashboardVisualizationService` reads the dashboard under the supplied trusted
`TenantScope`, resolves the persisted tile, reads its immutable KPI and semantic
model revisions through `SemanticApiService`, and obtains result values through
`execute_kpi` or `DashboardInteractionService`. The latter rechecks the current
dashboard tile and semantic authorization before query dispatch. The facade
checks that the saved dashboard revision remains unchanged after result
acquisition and before returning a `DashboardBoundVisualization` envelope.
That envelope carries the scope, dashboard revision, tile/KPI revision,
semantic model revision, rendered view and server-derived field provenance.

Exports request a server-side table rendering and derive both rows and lineage
from that envelope. Policy grants still control allowed output fields and
metadata, and the exporter retains its row, byte and lineage limits, safe
failures, and CSV formula neutralization. Caller-created tables and lineage are
not accepted by the export API.

The synthetic contract regressions are authored in
`tests/dashboard/test_result_authorization_binding.py`. Execution remains
`NOT_RUN` for this corrective task.

### Final lead review

Interaction execution requires the separate KPI EXECUTE permission as well as READ and a current analytical QUERY grant. Query-adapter receipts may supply authoritative per-field lineage; each entry is checked against the exact model, dataset, source revisions, output field and page observation. Absent lineage is not invented: rendering can proceed without it, but export requiring the aggregate lineage fails closed. Tables label every projected field, including the aggregate-only output. Regressions are authored, NOT_RUN.
