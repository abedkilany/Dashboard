# W07 security and service integration specifications

**Task:** `P08-T05-L01` (final synthetic integration specification). These are
specifications only. Every case is **NOT_RUN**. No test discovery or execution,
build, lint, typecheck, benchmark, CI, deployment, live connection, or customer
data operation was performed for this document. No production/manual evidence
is authorized by this specification; such evidence requires separate explicit
authorization naming the owner, environment, revision, and permitted action.

## Purpose and boundary

This document defines synthetic integration cases across the trusted identity,
tenant authorization, metadata and revision, connector, reporting, and API
boundaries. It complements the W06 integration specifications and the W07
integration contracts. It does not re-credit P07-T01–T04 or close
W02-DEBT-01–04. Those debts remain **OPEN** as recorded in
[`W07-SECURITY-QUALITY-CLOSURE.md`](../security/W07-SECURITY-QUALITY-CLOSURE.md).

Cases should use deterministic in-memory ports and wholly synthetic tenants,
actors, resources, revisions, source records, and values. The fake identity and
repositories demonstrate only composition of supplied contracts. They cannot
prove production identity or membership, durable transactions, database row
security, secret-store behavior, installed drivers, real source immutability,
production networking, or deployment readiness. The analytical engine stays
unselected. The v1 KPI execute endpoint retains its established response wire
contract, including its legacy scalar representation.

## Synthetic fixture model

Each case creates two tenants, distinct principals, a source and dataset for
each tenant, and deliberately non-overlapping opaque identifiers. A server-side
test identity adapter issues a trusted tenant scope; request JSON, headers, URL
parameters, page tokens, and client state are treated as untrusted. Synthetic
state includes source configuration revision, discovery snapshot revision,
dataset revision, semantic model revision, KPI ID/version, authorization
revision, connector capability set, checkpoint and watermark, lineage IDs,
and explicit value states. Tests must assert both the externally visible
result and whether a provider port was invoked. No fixture value is derived
from a real organization or source.

## Behavior-to-specification map

All identifiers below are proposed case names, not evidence of an existing
test file or executed test. Each case is **NOT_RUN**.

| ID | Synthetic case and required assertion | Contract boundary |
|---|---|---|
| SVC-01 | `trusted_scope_is_server_derived_and_missing_identity_fails_closed`: with no trusted principal/scope, return the established authentication failure; a client-supplied tenant cannot establish scope; assert zero metadata, connector, query, and export calls. | API composition / trusted identity |
| SVC-02 | `cross_tenant_resource_and_credential_binding_are_denied_before_provider`: tenant A requests tenant B source, mapping, dataset, or opaque credential reference; deny with safe stable error and no secret resolution or connector call. | Tenant policy / connector handoff |
| SVC-03 | `revoked_or_stale_authorization_is_rechecked_per_operation_and_page`: revoke or advance authorization revision between initial page and continuation; deny subsequent dispatch, do not treat cursor as authority, and preserve no-success outcome. | Current grant / pagination |
| SVC-04 | `source_and_discovery_revision_drift_blocks_mapping_or_sync`: change source configuration or discovery snapshot after review; reject stale mapping/sync request, require reconciliation, and do not advance checkpoint or freshness. | Source lifecycle / metadata |
| SVC-05 | `dataset_model_kpi_and_dashboard_revisions_remain_exactly_bound`: supply one stale or mismatched dataset, semantic model, KPI version, or saved dashboard revision; fail before query/render/export publication and preserve exact requested/rejected revision in safe audit metadata. | Semantic and dashboard services |
| SVC-06 | `lineage_and_value_states_survive_service_and_reporting_handoffs`: successful synthetic response retains source, dataset, model and KPI revisions, opaque lineage IDs and UTC observation time; zero, missing, null, invalid, stale and unavailable remain distinguishable. | Semantic result / reporting |
| SVC-07 | `missing_policy_provider_or_engine_port_is_unavailable_not_success`: omit required policy, repository, semantic provider or analytics port; return stable unavailable outcome, make no alternate-engine substitution, and publish no success-shaped empty result. | Fail-closed service composition |
| SVC-08 | `unknown_connector_capability_is_explicitly_unsupported`: request pagination, cancellation, discovery or incremental sync when capability is absent/unknown; return unsupported/disabled outcome before operation and do not infer support from adapter type. | Connector capability boundary |
| SVC-09 | `source_outage_partial_batch_gap_or_schema_drift_never_advances_freshness`: inject outage, incomplete receipt, sequence gap, cancellation, limit breach or schema drift; report distinct safe outcome, preserve last complete checkpoint, and mark prior data stale or absent data unavailable. | Sync coordinator / reporting |
| SVC-10 | `connector_failures_and_reports_do_not_disclose_secrets_or_source_rows`: fake provider throws diagnostic text containing synthetic secret/row markers; public error and ordinary operational report contain only stable code, request/correlation ID, opaque resource references and approved status fields. | Error envelope / reporting / logging |
| SVC-11 | `source_is_never_a_write_destination_and_analytics_write_is_separately_granted`: assert connector surface exposes no source-write operation; absent or mismatched destination grant prevents analytical write and checkpoint commit. | Connector and destination boundary |
| SVC-12 | `v1_kpi_execute_wire_shape_is_preserved`: for a synthetic successful execute and stable error, assert established `/api/v1/kpis/{kpi_id}/versions/{version}/execute` JSON compatibility; provenance additions use the existing contract and do not replace the legacy scalar representation. | Public API compatibility |
| SVC-13 | `safe_public_errors_and_audit_reporting_are_separate`: malformed/denied requests use stable safe error envelopes and request IDs; security audit actor/action/outcome is captured only through its protected audit port, and a job report is not evidence that an audit record exists. | API errors / audit separation |

