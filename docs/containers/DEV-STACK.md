# Synthetic Docker development stack

This Compose baseline starts the FastAPI process and an isolated PostgreSQL
metadata database. It is for synthetic local development only. It contains no
customer configuration, data, credentials, or network exposure beyond the
local host.

## Pinned inputs

The image references use immutable OCI index digests observed from the
upstream registries on 2026-12-04. Compose selects `linux/amd64` explicitly.
The image tags are retained for human identification; the digest is the
content pin.

| Input | Reference | Resolution |
| --- | --- | --- |
| Python runtime | `python:3.12.11-slim-bookworm` | `sha256:519591d6871b7bc437060736b9f7456b8731f1499a57e22e6c285135ae657bf7` |
| uv lock installer | `ghcr.io/astral-sh/uv:0.8.22` | `sha256:9874eb7afe5ca16c363fe80b294fe700e460df29a55532bbfea234a0f12eddb1` |
| PostgreSQL | `postgres:17.6-bookworm` | `sha256:f3bd19c606e442c3d7bdfa8002e03fe260a1023351e0ea4598032022b68dd6e3` |
| Python packages | `uv.lock` | Exact versions and package hashes; `uv sync --frozen --no-dev` |

`uvicorn==0.34.0` is pinned as the API server dependency so the container
starts from the existing FastAPI application. The lock is resolved from
`pyproject.toml`; runtime package installation verifies hashes recorded in
`uv.lock`. No operating-system packages are installed during the image build.

The host Docker Engine and Compose CLI are external prerequisites, not
container image inputs. The smoke-test toolchain is pinned to Docker Engine
`29.10.1` (official Moby release
[`docker-v29.10.1`](https://github.com/moby/moby/releases/tag/docker-v29.10.1))
and Docker Compose `5.8.1` (official Compose release
[`v5.8.1`](https://github.com/docker/compose/releases/tag/v5.8.1)), observed
on 2026-12-04. The release references identify exact versions; this task did
not install or validate either binary. Use those exact versions for the
authorized smoke specification rather than substituting a floating channel.
`linux/amd64` on another host architecture may require emulation and has not
been exercised.

## Configuration and secret boundary

Copy `.env.example` to an ignored local `.env`. It contains only synthetic
ports and a path to a local secret file. Create that file locally under
`.secrets/`; neither its value nor the directory is tracked or copied into the
image. The Postgres bootstrap superuser reads its password through Compose's
file-backed secret at `/run/secrets/postgres_admin_password`. The secret value
is not present in Compose environment variables, `.env.example`, source, or
the API container. Do not use a customer credential in this development stack.

The Postgres bootstrap login is a synthetic development superuser because the
official image requires an initialization user. `db/roles.sql` creates the
separate `dashboard_migrator` and `dashboard_app` NOLOGIN roles from T05, but
this baseline does not create deployment LOGIN principals or wire a database
URL into the API. Migration execution is not automated by Compose. Migration
`0003_subject_memberships` adds current tenant membership rows behind forced
RLS; only the migrator role can provision them, while the app role can perform
the tenant-and-subject-scoped read used after a trusted authenticator has
verified a principal. No identity provider or bootstrap subject is supplied.

Postgres stores data in the project-scoped named volume
`dashboard_postgres_data`; it is intended only for synthetic development
state. The database initializer runs only when that volume is first created.
Do not point this configuration at real or shared data.

## Health and readiness boundary

- The `db` healthcheck runs `pg_isready` against the configured local database.
  A healthy result means the PostgreSQL server accepts connections; it does
  not prove that migrations or application queries are ready.
- `api` depends on `db` with `condition: service_healthy`, so initial Compose
  startup waits for the database healthcheck before starting the API.
- The API healthcheck calls `/api/v1/health`. That route is explicitly a
  process-liveness check and does not probe Postgres.
- If Postgres becomes unhealthy after the API starts, Compose marks the DB
  unhealthy but the API liveness check may remain healthy. This stack has no
  application readiness endpoint or ongoing dependency-health propagation.

Both published ports bind to `127.0.0.1`. The API receives only non-secret
`APP_` settings. Database credentials are not passed to the API until a
separate, reviewed runtime-connection design exists. The API source now accepts
explicit service and trusted-authentication adapters, but this Compose stack
does not provide them. Protected routes remain unavailable without the trusted
authenticator, membership store, semantic service, and dashboard service
bundle. This is still not a usable end-to-end runtime.

## Usage boundary

Commands for an eventual authorized smoke run are specified in
[SMOKE-TEST-SPEC.md](SMOKE-TEST-SPEC.md). No image build, container start,
container health observation, test, or validation was run for this delivery.
