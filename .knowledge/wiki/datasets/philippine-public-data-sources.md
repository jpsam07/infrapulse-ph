# Philippine public data sources

> Sources: InfraPulse PH Milestone 1 manifest verification, 2026-12-28; source stability and rate limit checks, 2027-01-01
> Raw: [Public dataset schemas and Milestone 1 provenance manifest](../../raw/datasets/2026-12-28-public-dataset-schemas-and-manifest.md), [Production readiness audit receipt](../../raw/architecture/2027-01-01-production-readiness-audit.md), [Source stability and rate limits receipt](../../raw/datasets/2027-01-01-source-stability-and-rate-limits.md), [DPWH status source receipt](../../raw/datasets/2027-01-01-dpwh-status-source.md), [Contract status tables receipt](../../raw/warehouse/2027-01-01-contract-status-tables.md)
> Updated: 2027-01-01

## Overview

InfraPulse PH ingests three real, publicly licensed data sources into DuckDB with SHA-256 provenance tracking: BetterGov.PH DPWH flood-control projects (MIT), PSA PSGC geographic reference tables, and Open-Meteo historical daily rainfall (CC BY 4.0).

## Verified Milestone 1 snapshot

| Dataset file | License | Records | Bytes | Key schema scope |
|---|---|---|---|---|
| `bettergov_flood_control.csv` | MIT | 9,855 | 8,723,420 | 35 CSV columns (`GlobalID`, `ContractID`, `ABC`, `ContractCost`, `TypeofWork`, dates, coordinates) |
| `psgc_regions.json` | Public Government Classification | 17 | 2,232 | 5 keys (`code`, `name`, `regionName`, `islandGroupCode`, `psgc10DigitCode`) |
| `psgc_provinces.json` | Public Government Classification | 81 | 10,087 | 5 keys (`code`, `name`, `regionCode`, `islandGroupCode`, `psgc10DigitCode`) |
| `open_meteo_daily.json` | CC BY 4.0 | 11,688 | 2,046,765 | 6 keys (`region_key`, `hub_city`, `weather_date`, `precipitation_mm`, `rain_mm`, `temp_max_c`) |

## Coverage notes

- Open-Meteo covers 2021-01-01 to 2024-12-31 across 8 regional hubs (Manila, Vigan, San Fernando, Calamba, Puerto Princesa, Legazpi, Cebu City, Davao City).
- Milestone 1 Bronze ingestion loads 21 of the 35 CSV columns from `bettergov_flood_control.csv` plus `batch_id` and `ingested_at`. Additional raw columns (`ProjectComponentID`, `ProjectComponentDescription`, `Program`, `infra_type`, `CompletionYear`) remain available for Phase 3 contract expansion.

## Stability and rate limits

All four files had identical hashes in the live site's manifest (2026-12-31) and two downloads from another machine (2027-01-01). A changed SHA-256 is therefore a usable sign that a source changed. The newest edit date in the CSV is 2025-08-04.

Open-Meteo's free plan allows 600 calls a minute. One download makes 8 requests that cost about 31 calls each, and a second download soon after the first got HTTP 429.

## Source of unfinished contracts

`bettergovph/dpwh-transparency-data` (Hugging Face, CC0) lists DPWH contracts in every status. The project pins revision `648ea96af4f7625d606fda0b78803917913a26b7` and its SHA-256 in `contracts/dpwh_contract_status.odcs.yaml`. The refresh downloads that file and checks it. `src/infrapulse/contract_status.py` loads it into tables of its own, and the dbt models `fct_contract_status` and `mart_contract_status_summary` serve them. The site shows them in the Unfinished view.

- **Selection:** `infraType` is `Flood Control and Drainage`. The `category` label is not safe, because 1,802 contracts moved to other labels between revisions.
- **Unfinished contracts:** 6,723 ongoing, 829 for procurement, 136 terminated, and 118 not yet started.
- **Due dates:** Every ongoing contract has an expiry date, which is the original due date plus one day. On 2025-10-27, 4,090 were past it. Extensions are not recorded, so the project does not call them late (`ADR-0020`). An earlier version of this article said that lateness could not be measured, because the list file has no such date.
- **Checks on every build:** The build stops if fewer than 99% of shared contracts still show that one-day relation (9,679 of 9,693 did). Quarantined contracts have their own table, so the exported ledger files are identical with and without this source.
- **No history:** None of 33,868 flood-control contracts changed status or progress between the revisions.
- **Gap in the ledger:** 1,480 contracts completed inside the ledger's window, worth PHP 113.00B, are only in this source. The cause is unknown.

## See also

- [Milestone 1 DQ baseline](../warehouse/milestone-1-dq-baseline.md)
