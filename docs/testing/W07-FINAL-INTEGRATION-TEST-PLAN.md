# W07 final integration test and evidence review plan

**Task:** `P08-T05-L01` (20 points), W07 Issue #82.  
**Status:** specification and evidence review plan only. Every test, build,
deployment, operational exercise, and acceptance status in this plan is
**NOT_RUN**. This file does not authorize execution or establish production
readiness.

## Scope and evidence boundary

This plan ties the W07 integration contracts, authored synthetic specifications,
deployment boundaries, packaging definitions, and operations proposals to a
future reviewable evidence set. It assumes no production identity provider,
database, connector source, analytics engine, secret service, monitoring sink,
or deployment target is configured. The only documented runnable profile is
the synthetic local Linux/amd64 Docker Compose stack. It has not been built,
started, or exercised for W07.

The accepted implementation ledger starts from the W06 frozen base
`a3423b1b5271589f174711d3942bf992a01329d2`. The current manager-reviewed
integration SHA and cumulative leaf evidence are maintained on Issue #10 and
the W07 checkpoint. A future evidence packet must name the exact candidate
source SHA and relevant artifact digests; evidence from another ref or a later
mutable branch is not interchangeable.

No test discovery, test execution, build, lint, typecheck, benchmark, product
CI, database/container operation, live connection, customer data, or deployment
was performed in preparing this plan. Existing authored specifications below
remain `NOT_RUN`.

## Authored specification inventory

This inventory is based on W07-owned source files and documents already
reviewed in the W07 stack; it is not a repository-wide test discovery result.

| Area | Authored specification source | Review focus | Execution |
|---|---|---|---|
| API tenant and dependency boundary | `tests/dashboard/test_dashboard_api_specification.py` | Missing trusted scope denies; missing production services fail closed; stable safe errors; request tenant never overrides trusted context. | `NOT_RUN` |
| Dashboard HTTP JSON wire compatibility | `tests/dashboard/test_dashboard_json_http_specification.py`; `src/dashboard_api/api/semantic.py` | Save/interaction/visualization/export accept valid JSON arrays, enums, dates, datetimes and typed scalars; exact Decimal lexemes survive; duplicate keys, bad values and domain errors return stable safe envelopes; OpenAPI bodies remain declared; semantic PUT stays compatible. | `NOT_RUN` |
| Dashboard revision, interaction and export | `tests/dashboard/test_interactions.py`; `tests/dashboard/test_exports.py` | Expected revision is enforced before query/export dispatch; stale revisions deny; export provenance remains bound to the saved revision. | `NOT_RUN` |
| Visualization, selection and export service integration | `tests/dashboard/test_visualization_export_service_integration_specification.py` | Real visualization/interaction/export services resolve chart category from saved semantic dimension bindings, deny unbound or unauthorized filters before query dispatch, keep sibling KPI tiles available, and preserve exact revision/filter/drilldown/page-size/cursor context. | `NOT_RUN` |
| Client configuration, contract, localization and composition | `apps/dashboard/test/dashboard_app_configuration_regression_test.dart`; `apps/dashboard/test/widget/dashboard_v1_contract_test.dart`; `apps/dashboard/test/widget/product_dashboard_page_test.dart`; `apps/dashboard/test/widget/dashboard_home_page_test.dart`; `apps/dashboard/test/l10n/dashboard_localization_test.dart` | Synthetic mode is explicit and initializes null session policy; production is fail-closed; zero/multiple KPI/chart/table tiles; persisted dimension bindings; coherent filters; exact revision and per-field lineage; English-first strings and Arabic RTL. | `NOT_RUN` |
| Client deployment inputs | `apps/dashboard/deployment/client-environments.yaml` acceptance specifications | Missing/invalid configuration never selects synthetic mode; tenant identity and secrets are absent from client configuration; HTTPS/trust policy and approved endpoint rules; hybrid client routes only to the dashboard API. | `NOT_RUN` |
| Deployment architecture | `docs/deployment/W07-DEPLOYMENT-ARCHITECTURE.md` | Support claims remain limited to documented evidence; trust boundaries, data flow, dependencies and owner prerequisites are accurate; no analytical engine/provider is inferred. | `NOT_RUN` |
| Packaging and dependency/license inventory | `packaging/backend/*.toml`; `apps/dashboard/packaging/windows/*.yaml`; `docs/build/W07-BACKEND-PACKAGING.md`; `docs/build/W07-WINDOWS-PACKAGING.md` | Exact lock/digest binding, versions, license metadata, unknown/conflicting items, Windows toolchain/signing limits and reproducibility prerequisites are reviewable. | `NOT_RUN` |
| Backend runtime dependencies | `packaging/deployment/backend-runtime.toml` | Required identity, metadata, migration, secret, source, audit, backup and monitoring dependencies are explicit; unavailable required production dependencies fail closed. | `NOT_RUN` |
| Operations, recovery and incident evidence | `docs/operations/W07-BACKUP-RESTORE-RECOVERY.md`; `docs/operations/W07-UPGRADE-ROLLBACK-OPERATIONS.md`; `docs/operations/W07-MONITORING-INCIDENT-RESPONSE.md` | Owner-approved backup/restore, compatibility, rollback, readiness, alert, incident and recovery evidence is specified; destructive downgrade is never treated as production recovery. | `NOT_RUN` |
| Security/quality residuals | `docs/security/W07-SECURITY-QUALITY-CLOSURE.md` | W02-DEBT-01–04 remain individually owned and OPEN until their exact closure evidence is reviewed; prior P07-T01–T04 work receives no new points. | `NOT_RUN` |

