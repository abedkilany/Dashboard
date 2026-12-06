# Dashboard exports and visible provenance

**Task:** `P06-T05-L01` (20 points). Synthetic export/widget cases are authored;
execution remains **NOT_RUN**. The exporter supports bounded CSV and JSON
downloads of one already-rendered table page. It does not execute queries,
follow a continuation cursor, export arbitrary files, or claim that the page is
the complete result set.

## Authorization and binding

`DashboardExportService` requires an existing tenant-scoped `DashboardService`
and a separate current `DashboardExportPolicy`. It first reads the dashboard
through the existing deny-by-default `read` action, then obtains an export grant
for that dashboard. Missing policy, denial, policy failure, or grant bound to a
different dashboard fails closed. The returned tile ID, KPI ID, immutable KPI
version and visualization key must exactly match the saved dashboard record;
stale or caller-substituted views are denied.

The policy grant supplies the only exportable field IDs and metadata names, and
can lower the inherited limits of 1,000 rows and 10 MiB. Unknown metadata names,
duplicate fields, malformed identities, and over-limit output fail closed.
Fields omitted from the grant never appear in the file. Tenant identity, row
IDs, continuation tokens, query text, secrets, connection details, raw error
prose, and unallowlisted values are not serialized. `has_more` reports that a
cursor exists without disclosing its opaque token. Exports include only the
rendered page; no implicit pagination or truncation occurs.

CSV keeps each cell's tagged state and observation timestamp beside any value,
so missing, null, unavailable, unsupported, stale and numeric zero remain
distinct. Text values that begin with spreadsheet formula characters after
leading whitespace/control characters receive a leading apostrophe. Numeric
scalars retain numeric form, including negative values. JSON retains the
typed cell envelope and JSON encodes strings without spreadsheet execution.
Neither format includes backend issue prose.

Metadata contains an explicit allowlist: dashboard revision, KPI ID/version,
semantic model ID/revision, dataset/source IDs and revisions, snapshot time,
lineage IDs, result status and a boolean `has_more`. Dataset/source revisions
and IDs must match the supplied semantic lineage provenance before export.
The Flutter `DashboardProvenanceWidget` presents only these fixed metadata
fields through caller-provided localization keys and locale-aware formatting;
tenant IDs and query details are absent from its data model. T04 owns generated
message resources, keyboard/accessibility expansion, RTL/LTR and localized
formatting coverage.

## Synthetic behavior coverage

`tests/dashboard/test_exports.py` specifies tenant/export denial, stale KPI
binding, field allowlist enforcement, formula-injection neutralization,
negative-number preservation, tagged value states, lineage/revision checks,
and row/byte ceilings. `apps/dashboard/test/widget/dashboard_provenance_test.dart`
specifies visible KPI/model/dataset/source revisions, timestamp, result
completeness, lineage and UTC/lineage input validation. All cases are
authored-only; no tests, test discovery, builds, lint, type checks, CI, database
or live-source operations were run.
