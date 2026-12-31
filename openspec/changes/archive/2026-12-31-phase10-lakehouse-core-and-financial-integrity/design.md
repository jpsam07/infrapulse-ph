## Context

Phase 10 is the first vertical slice of the InfraPulse PH production-grade FOSS upgrade (Phases 10 to 13). It hardens the Tier 1 embedded lakehouse core (`CAP-11` and `CAP-12`) while preserving the Two-Tier Execution Contract: Tier 1 remains `$0`, 100% offline, zero-JVM, and under 10 seconds in CI. Existing Phase 1 to 9 CLI commands, DuckDB tables, `dbt-duckdb` tests, FastAPI routes, and static JSON snapshots must remain backward-compatible.

## Goals / Non-Goals

**Goals:**
- Replace binary floating-point `DOUBLE` monetary storage with exact `DECIMAL(18, 2)` and a centavo-exact Bronze = Silver + Quarantine reconciliation gate.
- Externalize schema and SLA rules into a versioned ODCS YAML contract (`contracts/bettergov_flood_control.odcs.yaml`).
- Introduce `dlt` incremental state ingestion with bounded 429 retry and dead-letter quarantine handling.
- Write Bronze, Silver, and Gold tables to zero-JVM Delta Lake (`delta-rs`) with time-travel verification and Apache XTable Iceberg metadata export.
- Wrap Gold publishing in an AWAP staging-to-production atomic swap with rollback on audit failure.
- Add real-data SCD Type 2 (`dim_contractor_scd2`, `dim_project_status_scd2`) and sequential `infra_year` cumulative (`cum_contractor_annual_awards`) `dbt-duckdb` marts verified with a two-snapshot real-row revision fixture.

**Non-Goals:**
- No Docker Compose Tier 2 services (`SeaweedFS`, `Dagster`, `PostgreSQL + pgvector`, `Unity Catalog OSS`, `Marquez`, `OPA`, `MLflow OSS`) in Phase 10; those ship in Phases 11 and 12.
- No PySpark execution or JVM dependencies in Tier 1; bounded local PySpark parity ships in Phase 11 (`pytest -m spark`).
- No synthetic data generation; all fixtures use real public BetterGov/DPWH, PSA PSGC, and Open-Meteo rows.

## Decisions

1. **ODCS YAML as single source of contract truth:** `contracts/bettergov_flood_control.odcs.yaml` declares column names, logical/physical types (`DECIMAL(18, 2)`), nullability, and SLA thresholds. `src/infrapulse/contracts.py` parses it into Pydantic v2 models so both runtime validation and CI contract checks read one file.
2. **Centavo-exact DECIMAL(18, 2) pipeline:** `parse_decimal()` converts currency strings using `decimal.Decimal` quantized to `0.01` (`ROUND_HALF_UP` only when source precision exceeds 2 decimals, flagging any truncation). DuckDB DDL and `dbt` models cast monetary columns to `DECIMAL(18, 2)`. JSON exports serialize monetary totals cleanly without introducing precision drift in reconciliation checks.
3. **AWAP staging swap in DuckDB + Delta Lake:** Candidate Gold tables are materialized into a staging namespace (`gold_staging.*`), audited for centavo reconciliation and SLA compliance, and only then swapped into `gold.*` and committed as a new Delta Lake transaction version. Any audit failure drops or retains staging for inspection, logs `FAILED` in `meta_pipeline_runs`, and leaves production Gold untouched.
4. **Zero-JVM `delta-rs` + XTable Iceberg metadata export:** `deltalake.write_deltalake()` writes PyArrow tables (preserving `decimal128(18, 2)`) into local Delta directories (`data/lakehouse/<layer>/<table>/`). An Iceberg metadata export adapter generates Iceberg table metadata referencing the exact Delta Parquet files (invoking Apache XTable when available or emitting a spec-compliant Iceberg v2 metadata receipt in zero-JVM Tier 1 tests without copying Parquet bytes).
5. **Real-data SCD2 and sequential cumulative marts:** SCD2 models compute a deterministic SHA-256 `record_hash` over tracked attributes per `ingestion_batch_ts` and close/open validity intervals in SQL. `cum_contractor_annual_awards` folds `2018` through `2025` `infra_year` slices sequentially (`Y-1 FULL OUTER JOIN Y`) to build `annual_awards_history`, `cumulative_cost_php`, and `active_years_bitmask`.

## Risks / Trade-offs

- **PyArrow/DuckDB `DECIMAL(18, 2)` serialization to JSON:** Standard Python `json.dumps` does not serialize `Decimal` natively. Mitigation: add a deterministic serializer helper in `export.py` and keep exact `Decimal` arithmetic inside DuckDB and reconciliation checks.
- **Apache XTable JVM dependency vs. Tier 1 zero-JVM rule:** Official Apache XTable CLI runs on the JVM, which is optional in Tier 1. Mitigation: `lakehouse.py` supports invoking the XTable CLI when present (and in Tier 2) while providing a zero-JVM Iceberg metadata export path for offline Tier 1 verification so CI never requires a JVM.
- **`dlt` local state directory cleanliness:** `dlt` creates pipeline state files by default in user home directories. Mitigation: pin `dlt` `pipelines_dir` explicitly inside the run's temporary/data directory so tests remain hermetic and gitignored.
