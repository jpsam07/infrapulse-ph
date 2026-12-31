# Raw verification receipt: Phase 11 orchestration, governance, IaC, PySpark parity, and chaos suite

- **Captured at:** `2026-12-31`
- **Branch:** `feat/phase11-orchestration-governance-spark`
- **Capabilities verified:** `CAP-13`, `CAP-14` (`ADR-0010`, `ADR-0012`)

## Observed command outputs

- `uv run ruff check .`: `All checks passed!`
- `uv run mypy src`: `Success: no issues found in 19 source files`
- `uv run pytest -v`: `35 passed, 2 deselected, 1 warning in 10.43s` (`@pytest.mark.spark` tests automatically deselected in Tier 1)
- `uv run pytest -m spark -v`: `2 skipped, 35 deselected, 1 warning in 0.51s` (clean skip when Java runtime is absent locally; runs live with Java 17 in `.github/workflows/ci.yml` `spark-parity` job)
- `docker compose --profile lakehouse --profile governance config --quiet`: exit `0` (`DOCKER_COMPOSE_CONFIG_OK`)
- `uv run dbt build --project-dir dbt --profiles-dir dbt`: `PASS=46 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=46` in `0.51s`

## Verified artifacts

- **Dagster assets (`orchestration/dagster/`):** 5 software-defined assets (`raw_bettergov_dlt`, `duckdb_awap_warehouse`, `dbt_medallion_models`, `lakehouse_delta_iceberg`, `infra_year_partition_slice`) with static `2018` to `2025` partitions and single-partition backfill verification.
- **Medallion ETL template (`src/infrapulse/templates/`, `contracts/pipelines/flood_control_medallion.yaml`):** Pydantic v2 `MedallionPipelineSpec` validated against ODCS YAML, executing idempotent AWAP DuckDB + Delta/Iceberg + OpenLineage runs.
- **PySpark parity (`src/infrapulse/spark_runner.py`, `tests/test_spark_parity.py`):** Bounded `local[2]` batch `MERGE INTO` / deduplicated `DecimalType(18,2)` upsert and micro-batch Structured Streaming with durable checkpointing and idempotent `foreachBatch`.
- **OpenLineage (`src/infrapulse/openlineage_emitter.py`):** Runtime OpenLineage v2 `START`, `COMPLETE`, and `FAIL` JSONL events with `schema`, `columnLineage`, and `errorMessage` facets, plus best-effort Marquez HTTP transport when `OPENLINEAGE_URL` is set.
- **OPA Rego (`policies/opa/lakehouse_access.rego`, `lakehouse_access_test.rego`):** Default-deny RBAC and column masking for `public_viewer`, `auditor`, and `platform_admin`.
- **OpenTofu HCL (`infra/opentofu/`):** Declares `bronze`, `silver`, `gold`, `quarantine`, and `lakehouse` SeaweedFS buckets with versioning, lifecycle retention, and least-privilege read/write policies with zero hardcoded credentials.
- **FastAPI observability (`src/infrapulse/api.py`):** OpenTelemetry request tracing spans (`InMemorySpanExporter` verified) and isolated-registry Prometheus `/metrics` (`infrapulse_http_requests_total`, `infrapulse_http_request_duration_seconds`, `infrapulse_dq_quarantine_rows`, `infrapulse_review_queue_pending`).
- **Composable Docker Compose (`docker-compose.yml`):** `--profile lakehouse` (`seaweedfs`, `postgres` with `pgvector:pg17`, `api`, `dagster`, `mlflow`) and `--profile governance` (`unity-catalog`, `marquez`, `opa`, `prometheus`), zero MinIO images, all services with healthchecks and memory limits.
- **Chaos recovery (`tests/test_chaos_recovery.py`):** Automated injection of AWAP post-write audit failure (verifying Gold preservation and OpenLineage `FAIL` event), poison-pill monetary rows (verifying Quarantine isolation and `0.00` PHP reconciliation), and transient Bronze crash retry recovery.
