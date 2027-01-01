## 1. Prepare

- [ ] 1.1 Update this branch after pull requests 12, 14, and 13 merge, and verify `make verify` passes
- [ ] 1.2 Write ADR-0019 (remove SeaweedFS, OpenTofu, and OPA), mark the affected parts of ADR-0008, ADR-0012, and ADR-0013, and verify `tool/check_docs.sh` passes

## 2. Build the warehouse in the container

- [ ] 2.1 Extend `tool/check_stack.sh` to place real fixture rows in the throwaway data volume and materialize the assets in Dagster, and verify it fails because `contracts/` is missing
- [ ] 2.2 Copy `contracts/` and the Alembic files into the image, and verify the existing assets succeed in the container
- [ ] 2.3 Add the `bi_exports` and `feature_snapshot` assets, and verify the offline graph tests and the container build pass
- [ ] 2.4 Materialize twice, and verify counts and totals are unchanged
- [ ] 2.5 Measure peak Dagster memory with the full dataset, set the limit from it, and record the number in the wiki

## 3. Connect the remaining services

- [ ] 3.1 Set `MLFLOW_TRACKING_URI` for `api` and `dagster`, and verify the pipeline's run appears in `MLflow` with its Delta version
- [ ] 3.2 Verify the build's lineage appears in `Marquez` without the check sending its own event
- [ ] 3.3 Log a warning when `MLflow` or `Marquez` is configured but unreachable, and verify with tests that the build continues and no credentials are logged
- [ ] 3.4 Add `infra/superset/Dockerfile` and the preconfigured connection, and verify a query through Superset returns the Gold count and total

## 4. Version the PostgreSQL schema

- [ ] 4.1 Add a check that starts from a database made by the current code, with review rows and no vector column, and verify it fails before the change
- [ ] 4.2 Run Alembic before the API starts, including the adoption step, and verify both the empty and existing database scenarios
- [ ] 4.3 Remove table creation from the PostgreSQL stores, and verify a test that compares the migration schema with the SQLAlchemy models

## 5. Remove unused services

- [ ] 5.1 Remove SeaweedFS, OPA, `infra/opentofu/`, and `policies/opa/` from Compose, CI, tests, and exported metadata, and verify no reference remains outside ADRs, the changelog, archived specs, and raw evidence
- [ ] 5.2 Update the diagrams that show the removed tools, and verify light and dark versions render

## 6. Run on Linux

- [ ] 6.1 Run `api` and `dagster` as the host user on Linux, and verify in CI that both write to a mounted folder and the host user owns the files

## 7. Finish

- [ ] 7.1 Update the runbook, architecture, tradeoffs, glossary, changelog, tracks, and wiki, and verify the docs and evidence checks pass
- [ ] 7.2 Run `make verify` and `tool/check_stack.sh`, and verify both pass locally and in CI
