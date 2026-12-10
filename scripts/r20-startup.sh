#!/bin/sh
set -eu

: "${APP_METADATA_DATABASE_URL:?set the runtime metadata URL through the operator secret manager}"
: "${APP_ANALYTICS_DATABASE_URL:?set the runtime analytics URL through the operator secret manager}"
: "${APP_METADATA_MIGRATOR_DATABASE_URL:?set the metadata migrator URL through the operator secret manager}"
: "${APP_ANALYTICS_MIGRATOR_DATABASE_URL:?set the analytics migrator URL through the operator secret manager}"
: "${DASHBOARD_SOURCE_SECRET_DIR:?set a restricted server-only source secret directory}"

compose_files="-f compose.yaml -f compose.r20.yaml"
# shellcheck disable=SC2086
docker compose $compose_files up -d db analytics_db source_db
# shellcheck disable=SC2086
docker compose $compose_files --profile migrations run --rm metadata_migrator
# shellcheck disable=SC2086
docker compose $compose_files --profile migrations run --rm analytics_migrator
# shellcheck disable=SC2086
docker compose $compose_files up -d api
