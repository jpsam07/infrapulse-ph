## Context

Phase 11 builds the second vertical slice (`CAP-13` and `CAP-14`) on top of Phase 10's verified Tier 1 lakehouse core (`CAP-11`, `CAP-12`). Every capability must respect the Two-Tier Execution Contract:
- **Tier 1 (default, `$0`, offline, zero-JVM, `< 15s` CI):** Default `uv run pytest -v` validates Dagster definitions, medallion template execution, OpenLineage JSONL receipts, OPA Rego policies, OpenTelemetry/Prometheus `/metrics`, OpenTofu HCL, Docker Compose profile definitions, and chaos recovery tests without Docker or a JVM.
- **Tier 2 (opt-in local parity):** `make lakehouse-up` (`--profile lakehouse`) starts SeaweedFS, PostgreSQL + pgvector, Dagster, FastAPI, and MLflow OSS; `make governance-up` adds `--profile governance` (`Unity Catalog OSS`, `Marquez`, `OPA`, `Prometheus`); `make spark-test` runs `pytest -m spark` in bounded local mode (`local[2]`).

## Goals / Non-Goals

**Goals:**
- Deliver Dagster software-defined assets (`orchestration/dagster/`) reusing existing `dlt`, AWAP warehouse, `dbt-duckdb`, and Delta/XTable entrypoints with static `infra_year` (`2018` to `2025`) partition backfills.
- Deliver a config-driven reusable medallion ETL template runner (`src/infrapulse/templates/`) plus a bounded local PySpark parity runner (`src/infrapulse/spark_runner.py`, `tests/test_spark_parity.py`) for batch `MERGE INTO` and Structured Streaming `foreachBatch` with checkpointing.
- Deliver runtime OpenLineage JSON emission (`src/infrapulse/openlineage_emitter.py`) with schema and column-lineage facets, OPA Rego RBAC/masking policies (`policies/opa/`), OpenTofu HCL (`infra/opentofu/`), and OpenTelemetry + Prometheus `/metrics` in `src/infrapulse/api.py`.
- Upgrade `docker-compose.yml` into composable `--profile lakehouse` and `--profile governance` stacks and add a non-blocking `spark-parity` job in `.github/workflows/ci.yml`.
- Deliver automated chaos and failure-injection recovery tests (`tests/test_chaos_recovery.py`).

**Non-Goals:**
- No SQLAlchemy/Alembic `ReviewStore`, `pgvector` HNSW search, or `MLflow` feature-snapshot logging code yet (Phase 12, `CAP-15`), though the `postgres` (`pgvector/pgvector:pg17`) and `mlflow` containers are provisioned in `--profile lakehouse` so Tier 2 infrastructure is ready.
- No live cloud deployment or paid SaaS accounts; OpenTofu targets local SeaweedFS S3-compatible endpoints.
- No mandatory JVM or Docker daemon in default Tier 1 `uv run pytest -v`.

## Decisions

1. **Optional dependency groups keep Tier 1 fast and zero-JVM:** Add `prometheus-client`, `opentelemetry-api`, and `opentelemetry-sdk` to core dependencies (pure Python, tiny, Apache-2.0). Place `pyspark` in an optional `spark` dependency group and `dagster` in an optional `orchestration` dependency group (or keep Dagster definitions import-safe with lightweight protocol fallbacks if `dagster` is installed in its own group) so `uv sync --frozen` stays fast while `make spark-test` and Tier 2 Dagster have pinned FOSS versions.
2. **Pytest marker isolation for PySpark (`-m spark`):** Configure `[tool.pytest.ini_options]` in `pyproject.toml` with `addopts = "-m 'not spark'"` and register the `spark` marker so `uv run pytest -v` never starts a JVM, while `uv run pytest -m spark -v` (and `make spark-test` / CI `spark-parity` job) runs PySpark parity explicitly.
3. **Config-driven medallion template contract:** Define a Pydantic v2 `MedallionPipelineSpec` in `src/infrapulse/templates/spec.py` loaded from `contracts/pipelines/flood_control_medallion.yaml`. The runner (`src/infrapulse/templates/runner.py`) invokes the exact ODCS validator, AWAP warehouse builder, and optional Delta/OpenLineage hooks rather than duplicating SQL logic.
4. **OpenLineage JSONL first, Marquez HTTP optional:** `OpenLineageEmitter` writes standard OpenLineage v2 RunEvent JSON lines (`START`, `COMPLETE`, `FAIL`) to `data/lineage/openlineage_events.jsonl` (or a caller-supplied path in tests) with `schema` and `columnLineage` facets. When `OPENLINEAGE_URL` is set in Tier 2, it also posts events asynchronously/best-effort to Marquez `/api/v1/lineage` without failing the pipeline if Marquez is unreachable.
5. **OPA Rego + OpenTofu offline testability:** Author real `policies/opa/lakehouse_access.rego` and `policies/opa/lakehouse_access_test.rego` runnable via `opa test policies/opa -v`, and real `infra/opentofu/{main,variables,outputs}.tf` validatable via `tofu validate`. In Tier 1 pytest, run `opa test` / `tofu validate` when the binaries are on `PATH` and always run structural/policy-contract assertions so offline CI catches regressions even on minimal runners.
6. **Composable Docker Compose profiles:** Keep `seaweedfs` (`chrislusf/seaweedfs`, Apache-2.0), `postgres` (`pgvector/pgvector:pg17`, PostgreSQL License), `dagster`, `api`, and `mlflow` under `profiles: ["lakehouse"]`, and `unity-catalog`, `marquez`, `opa`, and `prometheus` under `profiles: ["governance"]`.

## Risks / Trade-offs

- **PySpark + Java version compatibility in CI:** `pyspark` requires Java 17 on the runner. Mitigation: keep `spark-parity` as a dedicated job in `.github/workflows/ci.yml` (`continue-on-error: true` or explicit Java 17 setup via `actions/setup-java@v4`) so Tier 1 `python-and-docs` stays untouched and under 15 seconds.
- **Dagster dependency footprint:** Full `dagster` + `dagster-webserver` pulls dozens of packages. Mitigation: isolate Dagster in a dedicated `[dependency-groups]` / optional extra (`orchestration`) and test asset graph wiring cleanly without bloating the Tier 1 wheel.
- **Prometheus duplicate metric registration across multiple `create_app()` calls in tests:** Global `CollectorRegistry` raises `ValueError: Duplicated timeseries` when `create_app()` is called repeatedly in pytest. Mitigation: instantiate a per-app `CollectorRegistry` (or idempotent module-level metrics) inside `api.py` so every test client is isolated and deterministic.
