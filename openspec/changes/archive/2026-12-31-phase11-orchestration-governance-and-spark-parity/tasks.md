## 1. Dependencies and pytest marker configuration

- [x] 1.1 Verify current OSI-approved FOSS versions and licenses for `prometheus-client`, `opentelemetry-api`, `opentelemetry-sdk`, `pyspark`, and `dagster`, record raw receipts in `.knowledge/raw/architecture/`, and update `pyproject.toml` (`addopts = "-m 'not spark'"`, `spark` marker, and optional dependency groups).

## 2. Config-driven medallion ETL template and bounded PySpark parity (CAP-13)

- [x] 2.1 Implement `src/infrapulse/templates/` (`spec.py`, `runner.py`) and `contracts/pipelines/flood_control_medallion.yaml` executing ODCS validation, AWAP DuckDB build, and optional Delta/OpenLineage hooks.
- [x] 2.2 Implement `src/infrapulse/spark_runner.py` with bounded local `local[2]` batch upsert (`MERGE INTO` / deduplicated write) and micro-batch Structured Streaming (`foreachBatch` + checkpointing) over real-row fixtures.
- [x] 2.3 Add `tests/test_templates.py` (offline Tier 1) and `tests/test_spark_parity.py` (`@pytest.mark.spark`) verifying `0.00` PHP parity with DuckDB and checkpointed streaming idempotency.

## 3. Dagster software-defined assets and partition backfills (CAP-13)

- [x] 3.1 Implement `orchestration/dagster/` (`assets.py`, `definitions.py`, `partitions.py`) wrapping `dlt` ingestion, AWAP warehouse build, `dbt-duckdb`, Delta/XTable export, and `infra_year` (`2018` to `2025`) partition backfill jobs.
- [x] 3.2 Add offline verification tests in `tests/test_phase11_orchestration_governance.py` confirming asset graph topology, dependency edges, and single-partition backfill execution without Docker.

## 4. OpenLineage emitter, OPA Rego policies, OpenTofu HCL, and API telemetry (CAP-14)

- [x] 4.1 Implement `src/infrapulse/openlineage_emitter.py` emitting OpenLineage v2 `START`, `COMPLETE`, and `FAIL` JSONL events with `schema` and `columnLineage` facets (plus optional Marquez HTTP transport), and wire it into `warehouse.py` and `cli.py`.
- [x] 4.2 Author `policies/opa/lakehouse_access.rego` and `policies/opa/lakehouse_access_test.rego` covering `public_viewer`, `auditor`, and `platform_admin` RBAC and column-masking rules.
- [x] 4.3 Author `infra/opentofu/` (`main.tf`, `variables.tf`, `outputs.tf`) defining SeaweedFS buckets (`bronze`, `silver`, `gold`, `quarantine`, `lakehouse`) and least-privilege access policies.
- [x] 4.4 Instrument `src/infrapulse/api.py` with OpenTelemetry spans and Prometheus `/metrics` (isolated registry safe for repeated `create_app()` calls in tests) and add API telemetry tests.

## 5. Composable Docker Compose profiles, CI spark-parity job, and chaos suite (CAP-14)

- [x] 5.1 Upgrade `docker-compose.yml` with `--profile lakehouse` (`seaweedfs`, `postgres` + `pgvector`, `dagster`, `api`, `mlflow`) and `--profile governance` (`unity-catalog`, `marquez`, `opa`, `prometheus`) plus `infra/prometheus/prometheus.yml` config.
- [x] 5.2 Add a non-blocking `spark-parity` job (`actions/setup-java@v4` Java 17 + `uv run pytest -m spark -v`) to `.github/workflows/ci.yml` while keeping `python-and-docs` zero-JVM.
- [x] 5.3 Implement `tests/test_chaos_recovery.py` verifying AWAP rollback on injected audit failure, poison-pill quarantine/DLQ isolation, and idempotent retry recovery.

## 6. Phase 11 verification and knowledge sync

- [x] 6.1 Run full Tier 1 verification (`uv run ruff check .`, `uv run mypy src`, `uv run pytest -v`, `uv run dbt build --project-dir dbt --profiles-dir dbt`, `bash tool/check_docs.sh`, `bash tool/check_promotion_policy.sh`, `openspec validate --all --strict`) plus `make spark-test` if Java/PySpark is available locally.
- [x] 6.2 Update `.knowledge/raw/`, `.knowledge/wiki/`, `conductor/tracks.md`, and `CAPABILITY-MAP.md` (`CAP-13`, `CAP-14`), and verify with `check_evidence.py`.
