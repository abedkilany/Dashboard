#!/usr/bin/env bash
# Owner-authorized, synthetic-only T06 smoke harness. Manual execution only;
# a manually dispatched CI job must be scoped to a single authorized scenario.
set -Eeuo pipefail
umask 077

usage() {
  printf 'Usage: %s --authorized-sha <full-40-character-commit-sha> [--scenario C2|C3|C4|C5|C6]\n' "$0" >&2
  printf 'The flag binds the run to a revision; it is not owner authorization.\n' >&2
}

if [[ ( $# -ne 2 && $# -ne 4 ) || "$1" != "--authorized-sha" || ! "$2" =~ ^[0-9a-f]{40}$ ]]; then
  usage
  exit 2
fi

authorized_sha="$2"
scenario="ALL"
if [[ $# -eq 4 ]]; then
  if [[ "$3" != "--scenario" || ! "$4" =~ ^C[2-6]$ ]]; then
    usage
    exit 2
  fi
  scenario="$4"
fi
# ALL is the historical harness mode and requires its own explicit owner scope.
selected() { [[ "$scenario" == "ALL" || "$scenario" == "$1" ]]; }
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd -- "$script_dir/../.." && pwd)"
actual_sha="$(git -C "$repo_root" rev-parse HEAD)"
if [[ "$actual_sha" != "$authorized_sha" ]]; then
  printf 'Refusing smoke run: checked-out revision does not match the authorized SHA.\n' >&2
  exit 2
fi
if [[ -n "$(git -C "$repo_root" status --porcelain --untracked-files=normal)" ]]; then
  printf 'Refusing smoke run: the worktree contains uncommitted or untracked files.\n' >&2
  exit 2
fi

for command_name in docker curl python3 git; do
  if ! command -v "$command_name" >/dev/null 2>&1; then
    printf 'Missing required command: %s\n' "$command_name" >&2
    exit 2
  fi
done

compose_file="$repo_root/compose.yaml"
override_file="$repo_root/tests/containers/compose-db-unhealthy.override.yaml"
work_dir=""
password_file=""
env_file=""
healthy_project=""
unhealthy_project=""
healthy_attempted=0
unhealthy_attempted=0
cleanup_failed=0
c6_resume_id=""

cleanup_project() {
  local project="$1"
  local override="${2:-}"
  local -a files=(--file "$compose_file")
  if [[ -n "$override" ]]; then
    files+=(--file "$override")
  fi
  # Only accept names generated below; this prevents cleanup from targeting a
  # caller-selected or unrelated Compose project.
  if [[ ! "$project" =~ ^dashboard-smoke-[0-9]{14}-[0-9a-f]{12}(-unhealthy)?$ ]]; then
    printf 'Refusing cleanup for a non-generated project name.\n' >&2
    return 1
  fi
  docker compose --project-directory "$repo_root" --env-file "$env_file" \
    --project-name "$project" "${files[@]}" down --volumes --remove-orphans --timeout 15 \
    >/dev/null 2>&1
}

assert_project_absent() {
  local project="$1"
  local containers volumes networks
  local label="label=com.docker.compose.project=$project"
  containers="$(docker ps --all --quiet --filter "$label")"
  volumes="$(docker volume ls --quiet --filter "$label")"
  networks="$(docker network ls --quiet --filter "$label")"
  if [[ -n "$containers" || -n "$volumes" || -n "$networks" ]]; then
    printf 'Refusing smoke run: generated project %s already owns Docker resources.\n' "$project" >&2
    return 1
  fi
}

cleanup() {
  local result=$?
  trap - EXIT INT TERM
  # Resume only the verified disposable DB that C6 attempted to stop.
  if [[ -n "$c6_resume_id" ]]; then
    if ! docker kill --signal=CONT "$c6_resume_id" >/dev/null; then
      printf 'C6 cleanup: failed to resume the disposable database before removal.\n' >&2
      cleanup_failed=1
    fi
  fi
  if [[ -n "$env_file" && -f "$env_file" ]]; then
    if (( healthy_attempted )) && ! cleanup_project "$healthy_project"; then
      printf 'Could not clean the smoke harness project %s; inspect and remove only that project.\n' "$healthy_project" >&2
      cleanup_failed=1
    fi
    if (( unhealthy_attempted )) && ! cleanup_project "$unhealthy_project" "$override_file"; then
      printf 'Could not clean the smoke harness project %s; inspect and remove only that project.\n' "$unhealthy_project" >&2
      cleanup_failed=1
    fi
  fi
  if (( cleanup_failed )); then
    printf 'Temporary synthetic configuration retained at %s for cleanup.\n' "$work_dir" >&2
    result=1
  elif [[ -n "$work_dir" && -d "$work_dir" && "$work_dir" == "${TMPDIR:-/tmp}"/dashboard-smoke.* ]]; then
    rm -rf -- "$work_dir"
  fi
  exit "$result"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Select a unique project token and two currently-unused loopback ports. The
# port reservation is best-effort because the kernel releases sockets before
# Compose binds; a bind race fails safely and the trap removes only this run.
read -r token api_port db_port < <(python3 - <<'PY'
import secrets
import socket

ports = []
for _ in range(2):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    ports.append(sock.getsockname()[1])
    sock.close()
print(secrets.token_hex(6), *ports)
PY
)
if [[ ! "$token" =~ ^[0-9a-f]{12}$ || ! "$api_port" =~ ^[0-9]+$ || ! "$db_port" =~ ^[0-9]+$ || "$api_port" == "$db_port" ]]; then
  printf 'Could not allocate a valid synthetic project name and loopback ports.\n' >&2
  exit 2
fi
project_stamp="$(date -u +%Y%m%d%H%M%S)"
healthy_project="dashboard-smoke-${project_stamp}-${token}"
unhealthy_project="${healthy_project}-unhealthy"

work_dir="$(mktemp -d "${TMPDIR:-/tmp}/dashboard-smoke.XXXXXX")"
chmod 700 "$work_dir"
password_file="$work_dir/postgres-admin-password"
env_file="$work_dir/smoke.env"
printf 'synthetic-only-%s-%s\n' "$token" "$RANDOM" > "$password_file"
chmod 600 "$password_file"
cat > "$env_file" <<EOF_ENV
DASHBOARD_API_PORT=$api_port
DASHBOARD_POSTGRES_PORT=$db_port
DASHBOARD_POSTGRES_ADMIN_PASSWORD_FILE=$password_file
EOF_ENV
chmod 600 "$env_file"

compose() {
  local project="$1"
  shift
  docker compose --project-directory "$repo_root" --env-file "$env_file" \
    --project-name "$project" --file "$compose_file" "$@"
}

compose_unhealthy() {
  local project="$1"
  shift
  docker compose --project-directory "$repo_root" --env-file "$env_file" \
    --project-name "$project" --file "$compose_file" --file "$override_file" "$@"
}

# C1 — assert immutable image/dependency references and the file-backed secret
# contract from source, then ask Compose to render the temporary configuration.
if selected C1; then
  grep -Fq 'postgres:17.6-bookworm@sha256:f3bd19c606e442c3d7bdfa8002e03fe260a1023351e0ea4598032022b68dd6e3' "$compose_file"
  grep -Fq 'ghcr.io/astral-sh/uv:0.8.22@sha256:9874eb7afe5ca16c363fe80b294fe700e460df29a55532bbfea234a0f12eddb1' "$repo_root/Dockerfile"
  grep -Fq 'python:3.12.11-slim-bookworm@sha256:519591d6871b7bc437060736b9f7456b8731f1499a57e22e6c285135ae657bf7' "$repo_root/Dockerfile"
  grep -Fq 'RUN uv sync --frozen --no-dev' "$repo_root/Dockerfile"
  grep -Fq 'condition: service_healthy' "$compose_file"
  grep -Fq 'file: ${DASHBOARD_POSTGRES_ADMIN_PASSWORD_FILE:-./.secrets/postgres-admin-password}' "$compose_file"
  compose "$healthy_project" config --quiet
  printf 'C1 passed: pinned inputs and rendered file-backed-secret configuration.\n'
fi

# Check the selected Docker/Compose toolchain against the documented target.
docker_version="$(docker version --format '{{.Server.Version}}')"
compose_version="$(docker compose version --short)"
compose_version="${compose_version#v}"
if [[ "$docker_version" != "29.10.1" || "$compose_version" != "5.8.1" ]]; then
  printf 'Refusing smoke run: expected Docker Engine 29.10.1 and Compose 5.8.1.\n' >&2
  exit 2
fi

# Refuse a random-name collision before either project is marked for cleanup.
# This keeps the exit trap from ever removing resources from an earlier run.
assert_project_absent "$healthy_project"
assert_project_absent "$unhealthy_project"

# C2/C3/C5/C6 healthy path — all resources belong to the generated project.
if selected C2 || selected C3 || selected C5 || selected C6; then
  healthy_attempted=1
  compose "$healthy_project" up --build --detach --wait --wait-timeout 120 >/dev/null
fi
if selected C2; then
  compose "$healthy_project" exec --no-TTY db pg_isready --username=dashboard_dev_admin --dbname=dashboard_dev >/dev/null
  roles="$(compose "$healthy_project" exec --no-TTY db psql --username=dashboard_dev_admin --dbname=dashboard_dev --no-align --tuples-only --command "SELECT rolname || ':' || rolcanlogin::text FROM pg_roles WHERE rolname IN ('dashboard_app', 'dashboard_migrator') ORDER BY rolname")"
  if [[ "$roles" != $'dashboard_app:false\ndashboard_migrator:false' ]]; then
    printf 'C2 failed: expected the two T05 group roles to exist with LOGIN disabled.\n' >&2
    exit 1
  fi
  printf 'C2 passed: PostgreSQL is ready and both T05 group roles are NOLOGIN.\n'
fi

if selected C3; then
  health_body="$(curl --fail --silent --show-error --max-time 5 "http://127.0.0.1:${api_port}/api/v1/health")"
  if [[ "$health_body" != '{"status":"ok"}' ]]; then
    printf 'C3 failed: API liveness returned an unexpected response.\n' >&2
    exit 1
  fi
  printf 'C3 passed: API liveness responds after the healthy DB startup dependency.\n'
fi

if selected C5; then
  api_binding="$(compose "$healthy_project" port api 8000)"
  db_binding="$(compose "$healthy_project" port db 5432)"
  if [[ "$api_binding" != "127.0.0.1:${api_port}" || "$db_binding" != "127.0.0.1:${db_port}" ]]; then
    printf 'C5 failed: published service ports are not bound only to the allocated loopback addresses.\n' >&2
    exit 1
  fi
  api_env_names="$(compose "$healthy_project" exec --no-TTY api python -c 'import os; print("\n".join(os.environ))')"
  if grep -Eiq '(^|_)(DATABASE|DB_|POSTGRES|PASSWORD|SECRET)' <<<"$api_env_names"; then
    printf 'C5 failed: API container environment includes a database or secret-related variable name.\n' >&2
    exit 1
  fi
  db_id="$(compose "$healthy_project" ps --quiet db)"
  secret_source="$(docker inspect --format '{{range .Mounts}}{{if eq .Destination "/run/secrets/postgres_admin_password"}}{{.Source}}{{end}}{{end}}' "$db_id")"
  if [[ "$secret_source" != "$password_file" ]] || ! compose "$healthy_project" exec --no-TTY db test -r /run/secrets/postgres_admin_password; then
    printf 'C5 failed: Postgres secret is not mounted from the temporary file for this run.\n' >&2
    exit 1
  fi
  printf 'C5 passed: only loopback ports are published and the DB secret is file-backed; API has no DB/secret environment keys.\n'
fi

# C6 — freeze only the disposable Postgres process. Its health check should turn
# unhealthy while the separate API liveness process remains healthy.
if selected C6; then
  db_id="$(compose "$healthy_project" ps --quiet db)"
  # Validate the exact generated project's DB before host-side fault injection.
  [[ "$db_id" =~ ^[0-9a-f]{64}$ ]]
  db_project="$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project"}}' "$db_id")"
  db_service="$(docker inspect --format '{{index .Config.Labels "com.docker.compose.service"}}' "$db_id")"
  [[ "$db_project" == "$healthy_project" && "$db_service" == "db" ]]
  [[ "$(docker inspect --format '{{.State.Health.Status}}' "$db_id")" == "healthy" ]]
  # A signal from inside the PID namespace may be ignored by PID 1.
  # Use the daemon to signal only this DB process, not docker pause (which
  # would also suspend health probes). Resume it in the exit trap.
  c6_resume_id="$db_id"
  docker kill --signal=STOP "$db_id" >/dev/null
  db_process_state=""
  for _ in {1..10}; do
    db_process_state="$(docker exec "$db_id" awk '/^State:/ {print $2}' /proc/1/status)"
    [[ "$db_process_state" == "T" || "$db_process_state" == "t" ]] && break
    sleep 1
  done
  if [[ "$db_process_state" != "T" && "$db_process_state" != "t" ]]; then
    printf 'C6 failed: fault injection did not stop PID 1 (state=%s).\n' "$db_process_state" >&2
    exit 1
  fi
  printf 'C6 diagnostic: disposable DB PID 1 stopped; health policy=%s\n' "$(docker inspect --format '{{json .Config.Healthcheck}}' "$db_id")"
  # The unchanged healthcheck allows 12 retries, 5s intervals and 3s
  # timeouts: up to roughly 96s plus startup/scheduling margin.
  db_health=""
  c6_deadline=$((SECONDS + 150))
  while (( SECONDS < c6_deadline )); do
    read -r db_health db_streak < <(docker inspect --format '{{.State.Health.Status}} {{.State.Health.FailingStreak}}' "$db_id")
    printf 'C6 diagnostic: DB health=%s failing_streak=%s\n' "$db_health" "$db_streak"
    [[ "$db_health" == "unhealthy" ]] && break
    sleep 3
  done
  if [[ "$db_health" != "unhealthy" ]]; then
    printf 'C6 failed: disposable PostgreSQL did not become unhealthy within 150 seconds.\n' >&2
    exit 1
  fi
  health_body="$(curl --fail --silent --show-error --max-time 5 "http://127.0.0.1:${api_port}/api/v1/health")"
  api_id="$(compose "$healthy_project" ps --quiet api)"
  api_health="$(docker inspect --format '{{.State.Health.Status}}' "$api_id")"
  if [[ "$health_body" != '{"status":"ok"}' || "$api_health" != "healthy" ]]; then
    printf 'C6 failed: API process liveness did not remain healthy after the DB health failure.\n' >&2
    exit 1
  fi
  printf 'C6 passed: DB became unhealthy while API process liveness remained healthy (documented limitation).\n'
fi

# C4 — a separate project uses the existing false-healthcheck override. Compose
# must fail its dependency gate and the API process must never start.
# Compose may pre-create an inert container; record that separately from start.
if selected C4; then
  unhealthy_attempted=1
  # The historical combined run built the API image in its healthy path.
  # An isolated C4 run must provision that same image before the health gate.
  if [[ "$scenario" != "ALL" ]]; then
    compose_unhealthy "$unhealthy_project" build api >/dev/null
  fi
  c4_since="$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)"
  if compose_unhealthy "$unhealthy_project" up --detach --wait --wait-timeout 45; then
    printf 'C4 failed: Compose unexpectedly accepted the unhealthy DB dependency.\n' >&2
    exit 1
  else
    printf 'C4 diagnostic: Compose rejected startup (exit=%s).\n' "$?"
  fi
  c4_until="$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)"
  unhealthy_db_id="$(compose_unhealthy "$unhealthy_project" ps --all --quiet db)"
  unhealthy_db_health=""
  if [[ -n "$unhealthy_db_id" ]]; then
    unhealthy_db_health="$(docker inspect --format '{{.State.Health.Status}}' "$unhealthy_db_id")"
  fi
  unhealthy_api_id="$(compose_unhealthy "$unhealthy_project" ps --all --quiet api)"
  printf 'C4 diagnostic: DB health=%s\n' "$unhealthy_db_health"
  # Observe the original no-created-container expectation separately.
  # The documented service_healthy guarantee is about starting the process.
  # A created container qualifies only if it has never started, not if it
  # started and then stopped. Also check start events for removed containers.
  if [[ -z "$unhealthy_api_id" ]]; then
    printf 'C4 diagnostic: original no-created-container observation=true.\n'
  else
    printf 'C4 diagnostic: original no-created-container observation=false.\n'
    [[ "$unhealthy_api_id" =~ ^[0-9a-f]{64}$ ]]
    api_state="$(docker inspect --format '{{.State.Status}} {{.State.Running}} {{.State.StartedAt}}' "$unhealthy_api_id")"
    printf 'C4 diagnostic: API state/running/startedAt=%s\n' "$api_state"
    if [[ "$api_state" != "created false 0001-01-01T00:00:00Z" ]]; then
      printf 'C4 failed: API container was not in a never-started created state.\n' >&2
      exit 1
    fi
  fi
  api_starts="$(docker events --since "$c4_since" --until "$c4_until" --filter type=container --filter event=start --filter "label=com.docker.compose.project=$unhealthy_project" --filter label=com.docker.compose.service=api --format '{{.Actor.ID}}')"
  if [[ "$unhealthy_db_health" != "unhealthy" || -n "$api_starts" ]]; then
    printf 'C4 failed: expected unhealthy DB and no API start events.\n' >&2
    exit 1
  fi
  printf 'C4 passed: Compose rejected startup and the API process never started while DB was unhealthy.\n'
fi
printf 'Smoke selection %s completed on revision %s. Created projects and their volumes are removed by the exit trap.\n' "$scenario" "$actual_sha"
