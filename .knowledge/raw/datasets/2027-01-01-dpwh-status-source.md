# DPWH status source receipt (2027-01-01)

> Source: DuckDB queries on the published files of `bettergovph/dpwh-transparency-data` (Hugging Face, CC0-1.0), and on a local build of the ledger
> Collected: 2027-01-01
> Published: 2026-01-22

## Revisions

| Revision | Uploaded | Contents |
|---|---|---|
| `dfea2ca396deaf7991934ee98743c03c20642d06` | 2025-11-28 | List file: 247,172 rows, 246,153 contracts |
| `417fc8623366ce7b1ea1412c494b32fdd5460b74` | 2026-01-14 | List file: 248,220 contracts |
| `648ea96af4f7625d606fda0b78803917913a26b7` | 2026-01-22 | Same list file, and `dpwh_transparency_data_all_details.parquet` with 248,421 contracts, 114,819,143 bytes, SHA-256 `953f0bf99d162c062210219cc5f75c22df85049c24c0dae602c1f4dc976a7c97` |

## Flood-control contracts by status

`SELECT status, count(*), sum(budget) FROM details WHERE infraType = 'Flood Control and Drainage' GROUP BY 1`

| Status | Contracts | Contract cost |
|---|---|---|
| Completed | 27,941 | PHP 1,188.46B |
| On-Going | 6,723 | PHP 522.42B |
| For Procurement | 829 | 0 |
| Terminated | 136 | PHP 1.98B, and 0 for 65 of them |
| Not Yet Started | 118 | PHP 7.59B |

## Due dates

- `expiryDate` is filled for 6,723 of 6,723 ongoing contracts.
- Joined to the ledger on ContractID, `expiryDate` is one day after `completion_date_original` for 9,571 of 9,585 contracts with one project, and for 9,680 of 9,694 contracts when any of a contract's projects may match.
- Of 893 single-project contracts that finished more than 30 days late, 2 have a later expiry date than the ledger's original date.
- With `expiryDate < DATE '2025-10-27'`, 4,090 ongoing contracts are past due: 3,127 below 100% progress, worth PHP 224.24B, and 963 at 100%.

## Labels and history

- 1,802 contracts left the flood-control category between the first and the newest revision. `infraType` is still `Flood Control and Drainage` for 1,767 of them.
- `infraType` covers 9,697 of the ledger's 9,698 contracts. The other one is `Roads`.
- 33,868 contracts are in the flood-control category in both revisions. None changed status or progress.
- The newest completion in that category is 2025-10-27.

## Other observations

- `amountPaid` is 0 for every flood-control contract.
- `budget` is within PHP 1 of the ledger's contract cost for 9,632 of 9,698 contracts.
- 3 contracts are completed in the ledger and ongoing here: `24GH0077`, `24GH0019`, and `24GH0043`.
- `18PI0058` expires before it starts, and `16DC0070` is completed before it starts.
- 11,174 contracts were completed from 2022-07-01 to 2025-05-30. 1,480 of them, worth PHP 113.00B, are not in the ledger. The cause is unknown.

## How the publisher collected it

The data card names a scraper that used more than 70 browser TLS fingerprints. `api.transparency.dpwh.gov.ph` answered a plain request with HTTP 403. The project owner approved using the published file on 2027-01-01. This project does not contact the portal.
