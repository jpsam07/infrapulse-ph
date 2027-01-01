# 0013: Unify serving on dbt Gold marts, close the HITL Reverse ETL loop, and right-size Tier 2

**Amendment (2027-01-01, [ADR-0019](0019-remove-seaweedfs-opentofu-and-opa.md)):** SeaweedFS and OPA were removed from Tier 2. The rest stands.

InfraPulse PH currently builds 9 governed `dbt` Gold models (`46/46` schema and singular tests, including SCD Type 2 dimensions and cumulative annual contractor awards), yet `src/infrapulse/export.py` and `src/infrapulse/api.py` still query legacy `warehouse.py` views (`v_kpi_*`) and `silver_flood_projects`. That split creates semantic drift risk between dbt outputs and served metrics. At the same time, analyst resolutions saved in `human_review_queue` never flow back into Gold analytics or evaluation datasets, Delta Lake tables lack compaction and snapshot-retention housekeeping, and Tier 2 Docker Compose carries unwired governance containers that add operational noise without an end-to-end consumer.

We will make `dbt` Gold marts and a new curated **One Big Table (OBT)** serving model (`dbt/models/marts/obt_flood_control_serving.sql`) the sole semantic serving source for `export.py`, `api.py`, BI tools, and ML feature reads. We will close the human-in-the-loop feedback cycle through **Reverse ETL**: `infrapulse sync-feedback` will export resolved `human_review_queue` rows from SQLAlchemy OLTP storage into `dbt/models/marts/gold_verified_work_type_overrides.sql` and `eval/feedback_labels.jsonl` without mutating immutable Bronze or Silver records. We will also add `compact_and_vacuum()` Delta Lake housekeeping in `src/infrapulse/lakehouse.py`, standardize four lifecycle timestamps (`event_time`, `ingestion_time`, `process_time`, `processing_time`), and wire `dlt` ingestion into the main pipeline contract. Finally, refining [ADR-0012](0012-openlineage-odcs-unity-catalog-opa-and-opentofu-governance.md), we will right-size Tier 2 Docker Compose so `--profile lakehouse` includes `Apache Superset` connected to Gold marts, `--profile observability` runs only wired `Marquez`, `Prometheus`, and `OPA`, `PySpark` stays opt-in (`pytest -m spark`), and unwired container services such as unwired `Unity Catalog OSS` are removed.

## Considered options

- **Keep querying `warehouse.py` `v_kpi_*` views alongside dbt marts:** Preserves legacy SQL in Python, but forces every metric change to be duplicated in two places and breaks single semantic truth.
- **Update Silver rows directly when a human reviewer resolves a contract:** Avoids creating a Gold override table, but mutates audited Silver history and breaks Bronze-to-Silver reconciliation guarantees from [ADR-0009](0009-decimal-financial-integrity-awap-scd2-and-cumulative-marts.md).
- **Keep every Tier 2 catalog and governance container running regardless of active wiring:** Looks broader on an architecture diagram, but undermines credibility when services sit idle with no live read/write path.

## Consequences

- `export.py`, FastAPI `/api/v1/*`, `Apache Superset`, and downstream ML pipelines read one governed `dbt` semantic layer with exact `DECIMAL(18,2)` parity.
- Human review decisions measurably improve Gold work-type reporting and accumulate into `eval/feedback_labels.jsonl` for future model retraining while preserving immutable Bronze/Silver provenance.
- Tier 1 remains `$0`, zero-daemon, and offline under 20 seconds in CI, while Tier 2 profiles stay lean and 100% exercised end-to-end.
