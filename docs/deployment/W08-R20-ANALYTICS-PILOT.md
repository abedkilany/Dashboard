# R20 isolated synthetic analytics pilot

Status: implementation inputs only; no databases were provisioned, migrations
were not run, and no API or readiness checks were executed. PostgreSQL 17.6 is
used for a separate metadata database, a separate analytical database, and a
separate synthetic source database. The three development servers may share a
pinned image but have distinct databases, roles, volumes, and loopback ports.

## Synthetic source and expected values

`db/synthetic-source/001_orders.sql` seeds `public.orders` in
`dashboard_synthetic_source`. The registered source handle is
`synthetic-postgres`; the dataset handle is the tenant/source/revision-scoped
catalog object ID returned by exact discovery of `public.orders` (a `cat2_…`
identifier), not a user-entered alias. The dataset revision is derived from
the approved mapping revisions. This fixture contains
three fictional orders. Expected KPIs are `COUNT(order_id) = 3` and
`SUM(amount) = 250.00`; the north-region total is `170.00` and south-region
total is `80.00`. These expectations are test inputs, not executed evidence.
The source role `dashboard_source_reader` is NOLOGIN and SELECT-only; an
operator-provisioned login receives membership only after secret provisioning.

## Secrets and roles

Create unique local secret files under `.secrets/` for
`postgres-admin-password`, `analytics-admin-password`, and
`source-admin-password`; use restrictive file permissions and never commit
them. Provision a stable, random analytics cursor signing key (at least 32
bytes) as an operator-managed file. For a local isolated pilot, `.secrets/` is
ignored by Git; an example provisioning command writes key material only to
that restricted file and does not print it:

```sh
mkdir -p .secrets
chmod 700 .secrets
umask 077
openssl rand -base64 48 > .secrets/analytics-cursor-key
chmod 600 .secrets/analytics-cursor-key
export DASHBOARD_ANALYTICS_CURSOR_KEY_FILE="$PWD/.secrets/analytics-cursor-key"
```

For deployments, use the secret manager's mounted file path instead. The
Compose overlay mounts this file read-only at
`/run/secrets/analytics-cursor-key` and sets
`APP_ANALYTICS_CURSOR_KEY_FILE` to that path. Keep the key stable across API
restarts; rotating it invalidates outstanding analytics query cursors. Never
commit key contents. Create a restricted server-only secret directory for
source credentials and set `DASHBOARD_SOURCE_SECRET_DIR` to it. The Compose overlay requires
operator-supplied `APP_METADATA_DATABASE_URL` and
`APP_ANALYTICS_DATABASE_URL` values; both use
`postgresql+psycopg://` and dedicated non-owner logins. Metadata and analytics
migrators are distinct from runtime logins. Source credentials are resolved
from mounted server-only secret files through `APP_SOURCE_SECRET_ROOT` and the
tenant/source/revision-bound resolver; the client receives only an opaque
reference.

After the role init scripts have created their NOLOGIN groups, provision
individual logins interactively on the matching database host. Add each
generated login to exactly one group (`dashboard_app`,
`dashboard_migrator`, `dashboard_analytics_app`,
`dashboard_analytics_migrator`, or `dashboard_source_reader`) and set its
password through `psql`'s interactive `\\password` command. Do not put a
password in SQL files, shell history, Compose interpolation, or this repository.
Only the source login belongs to `dashboard_source_reader`; metadata and
analytics roles are physically separate.

## Later owner-authorized setup commands

These commands are prepared for a suitable isolated Linux test host. Do not
run them until the owner authorizes migration/build/launch scope and provides
the operator-controlled secret mounts:

```sh
docker compose -f compose.yaml -f compose.r20.yaml up -d db analytics_db source_db
docker compose -f compose.yaml -f compose.r20.yaml --profile migrations run --rm metadata_migrator
docker compose -f compose.yaml -f compose.r20.yaml --profile migrations run --rm analytics_migrator
docker compose -f compose.yaml -f compose.r20.yaml up -d api
curl --fail http://127.0.0.1:8000/api/v1/ready
docker compose -f compose.yaml -f compose.r20.yaml stop api
docker compose -f compose.yaml -f compose.r20.yaml down
```

The required `APP_*_DATABASE_URL` variables above are supplied by the operator
secret manager; do not put actual URLs in shell history, checked-in files, or
logs. Set `DASHBOARD_ANALYTICS_CURSOR_KEY_FILE` to the operator-managed key
file path before starting Compose, alongside `DASHBOARD_SOURCE_SECRET_DIR`.
The explicit `migrations` profile uses separate migrator logins and does
not share the metadata and analytics Alembic histories.
The metadata migration command targets the existing `migrations/` Alembic
history, while the analytics command targets independent `analytics_migrations/`
and `dashboard_analytics_migrations.alembic_version` state. The API Compose
healthcheck uses `/api/v1/ready`, which must report dependency readiness after
manager-owned runtime wiring; `/api/v1/health` remains process liveness. Do not
use the API container's development image build as Windows client packaging
evidence.

## Windows client delivery

The Windows app targets an existing operator-controlled HTTPS deployment (or
literal loopback during a same-host synthetic trial). It does not bundle
PostgreSQL, source credentials, Python, or Flutter. Install the published
Flutter `file_selector` package, use its Windows save dialog, then package
using the repository's Windows collection tooling after owner-authorized
dependency lock, license review, and build. No binary is produced by this
mission. Windows end-to-end readiness remains dependent on backend host/TLS,
complete API composition, licensed lock evidence, and an authorized build.
