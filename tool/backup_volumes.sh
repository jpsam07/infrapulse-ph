#!/usr/bin/env bash
# Stop the Tier 2 stack and archive its Docker volumes. Run before changing image versions.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# Compose needs these to read its file. Stopping containers does not use them.
export POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-unused}" SUPERSET_SECRET_KEY="${SUPERSET_SECRET_KEY:-unused}"
compose() { docker compose --profile lakehouse --profile observability "$@"; }
project="$(compose config --format json | python3 -c 'import json, sys; print(json.load(sys.stdin)["name"])')"
volumes="$(docker volume ls -q --filter "label=com.docker.compose.project=$project")"
[[ -n "$volumes" ]] || { echo "backup_volumes.sh: project $project has no volumes to back up" >&2; exit 1; }

umask 077 # The archives hold password hashes
out="backups/$(date +%Y%m%dT%H%M%S)"
mkdir -p "$out"
compose stop # Databases must not change while they are copied

for volume in $volumes; do
  docker run --rm -v "$volume:/volume:ro" --entrypoint tar pgvector/pgvector:pg17 -C /volume -czf - . > "$out/$volume.partial"
  mv "$out/$volume.partial" "$out/$volume.tar.gz"
  echo "$out/$volume.tar.gz"
done
echo "backup_volumes.sh PASSED. The stack is stopped. Start it again with make observability-up or make lakehouse-up."