The existing Flutter test files contain synthetic widget and contract cases;
the client deployment, deployment architecture, and operations records add
documentation-level acceptance specifications. No source path in this table
is evidence of execution or passing behavior.

## Final synthetic integration scenarios

The following cases define expected behavior for a future owner-authorized
synthetic integration run. They require isolated synthetic fixtures and fake or
injected service ports; they must not connect to customer sources or real
production services.

| ID | Scenario | Expected result | Evidence to retain | Status |
|---|---|---|---|---|
| W07-INT-API-01 | Request arrives without trusted principal/tenant scope. | Deny before service/query dispatch; no caller-selected tenant is accepted. | Case ID, exact SHA, synthetic principal setup, sanitized response and dispatch assertion. | `NOT_RUN` |
| W07-INT-API-02 | Required dashboard/semantic/metadata service is absent or unavailable. | Return the defined unavailable/fail-closed result; do not return synthetic production data or partial unauthorized content. | Injected dependency state, safe error code and no-dispatch evidence. | `NOT_RUN` |
| W07-INT-REV-03 | Dashboard, semantic, source or dataset revision changes between render and interaction/export. | Stale expected revision is rejected before execution; no mismatched lineage is returned. | Saved and requested synthetic revisions, denial/result and dispatch record. | `NOT_RUN` |
| W07-INT-TENANT-04 | A resource or source reference from another tenant is substituted. | Access is denied using server-derived scope; no cross-tenant data or detail leaks. | Two synthetic tenant principals/resources, response classification and safe audit reference. | `NOT_RUN` |
| W07-INT-LINEAGE-05 | KPI/chart/table response includes field-level provenance and freshness states. | Client renders only supported typed values and preserves exact model/dataset/source revisions, provenance and unavailable/null distinctions. | Fixture payload, expected revisions, rendered state and source mapping. | `NOT_RUN` |
| W07-INT-COMP-06 | Empty, KPI-only, multiple-chart, multiple-table, and mixed dashboard layouts are returned. | Each supported tile composes; unsupported actions such as ambiguous table export remain disabled. | Synthetic layout/view fixtures, tile map and interaction/export state. | `NOT_RUN` |
| W07-INT-EXPORT-07 | Export is requested for a table with a current server-bound revision. | Export bytes/metadata follow the unchanged semantic wire contract and exact lineage; unsafe or stale requests fail closed. | Request/response fixture, digest of synthetic output, revision and provenance. | `NOT_RUN` |
| W07-INT-LOCALE-08 | Same states are rendered under English and Arabic locale. | English-first wording remains available, Arabic layout uses RTL direction, and identifiers/numeric values follow the localization contract. | Locale, widget/layout capture, strings and direction assertions. | `NOT_RUN` |
| W07-INT-CONFIG-09 | Client environment profile, HTTPS endpoint, trust policy, or session provider is missing/invalid. | Client remains unavailable and does not fall back to synthetic mode; tenant IDs and secret values are never serialized. | Sanitized configuration fixture, unavailable state and request-capture assertion. | `NOT_RUN` |
| W07-INT-PACKAGE-10 | Candidate manifests are reconciled to the exact Python/pub locks and package digests. | Inventory reports exact package/version/license evidence and explicitly identifies unknown/conflicting metadata; it does not claim legal clearance or reproducibility without the authorized build evidence. | Source SHA, lock hashes, manifest diff and owner/legal resolution record. | `NOT_RUN` |
| W07-INT-DEPLOY-11 | A proposed on-prem/cloud/hybrid profile is missing an owner-approved dependency or support decision. | Profile is marked unsupported/unavailable; no cloud/vendor/analytics engine is implicitly selected. | Profile, dependency matrix, owner decision reference and fail-closed output. | `NOT_RUN` |
| W07-INT-OPS-12 | Backup/restore, upgrade/rollback, monitoring or incident procedure is proposed. | Review verifies owner, target, prerequisites, recovery evidence and limits before any operation; documentation alone does not satisfy operational proof. | Exact procedure revision, reviewer checklist and explicit `NOT_RUN` execution record. | `NOT_RUN` |
| W07-INT-HTTP-13 | Each dashboard JSON route receives valid arrays, enum/date/datetime/typed scalar values, exact decimals, duplicate keys and malformed/domain-invalid inputs. | JSON-mode validation preserves typed and decimal values, rejects ambiguity, returns safe stable errors, preserves OpenAPI schemas and semantic API compatibility. | Raw synthetic HTTP request/response, parsed typed values and OpenAPI excerpts. | `NOT_RUN` |
| W07-INT-VIS-14 | A saved chart names a semantic category dimension; a legacy chart is unbound; an interaction supplies authorized/unauthorized filters and drilldown. | Server resolves the bound dimension and category field, denies unbound charts and unauthorized context before dispatch, and leaves sibling tiles available. | Saved layout revision, synthetic semantic model, service dispatch record and rendered view. | `NOT_RUN` |
| W07-INT-EXPORT-15 | Export is requested from a current table page after applying filters/drilldown with a non-default page size and cursor. | Export uses the exact current dashboard revision, authorized selection, filters, drilldown and pagination context; lineage remains server-derived. | Synthetic page selection, service request/dispatch record, output lineage and cursor exclusion from artifact metadata. | `NOT_RUN` |
| W07-INT-WINDOWS-16 | Source runner/CMake inputs and Windows toolchain prerequisites are reviewed for the pinned Flutter SDK. | Runner inputs and version matrix are reviewable; no build is claimed while Windows archive/toolchain pins and owner authorization remain unresolved. | Runner source revision, CMake settings, prerequisite matrix and explicit build status. | `NOT_RUN` |

