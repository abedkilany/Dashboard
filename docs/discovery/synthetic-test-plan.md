# P03-T05 synthetic test plan

Status: authored test specifications; NOT_RUN. Scope: P03-T05-L01, an integration evidence plan dependent on P03-T01–T04. Do not implement or exercise end-to-end behavior until all four hard dependencies are delivered and reviewed. All records here are fabricated and stable; fixture seed and expected outcomes are versioned in `tests/discovery/fixtures/manifest.json`.

## Test matrix

| Case | T behavior | Authored regression and expected result |
|---|---|---|
| DISC-01 | T01 discovery | Enumerate the fixture schema with deterministic object ordering and stable metadata; no source values appear in schema-only output. |
| DISC-02 | T01 paging/filter | Page size 1 then continuation yields each object once; filter match and no-match are deterministic; reject page size 1001. |
| DISC-03 | T01 resource bounds | Synthetic 10,001-row request is capped at 10,000; payload exactly 10 MiB is accepted by the cap and payload over 10 MiB fails closed; a request deadline at 10s returns timeout and releases/cancels work. These assert limits, they do not measure performance. |
| DISC-04 | T01 grant separation | A row-read allowlist without a metadata-discovery grant is denied before source access; row permission alone must not grant catalog visibility. |
| DISC-05 | T01 exact object filter | Under a schema-wide metadata grant, requesting one exact object returns only that object, not every object in the schema. |
| DISC-06 | T01 unsupported versus absent | Within the enumerated catalog surface, an explicitly granted PostgreSQL sequence (`relkind=S`) or SQL Server sequence (`sys.objects.type=SO`) or synonym (`sys.objects.type=SN`) is reported as unsupported. An exact lookup with no matching row is absent only within that enumerated surface. Other excluded object kinds are out of scope and their omission is not evidence of absence; this case does not claim coverage for them. |
| DISC-07 | T01 continuation scope | Replay a continuation under another tenant, source, source revision, or filter is rejected; every continuation rechecks current metadata grants and fails closed after grant revocation. |
| MAP-01 | T02 approval | Proposed mapping is inactive until explicit authorized approval; approved version is auditable and revisioned. |
| MAP-02 | T02 action authorization | Missing or revoked server-side `mapping.approve` / `mapping.reject` grants deny the requested action with stable outcomes; caller-supplied owner/editor labels alone never authorize. For any actor granted the action, recheck the exact subject, tenant, source/revision, mapping/revision, target, and action at commit; tuple mismatch denies without mutation or success audit. |
| REC-01 | T03 reconciliation | Missing, changed, ambiguous, unavailable, null, and numeric zero remain distinct; no inferred business meaning from names. |
| REC-02 | T03 revision/drift | Same revision is idempotent; stale revision conflicts; changed source schema marks mapping stale and blocks use pending review/reapproval. |
| LIN-01 | T04 lineage | Mapping records source object/column, discovery revision, mapping revision and approval provenance; drift impact identifies affected derived fields. |
| SEC-01 | T01–T04 boundaries | Tenant A cannot list/read/approve Tenant B discovery or mapping objects, including guessed IDs and continuation tokens; metadata grants and row policy deny unauthorized objects/rows. Tests distinguish unsupported from absent metadata and missing from numeric zero; no automatic approval or cross-tenant leakage. |
| E2E-01 | T01–T04 integration | After dependencies reviewed: discover fixture, propose mapping, have an actor with an authoritative `mapping.approve` grant approve the exact revision, reconcile, inspect lineage; assert the full revision/provenance chain, commit-time action/resource recheck, and no source writes. Role labels such as owner/editor alone do not authorize. |
| E2E-02 | T01–T04 failures | Inject schema drift between discovery and approval, then stale revision and unavailable source; fail closed, preserve prior approved version and expose stable status. |

For each case assert stable response codes, tenant scope, audit fields, bounded output and cleanup. Fixtures are synthetic and deterministic, with no driver or external service. Cases specify authored regressions; execution status remains NOT_RUN pending personal owner authorization for the exact revision and scope. No benchmark targets are measured here.
