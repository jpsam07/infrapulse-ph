#!/usr/bin/env bash
# Write .env with random Tier 2 passwords and keys. Never changes an existing .env.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

[[ ! -e .env ]] || exit 0

umask 077
secret() { openssl rand -hex 32; }
postgres="$(secret)" superset="$(secret)" api="$(secret)"
# noclobber: fail instead of overwriting if another run created the file first
set -o noclobber
cat > .env <<ENV
# Local Tier 2 secrets and settings, made by tool/init_env.sh. Git ignores this file. Do not share it.
POSTGRES_PASSWORD=$postgres
SUPERSET_SECRET_KEY=$superset
INFRAPULSE_API_KEY=$api
# on: Dagster checks the live sources every Monday at 02:17 UTC and rebuilds if they changed
INFRAPULSE_REFRESH_SCHEDULE=off
ENV
# Docker Desktop and Colima map file owners on macOS. Linux does not.
if [[ "$(uname)" == Linux ]]; then echo "INFRAPULSE_USER=$(id -u):$(id -g)" >> .env; fi
echo "init_env.sh: wrote .env with new random passwords"

project="$(docker compose config --format json 2>/dev/null | python3 -c 'import json, sys; print(json.load(sys.stdin)["name"])')" || exit 0
if docker volume inspect "${project}_postgres_data" >/dev/null 2>&1; then
  echo "init_env.sh: an older database still uses the old password. Follow 'Replace the old default passwords' in docs/RUNBOOK.md, then run this again." >&2
  exit 1
fi