## Evidence review packet

For any later owner-authorized execution, reviewers should receive a packet
bound to one exact candidate integration SHA:

1. **Scope and environment:** approved case IDs, target profile, isolated
   synthetic fixture source, runtime/tool versions, configuration schema, and
   confirmation that no real tenant, source credentials, customer rows or
   production connection was used.
2. **Revision identity:** source ref/SHA, PR/base relationship, lockfile SHA,
   package/image digest if an artifact is produced, and the exact environment
   configuration revision with secret values redacted.
3. **Case outcomes:** per-case `PASS`, `FAIL`, `BLOCKED`, or `NOT_RUN`; the
   command or manual steps authorized and executed; sanitized output; runner
   version; timestamps; and linked artifact/checksum. A summary percentage
   without case-level evidence is insufficient.
4. **Security/privacy review:** no secrets, tenant identifiers, customer
   records, raw SQL parameters or source values in reports. Confirm tenant
   isolation, authorization, exact revision binding, lineage, audit behavior,
   English/Arabic rendering, and safe failure states from synthetic evidence.
5. **Operational evidence:** separate approved evidence for package licensing,
   deployment prerequisites, backup integrity and isolated restore, migration
   compatibility, rollback decision, readiness/alert routing, incident owner,
   and observed recovery point/time. These are not substitutes for application
   integration cases.
6. **Residuals and decisions:** enumerate open external dependencies, human
   owners, impact, decision references and closure evidence. W02-DEBT-01–04
   remain OPEN until each individual closure record is reviewed; selecting an
   analytical engine/provider requires explicit owner approval.
7. **Review and acceptance:** manager review must name the same exact
   integration SHA and linked evidence comment. Lead acceptance is separate
   and must remain unchanged until supplied for that exact SHA.

Reporting must keep implementation, test authoring, test execution, production
support, and lead acceptance as separate states. This plan is not an approval
to execute the listed cases. At this W07 checkpoint, all tests, builds,
deployments, operations, and owner acceptance remain `NOT_RUN` or pending as
applicable.

## W07 task and acceptance state

P08-T05-L01 is a documentation and evidence-plan deliverable. It does not
close any production deployment dependency or W02 operational debt. The
project target remains 900/1,000 implementation after all six authorized
leaves are reviewed; final acceptance remains 25/1,000 unless the lead records
separate exact-SHA acceptance. No W08 or final-readiness execution is included.
