# ADR-0017: State the completion window and count rows as projects

- **Status:** Accepted
- **Date:** 2027-01-01

## Context

Two descriptions of the source were wrong.

1. The site said 2018 to 2020 and 2025 had "partial public reporting". In fact every one of the 9,855 rows was completed from `2022-07-01` to `2025-05-30`. The Philippine Center for Investigative Journalism [describes the same period](https://pcij.org/2025/08/31/5-reveals-from-the-flood-control-data/). Older projects appear only if they finished after the window opened. Unfinished projects never appear.
2. Rows were called contracts. One row is one project, and the 9,855 rows carry 9,698 distinct ContractIDs.

The window also biases lateness. Of the 135 projects due before it opened, 127 finished more than 30 days late, because finishing late is how they got in.

## Decision

- `eda.py` computes the window from the data, and every surface that shows yearly totals or lateness states it.
- Row counts are called projects. "Contracts" is used only for distinct ContractIDs.
- The headline stays at 911 projects more than 30 days late (`9.25%`), shown next to the rate without those 135 projects (`8.07%`).
- The site shows when the publisher last edited the rows (`2025-08-04`), not when the site was exported.

## Considered options

- **Drop the 135 projects:** Rejected because they are real public spending and belong in the totals.
- **Retrain the delay model without them:** Not done here. A one-time check gave PR-AUC `0.1806` instead of `0.2083`, still above its baseline (`0.0826`). [METHODOLOGY.md](../METHODOLOGY.md) reports it.

## Consequences

The project cannot say how many projects are unfinished or what the true late rate is. That needs a source that includes ongoing and terminated projects.

**Update, 2027-01-01:** [ADR-0020](0020-compare-ongoing-contracts-with-their-original-due-date.md) adds such a source and counts unfinished contracts. It does not change the ledger. The true late rate is still unknown, because that source does not record extensions.
