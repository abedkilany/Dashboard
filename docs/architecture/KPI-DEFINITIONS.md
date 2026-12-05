# Versioned KPI definitions

**Task:** `P05-T02-L01` (25 points).  
**Status:** typed definition model and synthetic tests authored for manager review.  
**Execution:** **NOT_RUN**. No formula language, engine, database, or source mapping is selected.

`src/dashboard_api/analytics/kpi.py` defines immutable KPI revisions, owner
metadata, machine-readable units, allowlisted aggregation operations, typed
dimension filters and a catalog that validates revision references. Display
labels and descriptions use stable localization message keys. Currency uses a
three-letter uppercase code; custom units use a stable key.

Every edit is represented by a new positive integer version. Version 1 declares
`initial`; later versions must state `compatible` or `breaking`. Compatible
versions explicitly list older revisions, which must exist in the same catalog
and preserve owner, measure, aggregation, unit and filters. Breaking versions
cannot claim prior compatibility. The immutable model does not provide an
in-place update operation or silently resolve a requested version to another.

Filters refer to semantic dimension IDs and declare scalar type, operator and
value. Membership operators require non-empty typed tuples; null predicates
carry no value; datetime filter values must be timezone-aware. Arbitrary SQL or
formula payloads are rejected. KPI ownership fields are attribution metadata,
not authorization: callers still need the separate current server-side
tenant/resource authorization contract before reading definitions or results.

`tests/analytics/test_kpi.py` authors synthetic cases for immutability,
version-policy consistency, compatibility preservation, owner metadata,
duplicate/missing revisions, units, typed filter positive and negative cases,
and rejection of extra owner/engine payload fields. All tests remain **NOT_RUN**.
No source/live data was accessed.
