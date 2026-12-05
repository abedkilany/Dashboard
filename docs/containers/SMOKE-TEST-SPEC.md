# Docker baseline smoke-test specification

Authored specification only. These steps were not executed. Owner authorization
is required before any build, container startup, smoke check, or other
validation. Use a disposable project name and synthetic-only data.

The guarded proposal target is the integrated code/test SHA
`be8347a2db060a9ddbcf00b72ba10aba4cb7d50f`. The pre-W3 source snapshot was
`d44284269262c1c5fef82e8dd03d29f14ee0d48a`. The harness checks the generated
healthy and unhealthy Compose project names for existing containers, volumes,
and networks by Compose project label before it takes cleanup ownership or
starts either project. Any collision aborts before `up`; cleanup is restricted
to resources created by the current invocation.

## Preparation

1. Use the pinned Docker Engine `29.10.1` and Docker Compose `5.8.1` versions
   recorded in [DEV-STACK.md](DEV-STACK.md). Use a dedicated local disposable
   Docker context; never point the CLI at a shared, remote, or production daemon.
   Confirm the host can use the pinned `linux/amd64` images; do not substitute
   a floating toolchain.
2. The runner creates a temporary synthetic environment file and password
   file outside the repository with restrictive permissions. Never put a
   password in an environment value, command argument, repository file, log,
   or issue comment.
3. The runner generates unique Compose project names and loopback ports for
   fresh disposable volumes. Do not use or import real data.

## Cases

| ID | Behavior | Procedure | Expected evidence |
| --- | --- | --- | --- |
| C1 | Pinned configuration and external secret reference | Check pinned source assertions and run `docker compose config --quiet` before startup. The harness does not inspect or print a resolved Compose model. | PostgreSQL image, Python base image and uv image use the exact recorded SHA-256 digests; API dependencies install from `uv.lock` in frozen mode; Compose secret source is a local file path; no secret value is in environment config. |
| C2 | Database readiness | Start the disposable stack and inspect `db` container health. | `pg_isready` succeeds only after PostgreSQL accepts connections; the read-only `db/roles.sql` initializer creates the T05 NOLOGIN group roles on a fresh volume. |
| C3 | API liveness after database readiness | Observe Compose startup ordering, then request `http://127.0.0.1:${DASHBOARD_API_PORT}/api/v1/health`. | API starts only after `db` reports healthy; API reports HTTP 200 and `{"status":"ok"}`. This is process liveness, not proof of a working database connection. |
| C4 | Startup dependency failure | Use `tests/containers/compose-db-unhealthy.override.yaml` with a fresh disposable project so the DB healthcheck fails. Request startup of the API service. | Compose reports the DB dependency as unhealthy and does not start the API service. Record the exact CLI error and cleanup the disposable project. |
| C5 | Secret and network boundary | Inspect API container environment and published ports; inspect the DB secret mount metadata without printing its contents. | API contains no database password or URL; the password is delivered only as a file-backed Postgres secret; API and Postgres host ports bind only to loopback. |
| C6 | Ongoing dependency-health limitation | After successful startup, make the disposable DB unhealthy while leaving the API process alive. | Compose reports DB unhealthy; API liveness may remain healthy because no application readiness/dependency probe exists. Treat this as the documented current boundary, not end-to-end readiness. |

## Owner-authorized runner (not run)

After personal, explicit owner authorization for this exact smoke suite and a
full commit SHA, run from the repository root without shell tracing or `bash -x`:

```sh
tests/containers/run-smoke.sh --authorized-sha be8347a2db060a9ddbcf00b72ba10aba4cb7d50f
```

The harness rejects a different or dirty checkout, verifies the documented
Docker Engine/Compose versions, and runs C1–C6 against generated project names
and a temporary synthetic file-backed secret. Do not enable shell tracing or
print the temporary environment/password file; logs must not contain secret
contents. Its revision argument binds the
run to a SHA but is not itself owner authorization. Do not use `bash -x`, shell
tracing, or log temporary synthetic secret/config contents. It uses a separate project
for the unhealthy-DB dependency case and removes only those generated projects
and their volumes. It never dispatches CI and is not referenced by an automatic
workflow. If cleanup fails, it retains the temporary configuration and reports
the generated project names so only those resources can be cleaned up.

Estimated duration is 5–15 minutes with the pinned images already available,
or 10–20 minutes when image pulls and the API image build are needed. The
required host dependencies and revision-specific authorization proposal are
listed in `docs/roadmap/phase-01-owner-test-execution-proposal.md`.

This specification does not authorize execution. Results remain `NOT_RUN`
until the owner grants scoped authorization for an exact revision and run.
