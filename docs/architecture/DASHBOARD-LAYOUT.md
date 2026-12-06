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
positive immutable KPI version, and a bounded grid placement. Tile placements
must fit the grid and must not overlap. Tile composition does not embed SQL,
source identifiers, tenant identifiers, KPI definitions, or rendered values.
Visualization type and rendering behavior are left to `P06-T02-L01`.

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

The operations protocol is an engine-neutral persistence boundary. This task
does not add a database table, migration, HTTP route, authentication provider,
visualization registry, or production persistence adapter. Persistence,
authorization, and layout tests use synthetic tenant IDs, KPI references, and
layouts only. Tests are authored and remain **NOT_RUN** pending owner
authorization.
