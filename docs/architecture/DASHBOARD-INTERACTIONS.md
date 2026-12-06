# Dashboard interaction contract

**Task:** `P06-T03-L01` (20 points).  
**Status:** engine-neutral filter/drill interaction contract and synthetic tests authored.  
**Execution:** **NOT_RUN**.  
**Analytical engine:** **OPEN**.

`dashboard_api.dashboard.interactions` defines a typed request and service for
filters, ordered drill-down dimensions and continuation pages. A request binds
the stable widget and KPI IDs to an immutable KPI version and semantic-model
revision. The persisted layout remains the source of the widget/KPI binding;
the KPI definition supplies the pinned model and measure. Caller-provided
model IDs/revisions must exactly match both. A changed or stale binding fails
closed.

The service reads the saved dashboard through `DashboardService` first, which
performs current deny-by-default dashboard authorization and tenant-scoped
metadata access. It then reads the exact KPI and semantic model through
`SemanticApiService`, preserving that service's current policy checks and
tenant-scoped operations. Only after those checks does it map semantic
dimension IDs to opaque analytical field IDs and call the interaction
dispatcher with a structured `DashboardInteractionPlan`. It then asks a
trusted query-authorization port to resolve dataset/source revisions for the
exact semantic model revision and mint a current QUERY grant. Unknown
dimensions, dimensions outside the measure's declared relationship graph,
wrong semantic scalar types, duplicate filter dimensions, duplicate drill
dimensions, or KPI defaults conflicting with a user filter are rejected
before dispatch. Tenant scope is supplied by the trusted server; the request
has no tenant selector.

The dispatcher is an adapter boundary to the bounded analytics query service.
It receives no SQL, engine syntax, source credential or provider text. It is
responsible for applying current query authorization and inherited execution
limits. It receives the grant resolved for the interaction and returns the
exact executed `AnalyticsQuery` plus its page. The service compares every
query field to the interaction plan and requires the query dataset to match
the grant's full dataset/source identity and revisions. The response page must
match that dataset and the ordered projected columns; each row ID must be
unique and each row must contain exactly those projected fields in order.
Unexpected projections, row shape, query rewrites or dataset/source revision
substitutions fail closed. The opaque cursor is passed through with the exact
structured plan; the bounded query service remains responsible for signing
and binding the cursor to tenant, subject, dataset/source revision,
authorization revision, query shape and page size. No raw cursor internals are
exposed here.

The contract limits one interaction to 20 filters, 50 values in a membership
filter, 5 ordered drill dimensions, a page of at most 1,000 rows, a 4,096
character cursor and a 64 KiB canonical request. A server may lower each
ceiling. Returned pages must preserve the typed query status, issue codes,
dataset/source revisions, snapshot timestamp, row/cell state and continuation
cursor; the service revalidates canonical byte accounting, enforces page size
and caps responses at 10 MiB. It checks returned cursors are nonempty, new,
and supported by deterministic order. It never trims results or maps missing,
invalid, stale or unavailable values to zero. Cancellation is checked before
authorization/dispatch and before returning a page; implementations must
propagate it to the bounded query service and settle or fence native work per
the [query safety contract](../connectors/w04-query-safety.md).

Public outcomes are safe typed exceptions for denied/stale binding, missing
dashboard/widget, limit excess, cancellation and unavailable query work.
Provider details, SQL and row contents are not included in exception text.
Only stable localization keys belong in the presentation layer; this
contract creates no user-facing copy or localization resources.

The authored synthetic cases cover typed filter and drill mapping, tenant
scope propagation, exact KPI/model revision binding, authorization-before-
dispatch, unknown dimension denial, SQL-like identifier rejection, filter
membership/depth/page bounds, opaque cursor forwarding, pre-dispatch
cancellation, server-lowered limits, authorized query/grant binding, exact
dataset/source revisions, exact ordered projections and row structure,
duplicate row IDs, safe continuation cursors, and preservation/byte-bounding
of result state and provenance. Cases are authored and remain
**NOT_RUN** pending owner authorization. No database, live source, query
engine, validation command, or performance measurement was used.
