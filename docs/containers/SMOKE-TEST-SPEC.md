# Docker baseline smoke-test specification

Authored specification only. These steps were not executed. Owner authorization
is required before any build, container startup, smoke check, or other
validation. Use a disposable project name and synthetic-only data.

## Preparation

1. Use the pinned Docker Engine `29.10.1` and Docker Compose `5.8.1` versions
   recorded in [DEV-STACK.md](DEV-STACK.md). Confirm the host can use the
   pinned `linux/amd64` images; do not substitute a floating toolchain.
2. Copy `.env.example` to `.env`; create a local `.secrets/` directory and a
   synthetic development password file with owner-only permissions. Never put
   the password in `.env`, a command argument, this repository, logs, or issue
   comments.
3. Use a fresh disposable Compose project so the named database volume is
   isolated. Do not use or import real data.

## Cases

| ID | Behavior | Procedure | Expected evidence |
| --- | --- | --- | --- |
| C1 | Pinned configuration and external secret reference | Inspect the resolved Compose model and Dockerfile source before startup. | PostgreSQL image, Python base image and uv image use the exact recorded SHA-256 digests; API dependencies install from `uv.lock` in frozen mode; Compose secret source is a local file path; no secret value is in environment config. |
| C2 | Database readiness | Start the disposable stack and inspect `db` container health. | `pg_isready` succeeds only after PostgreSQL accepts connections; the read-only `db/roles.sql` initializer creates the T05 NOLOGIN group roles on a fresh volume. |
| C3 | API liveness after database readiness | Observe Compose startup ordering, then request `http://127.0.0.1:${DASHBOARD_API_PORT}/api/v1/health`. | API starts only after `db` reports healthy; API reports HTTP 200 and `{"status":"ok"}`. This is process liveness, not proof of a working database connection. |
| C4 | Startup dependency failure | Use `tests/containers/compose-db-unhealthy.override.yaml` with a fresh disposable project so the DB healthcheck fails. Request startup of the API service. | Compose reports the DB dependency as unhealthy and does not start the API service. Record the exact CLI error and cleanup the disposable project. |
| C5 | Secret and network boundary | Inspect API container environment and published ports; inspect the DB secret mount metadata without printing its contents. | API contains no database password or URL; the password is delivered only as a file-backed Postgres secret; API and Postgres host ports bind only to loopback. |
| C6 | Ongoing dependency-health limitation | After successful startup, make the disposable DB unhealthy while leaving the API process alive. | Compose reports DB unhealthy; API liveness may remain healthy because no application readiness/dependency probe exists. Treat this as the documented current boundary, not end-to-end readiness. |

## Suggested command sequence (not run)

```sh
docker compose --project-name dashboard-smoke up --build -d
docker compose --project-name dashboard-smoke ps
curl --fail --silent --show-error "http://127.0.0.1:${DASHBOARD_API_PORT:-8000}/api/v1/health"
docker compose --project-name dashboard-smoke down --volumes
```

For C4, add `-f tests/containers/compose-db-unhealthy.override.yaml` to the
Compose commands and use a different disposable project name. The override
exists only to exercise Compose's startup dependency gate; it is not part of
the default stack. Cleanup commands must target only the disposable synthetic
project and volume.

This specification does not authorize execution. Results remain `NOT_RUN`
until the owner grants scoped authorization for an exact revision and run.
