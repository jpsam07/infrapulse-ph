#!/usr/bin/env bash
# Start every Tier 2 container and use each service once. Needs Docker with about 3 GB of free memory.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
# Throwaway secrets for this run. They take priority over .env.
POSTGRES_PASSWORD="$(openssl rand -hex 32)" SUPERSET_SECRET_KEY="$(openssl rand -hex 32)"
export POSTGRES_PASSWORD SUPERSET_SECRET_KEY

export INFRAPULSE_API_KEY="${INFRAPULSE_API_KEY:-local-check-only}"
compose() { docker compose --profile lakehouse --profile observability "$@"; }
fail() { echo "check_stack.sh FAILED: $1" >&2; exit 1; }
json() { curl -fsS -H 'content-type: application/json' "$@"; }

compose up -d --build --wait --wait-timeout 420 \
  seaweedfs postgres api dagster mlflow superset marquez opa prometheus

echo "SeaweedFS: write and read an object"
curl -fsS -X PUT http://127.0.0.1:8333/stack-check >/dev/null || true # The bucket may exist
echo ok | curl -fsS -X PUT --data-binary @- http://127.0.0.1:8333/stack-check/probe.txt
[[ "$(curl -fsS http://127.0.0.1:8333/stack-check/probe.txt)" == ok ]] || fail "SeaweedFS object"

echo "API: refuse a missing key, then write a review to PostgreSQL"
body='{"project_description":"Construction of revetment wall","has_psgc_region_mismatch":true,"enqueue_if_needed":true}'
code="$(curl -s -o /dev/null -w '%{http_code}' -H 'content-type: application/json' -d "$body" http://127.0.0.1:8000/api/v1/triage)"
[[ "$code" == 401 ]] || fail "API without a key returned $code"
json -H "X-API-Key: $INFRAPULSE_API_KEY" -d "$body" http://127.0.0.1:8000/api/v1/triage | grep -q '"review_id":"rev-' || fail "API review"

echo "MLflow and Marquez: log a run and a lineage event from the API container"
compose exec -T api python - <<'PY' || fail "MLflow or Marquez"
from pathlib import Path

import httpx

from infrapulse.features import log_mlflow_run
from infrapulse.openlineage_emitter import OpenLineageEmitter

run = log_mlflow_run(
    params={"check": "stack"}, metrics={"ok": 1.0}, tracking_uri="http://mlflow:5001", receipt_path=Path("/tmp/runs.jsonl")
)
assert run["mode"] == "mlflow_http", run
emitter = OpenLineageEmitter(marquez_url="http://marquez:5000", http_timeout_seconds=20)
emitter.emit(event_type="COMPLETE", job_name="stack-check", run_id=emitter.new_run_id())
httpx.get("http://marquez:5000/api/v1/namespaces/infrapulse-ph/jobs/stack-check", timeout=20).raise_for_status()
PY

echo "Superset, Dagster, Prometheus, and OPA"
curl -fsS -o /dev/null http://127.0.0.1:8088/login/ || fail "Superset login page"
curl -fsS -o /dev/null http://127.0.0.1:3000/server_info || fail "Dagster"
curl -fsS 'http://127.0.0.1:9090/api/v1/query?query=up' | grep -q '"job":"infrapulse-api"' || fail "Prometheus target"
compose run --rm --no-deps opa test /policies || fail "OPA policy tests"

echo "check_stack.sh PASSED"
