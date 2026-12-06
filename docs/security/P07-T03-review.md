# P07-T03-L01 — Secrets, audit, and input threat review

**Scope:** DASHBOARD-DEV-v1, P07-T03-L01 (20 points); secret references, auditability, safe errors/logging, and public-repository/input threats. Dependencies are P02-T02-L01 and P01-T07-L01. This review records source-level evidence only; it is not a runtime security assessment or acceptance claim.

## Assets and trust boundaries

| Asset or boundary | Threat | Current source control and review evidence | Residual condition |
|---|---|---|---|
| Source credentials | Raw credentials enter client, metadata, repository, audit, logs, or errors | `SourceIdentity` accepts a constrained `secret://` reference, not a connection URL or extra password field (`src/dashboard_api/connectors/contract.py`). Lifecycle policy binds and rotates references through a tenant/source/action authorizer. Audit events carry actor, tenant, source ID, action, and revision, and omit the reference (`source_lifecycle.py`; synthetic lifecycle specifications). | No concrete secret-store adapter or credential resolver is implemented here. Deployment secret storage, encryption, rotation/revocation, and access policy remain deployment-specific and require review before use.
| Lifecycle audit | Missing or misleading attribution; reference or source data in the audit record | Lifecycle mutations construct an allowlisted `SourceAuditEvent`; repository ports require configuration and event persistence to be atomic and tenant-qualified. Create/update/rotation/delete and conflict behavior have synthetic tests in `tests/connectors/test_source_lifecycle.py`. | There is no durable audit repository, append-only enforcement, retention/export policy, or clock synchronization implementation in this leaf. The in-memory test store proves only its own test behavior.
| Connector/storage failures | Driver or storage diagnostics expose credentials or host details through public errors or traceback logging | Lifecycle failures return fixed safe messages. Lookup and mutation wrappers suppress lower-level exception chains (`source_lifecycle.py`). API errors use stable codes and correlation IDs without diagnostic text (`errors.py`, `main.py`; `tests/test_api_contract.py`). | A future logging integration must not log exception objects/tracebacks containing raw diagnostics. No production logging pipeline, redaction filter, or log-access policy exists in the inspected implementation.
| Public repository and contributor inputs | Credentials/customer material committed or attacker-controlled workflow, package, file, or generated content | Security/deployment contract treats public inputs as untrusted, requires synthetic fixtures, workflow review and least-privilege tokens (`docs/architecture/SECURITY-DEPLOYMENT.md`). Repository policy excludes secrets and customer data. | This review does not run a secret scanner or audit repository-host settings. Main protection and environment reviewer configuration remain external controls; see `docs/CI-TEST-AUTHORIZATION.md` for previously recorded limits.
| Request and source metadata | Credential-like payloads, oversized or malformed identifiers, diagnostic reflection | Pydantic contracts reject non-reference credentials and forbid unknown fields. API validation and unexpected-error handlers omit request contents and internal detail. | API authentication and production identity composition are not supplied by these source-level contracts. Continue fail-closed integration review before exposing source lifecycle operations.

## Threat scenarios and dispositions

1. **A caller submits a connection string as `secret_ref`.** The reference grammar rejects URL credentials; the lifecycle rotation path maps malformed values to a fixed error without propagating validation details. Synthetic cases cover raw connection URLs and password-like values.
2. **A caller binds a valid-looking reference owned by another tenant or a revoked reference.** Syntax alone grants no access. The lifecycle asks the trusted authorizer with tenant, source, reference, and `BIND`; denial or authorizer failure prevents mutation and audit append. The concrete authorizer must check current membership, ownership, and revocation.
3. **A stale or concurrent mutation writes an audit event without its configuration change.** The persistence port specifies revision comparison and atomic configuration/audit mutation. The synthetic CAS cases cover revision conflict and repository failure. A production repository still needs implementation and its own transaction tests.
4. **A repository exception contains a synthetic credential or connection diagnostic.** Lifecycle wrappers now suppress exception chaining for lookup/mutation failures, preventing default traceback formatting from showing the underlying diagnostic. Regression tests assert the fixed outward message, suppressed context, and absence of mutation on failure. Callers must still avoid independently logging raw adapter exceptions before this boundary.
5. **Public API validation or unexpected failure reflects submitted values or internal diagnostics.** Existing API specifications require stable error codes, empty validation parameters, request correlation, and no exception text in the response. These tests remain authored-only.
6. **A public contribution changes workflows or fixtures to expose deployment credentials.** Security guidance requires review of public PR/workflow/dependency changes and denies deployment secrets to fork builds. These are repository-host and CI configuration controls, not guarantees made by this code review.

## Synthetic test coverage

| Behavior | Source-level test evidence | Execution |
|---|---|---|
| Opaque reference shape, no raw URL credentials or extra password field | `tests/connectors/test_contract.py::test_source_identity_keeps_credentials_as_opaque_secret_reference` | NOT_RUN |
| Tenant-bound bind/rotation authorization, fail-closed authorization, allowlisted audit payload, atomic lifecycle outcomes | `tests/connectors/test_source_lifecycle.py` lifecycle cases | NOT_RUN |
| Sanitized lookup/mutation exception boundaries | `test_repository_diagnostic_is_not_exposed_through_lifecycle_error_chain`; `test_lookup_diagnostic_is_not_exposed_through_lifecycle_error_chain` | NOT_RUN |
| Request validation and unexpected HTTP errors omit submitted values/diagnostics | `tests/test_api_contract.py` validation and unexpected-error cases | NOT_RUN |

All fixtures and sentinel values are synthetic. No tests, test discovery, CI, build, lint, typecheck, benchmark, database, or source operation was run for this review.

## Findings and remaining risk

- The source contracts provide useful boundaries for opaque references, tenant-aware authorization, allowlisted audit metadata, and stable public errors. They do not prove a particular deployment secret store is safe or that a future logger redacts values.
- Do not persist raw secret material in metadata. Resolve references only after rechecking trusted tenant, source, revision, binding, and revocation state. Keep the resolution capability server-side and out of client DTOs.
- Production logging must use allowlisted structured fields and avoid exception-chain serialization at boundaries that may receive driver diagnostics. Keep audit records separate from operational logs, restrict access, and set retention/deletion/export rules per deployment.
- Before production use, review a concrete secret backend, durable atomic audit repository, API authentication composition, log pipeline, CI secret isolation, and incident/revocation process. These are unresolved implementation/deployment prerequisites, not claimed complete by this leaf.
- W02-DEBT-01–04 remain OPEN. No analytics engine, durable secret backend, or production source system is selected or introduced here.
