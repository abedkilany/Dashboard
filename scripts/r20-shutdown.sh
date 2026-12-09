#!/bin/sh
set -eu

# Stop containers but retain the durable metadata, analytics and source volumes.
docker compose -f compose.yaml -f compose.r20.yaml stop api
docker compose -f compose.yaml -f compose.r20.yaml down
