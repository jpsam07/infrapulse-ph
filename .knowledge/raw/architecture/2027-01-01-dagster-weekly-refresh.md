# Dagster weekly refresh receipt (2027-01-01)

> Source: `tests/test_dagster_refresh.py` on Dagster 1.13.35, and `tool/check_stack.sh` in a temporary 6 GiB Colima VM, arm64
> Collected: 2027-01-01
> Published: 2027-01-01

- 8 tests with the real Dagster package passed. Changed sources run all six pipeline steps. Unchanged sources record a no-op and run none of them, and the job still succeeds. A failed build is tried again with unchanged sources. `medallion_pipeline_job` downloads nothing.
- `tool/check_stack.sh` PASSED in 3 minutes 37 seconds, with images built from scratch. The schedule was listed as stopped by default, and as running in a new container with `INFRAPULSE_REFRESH_SCHEDULE=on`.
- An asset that is declared with `output_required=False` and yields nothing makes Dagster skip every later step.
- The Tier 1 environment does not include Dagster, so those 8 tests are skipped there. CI has a step that installs it and runs them.

Not run: a scheduled start on a Monday, and a live download inside the container.
