#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec docker compose \
  --env-file .env --env-file .env.override \
  -f compose.yaml -f compose.full.yaml -f compose.observability.yaml \
  -f compose.extras.yaml -f compose.limits.yaml \
  up -d --remove-orphans "$@"
