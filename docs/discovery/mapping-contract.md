# Source-to-platform mapping contract v1

Status: design contract for `P03-T02-L01`; no mapping implementation is authorized by this artifact. It depends on integrated and reviewed `P03-T01-L01` discovery and `P01-T05-L01` metadata persistence. This contract does not claim either dependency is integrated. Synthetic identifiers and values only.

## Version and boundary

Contract ID: `dashboard.mapping/v1`. A mapping relates one tenant-owned source field identity to one platform semantic target. The source identity is the tuple `(tenant_id, source_id, source_revision, discovered_object_id, discovered_field_id)`. IDs are opaque stable identifiers, never user-provided SQL fragments. A source revision identifies the connector configuration/authorized source instance revision, not a row snapshot. Mapping records also bind to a canonical schema fingerprint calculated from the discovered object/field metadata used at authoring time. Fingerprints exclude row values and secrets; canonicalization and algorithm/version must be recorded with the fingerprint.

Every mapping is an immutable revision. Minimum fields: mapping ID, tenant/source/source revision, discovered object and field IDs, schema fingerprint and fingerprint format, platform target ID, method (`manual` or `ai_suggested`), current decision state, creator, timestamps, and provenance. Provenance for a suggestion includes provider/model identifier if supplied, request/template version, suggestion ID, and the exact metadata-only input fingerprint. It must not include credentials or source row values. A revision is never edited in place; changes create a new revision with a parent revision reference. Audit events record creation, suggestion receipt, approval, rejection, supersession, and authorization failures without storing secrets or row data.

## Decision state and transitions

States are `draft`, `suggested`, `approved`, `rejected`, and `superseded`. A manual mapping begins `draft`; an AI-assisted candidate begins `suggested`. Both are untrusted and non-effective until a specifically authorized tenant user or owner explicitly approves that exact immutable revision. Approval records the actor, role, tenant, revision ID, schema fingerprint, decision time, and optimistic concurrency token. Rejection records the same identity plus an optional sanitized reason code. Suggestions cannot transition directly to effective status. There is no automatic approval, confidence threshold approval, bulk implicit approval, or approval inherited from another revision.

Only `draft` or `suggested` may be approved or rejected. `approved` may be superseded only by creating a new revision; its historical decision remains immutable. A rejected revision remains rejected. A schema/source revision mismatch makes the mapping stale/non-effective pending reconciliation; it does not silently rewrite, rebind, or approve it. The precise persisted representation of staleness belongs to implementation, but effective use must fail closed. Repeated identical decisions are idempotent only when the request supplies the same decision and concurrency token; conflicting/replayed stale decisions fail with a stable conflict outcome and no partial write.

## Authorization, isolation, and compare-and-swap

All reads and writes are scoped to authenticated tenant context. The server derives tenant identity from authorization context and verifies ownership of the source, source revision, mapping, and requested platform target. Caller-supplied tenant IDs are consistency checks only, never authority. Cross-tenant access is denied before metadata persistence or external suggestion service invocation. A user may act only within granted tenant roles; owner approval is explicit and auditable.

Every state-changing operation uses compare-and-swap against the expected current revision and state token. Concurrent decisions yield exactly one successful transition; the loser receives a conflict and cannot overwrite or append an audit success event. Approval must re-check tenant/source authorization and schema fingerprint at commit time. Persistence of the revision, decision and audit record is atomic. Failed validation, stale token, revoked authorization, or storage failure leaves prior state unchanged.

## AI suggestion security and provider boundary

AI-assisted suggestions are optional drafts only. Provider/model/dependency adoption is outside this contract and requires separate review/authorization. Until an approved provider integration exists, callers may submit synthetic suggestion envelopes to the model boundary in tests; no live provider is implied. The system must never send source rows, sample values, credentials, connection strings, secret-bearing configuration, or unfiltered source metadata to an external service. The only permissible future suggestion input is an explicitly minimized metadata allowlist (synthetic or approved non-sensitive schema labels/types/relationships), with tenant authorization, redaction, purpose and destination enforced before dispatch. If that allowlist cannot be proven safe, fail closed and do not dispatch.

Provider output is untrusted data: validate shape, size and candidate target IDs against the current tenant's authorized schema and semantic catalog. Treat prompt-like field labels and output strings as data, not instructions. Invalid, unknown, cross-tenant, oversized, or malformed candidates are rejected; they never mutate mappings. Provider failure creates no approved mapping. Logs and audit events contain safe identifiers and outcome codes only.

## Required behavioral scenarios (test design)

The authored test vectors are in [`../../tests/discovery/test_mapping_contract.py`](../../tests/discovery/test_mapping_contract.py). They define the future implementation checks; this design task does not introduce a runtime API or executable mapping behavior.

Positive cases: a manual draft can be explicitly approved by an authorized user; a suggestion is stored with provenance as `suggested`; an authorized user can approve that exact suggestion; an edit creates a new immutable child revision; a correctly scoped request preserves source/schema identity and an audit record.

Negative/security cases: suggestion receipt never grants approval; an unauthorized role cannot approve/reject; tenant A cannot inspect or decide tenant B's source/mapping/target; caller-supplied tenant mismatch fails; rows, secrets, or unallowlisted metadata are refused before provider dispatch; malformed or cross-tenant provider candidates cannot persist; stale source/schema or decision token cannot be approved; storage failure cannot leave a partial decision; raw reason/output strings cannot inject instructions or enter unsafe logs.

Boundary cases: empty and maximum supported metadata envelopes; one-over-size envelope; duplicate decision retry with same token; conflicting duplicate decision; simultaneous approve/reject race; schema fingerprint changes between draft and commit; source revision changes; zero candidates, ambiguous candidates, and unsupported target; unicode and prompt-shaped labels; provider timeout/invalid response. Missing source values remain outside mapping semantics and must not be inferred as zero.

## Dependency-gated implementation plan and risks

1. Keep this contract and test vectors as design-only until `P03-T01-L01` and `P01-T05-L01` are integrated and manager-reviewed. Confirm their stable source/object/field IDs, schema fingerprint inputs, tenant persistence and atomic audit/CAS capabilities before defining interfaces.
2. Then propose a typed mapping model and persistence/API boundary compatible with those accepted interfaces. Review authorization, transaction atomicity, immutable revisioning, and fingerprint canonicalization before implementation.
3. Implement manual mapping and approval first; prove state transitions and tenant isolation using the authored cases. Keep suggestion creation inert until a separately approved provider boundary and data-minimization review exist.
4. Add suggestion envelope validation/provenance without adopting an external provider, model, or dependency. Re-review adversarial tests and document implementation deviations through versioned contract change control.

Risks to resolve at the dependency gate: discovery may not yet expose stable field identities or a canonical fingerprint; metadata persistence may lack atomic compare-and-swap/audit transactions; authorization role semantics may differ from this contract. Any mismatch requires an explicit contract revision before implementation. No Phase 04 work is included.

Tests: authored only; **NOT_RUN**. No discovery, build, lint, typecheck, benchmark, CI, database, or container operation was performed.
