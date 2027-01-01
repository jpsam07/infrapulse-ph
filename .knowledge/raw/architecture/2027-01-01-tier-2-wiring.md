# Tier 2 wiring receipt (2027-01-01)

> Source: local runs in a temporary 6 GiB Colima VM, arm64
> Collected: 2027-01-01
> Published: 2027-01-01

`bash tool/check_stack.sh` PASSED in under two minutes with images cached. It proved, in a fresh stack:

| Service | Evidence |
|---|---|
| PostgreSQL | A review made before migrations survived, the migration was recorded, and the vector index exists |
| Dagster | `medallion_pipeline_job` ran twice. Gold stayed at 5 projects and PHP 255681599.40 |
| Marquez | A completed lineage run for the warehouse build |
| MLflow | 2 finished runs, each with a Delta table version |
| Superset | The same count and total through the `InfraPulse Gold` connection |
| API and Prometheus | Gold reads, 401 without a key, a review stored in PostgreSQL, and a scrape target |

Problems found on the way:

- Dagster never loaded its assets. A type annotation on a locally imported module raised `DagsterInvalidDefinitionError`, while `/server_info` stayed healthy.
- The Dagster container used 754 MB when idle, so a job was killed at the 768 MB limit (exit 137).

Full dataset (9,855 projects) in the Dagster container: all steps succeeded in under 30 seconds, with a peak of 1,365 MB.

An image run as user 4242 with no account built the warehouse and passed 61 dbt checks. The mounted-folder test runs only on Linux, in CI.
