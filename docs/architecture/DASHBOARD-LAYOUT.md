# Dashboard layout and persistence contract

**Task:** `P06-T01-L01` (20 points).
**Status:** versioned synthetic contract and tests authored for review.
**Execution:** **NOT_RUN**.
**Storage engine:** not selected by this contract.

`dashboard_api.dashboard.layout` defines a portable dashboard layout as an
immutable document. `schema_version` versions the serialized layout shape;
`DashboardRecord.revision` versions each persisted edit. A future incompatible
layout shape requires an explicit schema migration or a new schema version. An
edit retains schema version 1 and creates a new positive record revision.

A layout contains a stable dashboard ID, localization message key, grid width,
and up to 100 tiles. Each tile has a unique stable ID, an opaque KPI ID and
positive immutable KPI version, a stable visualization registry key (default
`kpi` for existing serialized layouts), and a bounded grid placement. Tile placements
must fit the grid and must not overlap. Tile composition does not embed SQL,
source identifiers, tenant identifiers, KPI definitions, or rendered values.
See [the visualization contract](DASHBOARD-VISUALIZATION.md) for the built-in
KPI, chart and table renderers.

`DashboardService` accepts only a trusted server-resolved `TenantScope` and
checks current resource authorization before calling its tenant-scoped
operations port. A read requires `read`; both creation and update require
`define`. A missing, failing, or non-boolean allow decision denies access
before persistence. The metadata adapter must independently enforce tenant
isolation.

`DashboardOperations.create_dashboard` creates revision 1 only when the
tenant/dashboard key is absent. `update_dashboard` atomically compares the
supplied `expected_revision` to the current record and writes the next
revision. A stale compare or duplicate create raises `DashboardConflict`; a
missing read/update raises `DashboardNotFound`. The service checks returned
record identity, submitted layout, and expected next revision. Adapters must
not silently overwrite, change the layout, or return a different resource.

`PostgresDashboardOperations` implements this boundary in the selected
PostgreSQL **platform metadata** database, which is separate from source
databases and the still-unselected analytical store. Migration
`0002_dashboard_layouts` adds tenant-scoped dashboard heads and append-only
revision rows. Both tables use forced row-level security and transaction-local
tenant context. The runtime role can update only a head's current revision and
timestamp; it can insert and read revision rows but cannot update or delete
history. Create is protected by the tenant/dashboard primary key. Update uses
one conditional head update (`current_revision = expected_revision`) and
inserts the next immutable revision in the same transaction, so concurrent
stale writers conflict without overwriting a saved layout. Only the named head
primary-key violation is translated to a duplicate-create conflict; unrelated
database constraint failures remain safe unavailable errors. JSONB reads pass
through strict JSON parsing so wire arrays reconstitute tuple-valued contracts.

The minimal service factory composes the adapter with a caller-supplied current
authorization policy and async PostgreSQL engine. The application lifespan
owns engine disposal. This task does not add an HTTP route or authentication
provider, and it does not introduce a visualization registry. Migration,
adapter, authorization and layout test specifications use synthetic tenant
IDs, KPI references and layouts only. Tests are authored and remain
**NOT_RUN** pending owner authorization.
