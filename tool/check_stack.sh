#!/usr/bin/env bash
# Run the pipeline in the Tier 2 containers and prove that it used each service. Needs Docker with about 4 GB of free memory.
# Runs as its own Compose project and deletes it afterwards, so your containers, volumes, and ./data stay untouched.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
# Throwaway secrets for this run. They take priority over .env.
POSTGRES_PASSWORD="$(openssl rand -hex 32)" SUPERSET_SECRET_KEY="$(openssl rand -hex 32)"
export POSTGRES_PASSWORD SUPERSET_SECRET_KEY

export INFRAPULSE_API_KEY="${INFRAPULSE_API_KEY:-local-check-only}"
export INFRAPULSE_REFRESH_SCHEDULE=off # Your .env may say on, and this check must not download anything
compose() {
  docker compose -p infrapulse-check -f docker-compose.yml -f tool/check_stack.compose.yml \
    --profile lakehouse --profile observability "$@"
}
url() { echo "http://$(compose port "$1" "$2")"; }
cleanup() {
  local status=$?
  if [[ $status -ne 0 ]]; then
    compose ps -a || true
    compose logs --tail 100 || true
  fi
  compose down --volumes --rmi local || echo "check_stack.sh: cleanup failed, project infrapulse-check may remain" >&2
  exit "$status"
}
fail() { echo "check_stack.sh FAILED: $1" >&2; exit 1; }
json() { curl -fsS -H 'content-type: application/json' "$@"; }

# Five real projects from tests/fixtures, as "count|total contract cost"
expected='5|255681599.40'
in_dagster() { compose exec -T dagster "$@"; }
# shellcheck disable=SC2016 # The container expands these
sql() { compose exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -qtA -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<<"$1"; }
pipeline() {
  in_dagster dagster job execute -m orchestration.dagster.definitions -j medallion_pipeline_job >"$log" 2>&1 || {
    tail -60 "$log"
    fail "pipeline run"
  }
}
schedule_is() {
  local listed
  listed="$(in_dagster dagster schedule list -m orchestration.dagster.definitions 2>/dev/null)"
  [[ "$listed" == *"weekly_refresh [$1]"* ]]
}
gold() {
  in_dagster python -c "import duckdb; print('|'.join(map(str, duckdb.connect('data/warehouse/infrapulse.duckdb', read_only=True).execute('SELECT count(*), sum(contract_cost_php) FROM main_dbt_marts.obt_flood_control_serving').fetchone())))"
}

unfinished() {
  in_dagster python -c "import json; d = json.load(open('data/exports/web/unfinished.json')); print(len(d['rows']), sum(r['past_original_due_date_count'] for r in d['summary']))"
}

log="$(mktemp)"
trap cleanup EXIT
compose down --volumes # Left over if an earlier run was killed
compose build --quiet

echo "PostgreSQL: start from a database made before migrations, with one review and no vector column"
compose up -d --wait postgres
compose run --rm --no-deps -T api python - <<'PY'
import datetime as dt
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from infrapulse.stores.base import Base, HumanReviewQueueRow

engine = create_engine(os.environ["INFRAPULSE_POSTGRES_DSN"])
Base.metadata.create_all(engine)
with Session(engine) as session, session.begin():
    session.add(
        HumanReviewQueueRow(
            review_id="rev-old", created_at=dt.datetime(2027, 1, 1), project_description="Kept", predicted_class="dike_levee",
            confidence=0.5, provider="heuristic_rules", escalation_reasons_json="[]",
        )
    )
PY

compose up -d --wait --wait-timeout 420 postgres api dagster mlflow superset marquez prometheus
[[ "$(sql "SELECT project_description FROM human_review_queue")" == Kept ]] || fail "old review lost"
[[ "$(sql "SELECT count(*) FROM alembic_version")" == 1 ]] || fail "migration not recorded"
[[ "$(sql "SELECT count(*) FROM pg_indexes WHERE indexname = 'ix_project_embeddings_vec_hnsw'")" == 1 ]] || fail "vector index missing"
compose restart api # A second start must find nothing to do
compose up -d --wait api
api="$(url api 8000)"
prometheus="$(url prometheus 9090)"

