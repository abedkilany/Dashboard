# W08-R19 synthetic runtime and Windows delivery

Status: **implementation plan / delivery blockers recorded; end-to-end launch
NOT RUN and not yet demonstrated**. This runbook is bounded to synthetic
development. It is not a production deployment recipe or a customer-data trial.

## Runtime truth at the W08-R19 starting revision

The Windows preview and the product runtime are separate paths:

| Path | Entry point / artifact | What it demonstrates | What it does not demonstrate |
| --- | --- | --- | --- |
| Product client | `apps/dashboard/lib/main.dart` | The app shell selects an explicitly unconfigured gateway. | API transport, authenticated session, dashboard API integration, or synthetic end-to-end use. It must stay unavailable until explicit runtime composition is supplied. |
| Portable preview | `apps/dashboard/lib/main_preview.dart` and `apps/dashboard/packaging/windows/package_preview.py` | A portable synthetic preview package can be assembled from an already-built release output and reviewed notice evidence. | A server-backed product, a Windows build from source, installer behavior, signing, or a production release. |
| API process | `src/dashboard_api/main.py` and `Dockerfile` | FastAPI process liveness at `/api/v1/health`. | Dashboard service composition, trusted identity/membership, metadata readiness, or analytics readiness. Dashboard routes fail closed if their service bundle is absent. |
| Local Compose | `compose.yaml` | A loopback-only API process and PostgreSQL container can be described for synthetic development. | The API does not consume the Compose database URL; Compose does not migrate the schema; DB health is not API readiness. |

The package manifest `apps/dashboard/packaging/windows/package.yaml` remains a
proposal. The checked-in Windows runner is source only. The Flutter SDK lock
identifies Flutter 3.50.2 / Dart 3.14.2, but the Windows SDK archive hash,
Windows toolchain versions, package identity, install policy, and signing
inputs are unresolved. No source build or package install is authorized by
this runbook.

## Synthetic deployment shape

The intended local topology is a Windows Flutter client connected to one
operator-configured API endpoint; the API owns identity, tenant scope, metadata,
and all source/analytics access. PostgreSQL is platform metadata only. Never
put a tenant identifier, session token, database URL, source credential, or
secret in the client package or configuration. Never point this setup at a
customer source or a shared database.

Before this shape can be started, the implementation must provide all of the
following on one reviewed integration SHA:

1. A concrete product entry point using an explicit API origin, real transport,
   selected session provider, and export sink. Invalid or absent configuration
   must visibly report unavailable and never switch to sample data.
2. A backend composition with a selected trusted authentication mechanism and
   server-derived tenant scope. Any synthetic development identity mechanism
   requires explicit design approval and strict local isolation; it must not
   impersonate or imply a production identity provider.
3. A configured metadata connection and explicit migration/bootstrap path.
   Database health, API liveness, and application readiness must be distinct.
4. A real authorized route through the server and persisted metadata for the
   reviewed synthetic fixture. A UI sample or mocked successful response is
   not end-to-end evidence.
5. A Windows-specific, operator-configured endpoint/session setup that can be
   exercised without embedding secrets or accepting invalid TLS.

These are implementation gates, not operator steps. Do not claim a runnable
client/API/metadata stack until each is supplied and reviewed. In particular,
`/api/v1/health` currently means process liveness only; it must not be treated
as dependency readiness.

## Windows operator sequence after the gates are implemented

The following is a proposed, **unexecuted** sequence. Exact commands and
configuration keys must match the concrete runtime composition delivered on
the target SHA; they must not be guessed from this document.

1. On a Windows x64 machine, provision the owner-approved Flutter SDK and
   matching Visual Studio C++ desktop workload, Windows SDK, and CMake. Record
   exact versions and archive hashes before building. The repository currently
   records source baselines but not the approved Windows SDK archive or full
   toolchain pins.
2. Prepare the local synthetic backend and PostgreSQL metadata service using
   the reviewed development-only configuration. Bind ports to loopback. Keep
   secrets in a local ignored secret store/file and pass only opaque
   references where a runtime requires them. Do not copy configuration into
   the client package.
3. Apply the reviewed migrations with the dedicated migrator identity. Start
   the API only after required dependencies are ready. Confirm separate
   liveness and readiness signals; a healthy Postgres process alone is not
   sufficient.
4. Configure the Windows client explicitly with the approved HTTPS API origin
   and selected session-provider reference. Confirm the server supplies the
   tenant scope. Do not relax certificate validation or use a client-selected
   tenant.
5. Build the product entry point on Windows only after an owner-authorized
   exact source revision and build scope. Keep generated build output outside
   source control. Do not execute tests, Actions, or other validation as part
   of this sequence without separate owner authorization.
6. Launch the app and follow a reviewed synthetic fixture through source setup
   or discovery, approved mapping, KPI/dashboard configuration, API-backed
   visualization, and export. Record each unavailable capability as a
   blocker; do not replace it with fabricated data or a successful mock.
7. For a distributable artifact, first resolve package identity/version,
   Windows SDK/toolchain pins, install/upgrade/uninstall policy, signing, and
   complete dependency plus SDK notices. Run the packaging workflow only on
   an owner-authorized build output and exact approved notice evidence.

## Windows notices and artifact boundary

`apps/dashboard/packaging/windows/package_preview.py` validates the expected
portable preview output set, preserves the Flutter `NOTICES.Z`, records file
hashes, and requires the reviewed notice hash before it emits a ZIP. It is
preview packaging logic, not a source builder or installer. Its existing
preview metadata sets `runtime_launch` to `NOT_RUN` and `production_release`
to `false`; those statuses must not be upgraded by a compile or package step.

For any later Windows distribution, the exact `pubspec.lock`, Flutter SDK
notices, generated `NOTICES.Z`, Material Icons attribution, package contents,
and SHA-256 manifest must be tied to the same reviewed source SHA. The current
package proposal still marks the Windows SDK notice bundle and dependency
license inventory unavailable and distribution blocked pending legal review
and notices. Never remove or rewrite upstream notices, bundle secrets, or
publish an unsigned preview as a commercial release.

## Current status and evidence

- Integrated source snapshot: `integration/w08-final-readiness` at
  `e7785367f67b7a3925d8ed636c5c230f6b55d798`. The Flutter entrypoint now
  exposes an explicit API-origin setup state and a concrete HTTP transport
  primitive, but no authentication provider is selected or connected, so the
  product gateway remains unconfigured. Backend auth and service ports plus a
  durable subject-membership store/migration exist, but the default FastAPI
  app remains liveness-only and Compose still does not configure the runtime.
- No auth/session provider, secret-reference service, semantic/KPI repository,
  analytics engine, dashboard service adapters, or Windows export sink is
  selected and wired. Schema discovery/mapping, KPI editing, and dashboard
  builder management are not available as complete client workflows.
- Product runtime launch: **NOT RUN**.
- API-to-metadata readiness: **not implemented**; migration 0003 is authored
  but not applied, and Compose does not wire a DB URL or migration bootstrap.
- Synthetic server-backed E2E fixture: **not available**.
- Windows source build, installation, upgrade, signature, and package launch:
  **NOT RUN**.
- Tests, Actions, builds, migrations, and Windows installation: **NOT RUN**.
- No live source, customer data, customer credentials, or production identity
  provider is used or claimed.

Manager integration must replace these starting-revision statements with
reviewed source evidence when the corresponding implementation is delivered;
it must preserve every `NOT_RUN` status until authorized execution evidence
exists.
