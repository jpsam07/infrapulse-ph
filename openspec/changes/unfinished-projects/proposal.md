## Why

The ledger lists only completed projects, so the site cannot say how many flood-control contracts are unfinished, or how many are past their due date. A second public source lists contracts in every status. It has 7,806 flood-control contracts that are not completed, and 6,723 of them are ongoing, worth PHP 522.42B.

The plan assumed that ongoing contracts have no due dates. That is wrong. The source's detailed file has an expiry date for every ongoing contract, and it matches the ledger's original due date.

## What Changes

- The pipeline downloads `bettergovph/dpwh-transparency-data` (CC0) at one pinned revision and checks it against a known SHA-256.
- Flood-control contracts from that file get their own Bronze, Silver, and Gold tables, with a data contract and quarantine rules.
- Each ongoing contract is compared with its original due date, as of a fixed date that the source supports.
- The build checks the meaning of the due date against the ledger, and stops if the two no longer agree.
- The site gets an "Unfinished" view with counts, contract cost, regions, and a searchable list.
- The weekly refresh reports when the publisher has a newer revision. It does not load it.

Non-goals:

- Changing any published ledger number. The late rate (9.25%, or 8.07% without pre-window projects) covers completed projects only and stays separate.
- Status history. The past revisions cannot support it (see design.md).
- Contacting the DPWH portal or its API.
- Adding completed contracts from the new source to the ledger, predicting delays for ongoing contracts, or retraining the delay model.

## Capabilities

### New Capabilities

- `contract-status-tracking`: load, check, and summarize flood-control contracts in every status.

### Modified Capabilities

- `storytelling-geospatial-and-public-docs`: adds the view of unfinished contracts.

## Impact

- **Tier 1:** a new module for the status source, `fetch.py`, `refresh.py`, `warehouse.py`, `export.py`, a second ODCS contract, new dbt models and tests, `web/src/`, `web/e2e/`, and the Pages workflow.
- **Tier 2:** none beyond the shared download and build. `Dagster` uses the same code.
- **Download:** 115 MB more, once for each pinned revision. Later runs reuse the file.
- **Dependencies:** none added. DuckDB already reads Parquet.
- **Docs:** ADR-0020, ADR-0017's consequences, `PRODUCT.md`, data guide, source mapping, data dictionary, findings, glossary, runbook, changelog, tracks, and wiki.
- **Rollback:** the new tables are separate, so reverting the merge restores the current site.