echo "Dagster: run the whole pipeline twice on real fixture rows"
in_dagster python -m tests.raw_fixtures data/raw
for run in first second; do
  pipeline
  [[ "$(gold)" == "$expected" ]] || fail "Gold total after the $run run: $(gold)"
  [[ "$(unfinished)" == "10 4" ]] || fail "unfinished contracts after the $run run: $(unfinished)"
done

echo "Marquez and MLflow: find what the pipeline sent"
in_dagster python - <<'PY' || fail "Marquez or MLflow"
import httpx

jobs = httpx.get("http://marquez:5000/api/v1/namespaces/infrapulse-ph/jobs", timeout=20).raise_for_status().json()["jobs"]
assert any(job["latestRun"] and job["latestRun"]["state"] == "COMPLETED" for job in jobs), jobs
mlflow = httpx.Client(base_url="http://mlflow:5001/api/2.0/mlflow", timeout=20)
found = mlflow.get("/experiments/get-by-name", params={"experiment_name": "infrapulse-ph-applied-ai"}).raise_for_status().json()
experiment_id = found["experiment"]["experiment_id"]
runs = mlflow.post("/runs/search", json={"experiment_ids": [experiment_id]}).raise_for_status().json()["runs"]
assert len(runs) == 2 and all(run["info"]["status"] == "FINISHED" for run in runs), runs
assert all("delta_table_version" in {p["key"] for p in run["data"]["params"]} for run in runs), runs
PY

echo "Superset: query the exported Gold data through its own connection"
compose exec -T superset python - >"$log" <<'PY' || fail "Superset query"
from superset.app import create_app

with create_app().app_context():
    from superset.extensions import db
    from superset.models.core import Database

    gold = db.session.query(Database).filter_by(database_name="InfraPulse Gold").one()
    frame = gold.get_df("SELECT count(*), sum(contract_cost_php) FROM '/app/data/exports/gold/obt_flood_control_serving.parquet'")
    print("|".join(map(str, frame.iloc[0])))
PY
[[ "$(tail -1 "$log")" == "$expected" ]] || fail "Superset total $(tail -1 "$log")"

echo "API: read Gold, refuse a missing key, and write a review to PostgreSQL"
curl -fsS "$api/api/v1/projects?limit=1" | grep -q '"total":5' || fail "API projects"
body='{"project_description":"Construction of revetment wall","has_psgc_region_mismatch":true,"enqueue_if_needed":true}'
code="$(curl -s -o /dev/null -w '%{http_code}' -H 'content-type: application/json' -d "$body" "$api/api/v1/triage")"
[[ "$code" == 401 ]] || fail "API without a key returned $code"
json -H "X-API-Key: $INFRAPULSE_API_KEY" -d "$body" "$api/api/v1/triage" | grep -q '"review_id":"rev-' || fail "API review"
[[ "$(sql "SELECT count(*) FROM human_review_queue")" == 2 ]] || fail "review not in PostgreSQL"
curl -fsS "$prometheus/api/v1/query?query=up" | grep -q '"job":"infrapulse-api"' || fail "Prometheus target"

echo "Dagster: the weekly refresh is off by default, and the setting turns it on in a new container"
schedule_is STOPPED || fail "schedule not stopped by default"
INFRAPULSE_REFRESH_SCHEDULE=on compose up -d --wait dagster
schedule_is RUNNING || fail "schedule not running with the setting on"

if [[ "$(uname)" == Linux ]]; then
  echo "Linux: write to a mounted folder as the host user"
  host_data="$(mktemp -d)"
  INFRAPULSE_USER="$(id -u):$(id -g)" compose run --rm --no-deps -T -v "$host_data:/app/data" dagster \
    sh -c 'python -m tests.raw_fixtures data/raw && infrapulse build' >/dev/null || fail "build as the host user"
  [[ -O "$host_data/warehouse/infrapulse.duckdb" ]] || fail "file not owned by the host user"
  rm -r "$host_data"
fi

echo "check_stack.sh PASSED"
