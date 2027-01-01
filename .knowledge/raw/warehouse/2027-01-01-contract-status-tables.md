# Contract status tables receipt (2027-01-01)

> Source: `tests/test_contract_status.py`, and a full build with `--enforce-sla` and dbt on the pinned file in a temporary DuckDB file
> Collected: 2027-01-01
> Published: 2027-01-01

## Full build

| Status | Contracts | Contract cost | Cost unknown | Past the original due date | Of these, below 100% progress | At 100% progress |
|---|---|---|---|---|---|---|
| Completed | 27,939 | PHP 1,188.45B | 0 | 0 | 0 | 0 |
| On-Going | 6,723 | PHP 522.42B | 0 | 4,090 | 3,127 (PHP 224.24B) | 963 |
| For Procurement | 829 | none | 829 | 0 | 0 | 0 |
| Terminated | 136 | PHP 1.98B | 65 | 0 | 0 | 0 |
| Not Yet Started | 118 | PHP 7.59B | 0 | 0 | 0 | 0 |

- 35,747 flood-control rows, 35,745 in Silver, and 2 quarantined: `16DC0070` and `18PI0058`, with contradicting dates.
- The due-date check passed for 9,679 of 9,693 shared contracts. The limit is 99%.
- 3 ongoing contracts are completed in the ledger: `24GH0019`, `24GH0043`, and `24GH0077`.
- `dbt build` passed 75 of 75.
- The pipeline took 30 seconds. The database grew from 21 MB to 34 MB.

## Ledger unchanged

Two full builds, with and without the status file, gave identical `summary`, `projects`, `dq`, `eda`, `stats`, `ml_risk`, `search_eval`, and `lineage` exports, apart from times and the list of sources.

## Not run

The container check, the browser tests, and CI.