## Risk cases and acceptance gates

The cases target tenant confusion, stale grants, credential/reference transfer,
stale revisions, accidental provider dispatch, silent capability fallback,
partial-success reporting, value-state coercion, source writes, unsafe
diagnostics, provenance loss, and API wire drift. The following are evidence
acceptance conditions for a later authorized synthetic execution; they are not
results:

1. Each negative case asserts the denied/unsupported/unavailable outcome and
   zero calls to every protected downstream port that must not run.
2. Each positive synthetic path carries a server-derived tenant scope and the
   exact applicable authorization, source, discovery, dataset, model, KPI and
   dashboard revisions. No revision may be substituted from a newer default.
3. A freshness advance requires a complete validated destination receipt and
   expected revision match. Partial work preserves the last complete watermark
   and is not reported as complete.
4. Public API errors and ordinary reports contain no credential material,
   secret references, raw source rows, SQL, or provider exception prose. Opaque
   lineage identifiers remain traceable without exposing source content.
5. The v1 KPI endpoint's established wire shape is compared exactly against
   its compatibility contract; these specifications authorize no wire change.
6. Evidence records the exact source revision, case-to-requirement mapping,
   synthetic fixture boundary, command and result only when execution has been
   separately authorized. A passing fake-port run is labeled synthetic and
   cannot close production prerequisites or W02 debts.

## Production and manual evidence gates

No production or manual procedure is defined as authorized here. Any future
request for production evidence must be separately approved and scoped to an
identified environment and named accountable owner. At minimum, the evidence
plan must address:

- verified identity and current membership, including credential-to-tenant,
  source and revision binding and secret revocation;
- durable tenant-qualified metadata, mapping and authorization repositories,
  transactional audit coupling and row-policy/grant revocation behavior;
- exact source engine/version, driver, license, TLS and deployment, plus
  authorized compatibility evidence;
- destination transactionality, idempotency, checkpoint fencing and native
  cancellation/resource cleanup limits;
- operational logging, audit access, retention, incident ownership and
  network/residency constraints, without collecting customer payloads unless
  separately approved.

W02-DEBT-01 through W02-DEBT-04 remain open until their individually stated
owners provide and review the required traceable evidence. Synthetic
specifications cannot replace missing external prerequisites. This document
does not authorize contacting a live service, using customer data, changing
settings, or deploying any component.

## Status

All cases SVC-01–SVC-13 are **NOT_RUN**. Test discovery and execution, build,
lint, typecheck, benchmark, CI, production/manual verification, deployment and
live connections are **NOT_RUN**. No implementation change, production
connectivity, engine selection, debt closure, or task credit is claimed. This
artifact awaits exact-revision aggregate review.
