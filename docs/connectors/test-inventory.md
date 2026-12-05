# W02 Connector Test Inventory

**Revision context:** source-reviewed connector implementation target
`85513aa6dfc1a9f7f1103bbf67915a67c1b1f112` on `integration/w02-connectors`.
This inventory revision is a documentation-only follow-on. W02 synthetic
authoring only. All connector test execution, test discovery, database/container
operations, builds, lint/typechecks, benchmarks, and CI remain **NOT_RUN**. The
inventory is based on source review, not a test runner or collection command.
These files do not establish engine or driver support.

The connector overview and extension rules are documented in
[`README.md`](README.md) and [`adding-an-adapter.md`](adding-an-adapter.md).

## Authored behavior cases

| File | Behavior covered by authored source | Execution |
|---|---|---|
| [`tests/connectors/test_contract.py`](../../tests/connectors/test_contract.py) | Connector contract version compatibility; omitted/explicit/default and invalid read-only identity values; typed structured requests and normalized metadata types; hard limit boundaries and result accounting; bounded pool settings; missing/unknown capabilities; stable normalized errors; async cancellation signal. | NOT_RUN |
| [`tests/connectors/test_source_lifecycle.py`](../../tests/connectors/test_source_lifecycle.py) | Tenant-qualified repository keys (including identical source IDs in different tenants); cross-tenant denial; authorized bind/rotation and fail-closed denied or unavailable credential authorization before mutation; revision-aware CAS conflicts; atomic sanitized mutation/audit behavior; audit records exclude credential references. | NOT_RUN |
| [`tests/connectors/test_postgresql.py`](../../tests/connectors/test_postgresql.py) | Fake-resolver/connection normalized metadata and structured row reads; schema-grant and exact-object discovery authorization; parameterized metadata selection; logical/native type and relation capability fields; bound values and identifier allowlists; raw SQL rejection; tenant/source/revision-bound credential resolution; foreign/revoked scope denial before resolution/open; stale revision denial before open; read-only transaction; deterministic key ordering and bounded paging; row/byte/deadline/concurrency ceilings; cancellation/close; sanitized driver/secret errors. | NOT_RUN |
| [`tests/connectors/test_sqlserver.py`](../../tests/connectors/test_sqlserver.py) | Typed fake-session row reads and normalized metadata discovery; bound values and identifier allowlists; raw SQL rejection; deterministic paging; schema/exact-object discovery grants; unsupported relations; row/byte/deadline/pool bounds; cancellation/close; stable errors and capability declarations. | NOT_RUN |
| [`tests/connectors/test_sqlserver_provider.py`](../../tests/connectors/test_sqlserver_provider.py) | Tenant/source/revision-bound credential authorization; cross-tenant and stale-revision denial before connection; TLS/read-only connection properties; scoped SELECT, broad/unapproved SELECT, server escalation and metadata-scope checks; exact-object metadata grants; metadata-only access; incremental byte bounds; in-flight cancellation; bounded connect timeout; slot retention through late close, verifier timeout, and delayed fetch completion. | NOT_RUN |
| [`tests/connectors/test_sqlserver_adversarial.py`](../../tests/connectors/test_sqlserver_adversarial.py) | Synthetic permission-denial mapping, cross-tenant configuration denial before persistence/audit, injection-shaped values bound as data, wrong schema/object and unsupported-capability denial, one-over row/byte limits, timeout/cancellation cleanup. | NOT_RUN |

The PostgreSQL adapter regression cases use in-memory fake resolver, credential
authorizer, connection, and cursor boundaries. Every read requires a trusted
tenant scope and source revision, checks credential authorization before secret
resolution, and passes tenant/source/revision/reference to the resolver for an
atomic current-ownership check. SQL fixtures are provisioning artifacts only
and are not invoked by these tests. Production repository and secret-manager
implementations are not present: durable CAS transactions, current membership
checks, credential ownership/revocation, and atomic secret resolution remain
production wiring requirements. Do not infer those guarantees from the
in-memory fake repository or fake resolver.

The PostgreSQL row-read suite also covers the global row-ceiling probe: an extra
source row beyond `max_rows` produces an explicit limit error rather than a
successful truncated result. This test is authored and NOT_RUN.

## PostgreSQL synthetic fixture scripts

- [`tests/connectors/fixtures/postgresql/setup.sql`](../../tests/connectors/fixtures/postgresql/setup.sql)
  defines synthetic accounts, orders, composite-key order lines, a nullable empty
  table, a denied-object probe, a view, and reserved/mixed-case identifiers.
- [`tests/connectors/fixtures/postgresql/seed.sql`](../../tests/connectors/fixtures/postgresql/seed.sql)
  inserts fabricated records, including an injection-shaped value used as data.
- [`tests/connectors/fixtures/postgresql/teardown.sql`](../../tests/connectors/fixtures/postgresql/teardown.sql)
  removes only the specifically named fixture view/tables, preserving schema and database.
- [`tests/connectors/fixtures/postgresql/README.md`](../../tests/connectors/fixtures/postgresql/README.md)
  records the required disposable-database guard and safe authored script order.

All fixture scripts are **NOT_RUN**. They contain no customer schema or credentials and
are guarded to require a disposable `dashboard_test_*` PostgreSQL database. The
`permission_probe` object must remain outside a source's allowlist/read grant in
any later authorized integration setup. No fixture database has been provisioned.

The PostgreSQL scripts set psql `ON_ERROR_STOP`, guard each file to a database
named `dashboard_test_<suffix>`, and provide only fixture-owned teardown. The
SQL Server scripts check every batch against a `dashboard_test_` name with a
non-empty suffix and remove only named fixture objects/role. These are authored
safety measures; no setup, seed or teardown script has been run.

SQL Server fixture and teardown details are documented in
[`tests/connectors/fixtures/sqlserver/README.md`](../../tests/connectors/fixtures/sqlserver/README.md).

## Remaining evidence and limits

- The proposed engine/version, driver/license and deployment matrix remains
  unapproved and unvalidated; see
  [`compatibility-matrix.md`](compatibility-matrix.md) and
  [`database-capability-design.md`](database-capability-design.md).
- Adapter fake-boundary tests cannot establish actual server/driver compatibility,
  permission grants, TLS behavior, source resource usage, or cancellation cleanup
  over a live protocol.
- Owner authorization is required for any later execution at an exact revision.
  Authored tests are not execution evidence, acceptance, or a support claim.
