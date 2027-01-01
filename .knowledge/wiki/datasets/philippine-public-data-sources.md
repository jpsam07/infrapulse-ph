# Philippine public data sources

> Sources: InfraPulse PH Milestone 1 manifest verification, 2026-12-28; source stability and rate limit checks, 2027-01-01
> Raw: [Public dataset schemas and Milestone 1 provenance manifest](../../raw/datasets/2026-12-28-public-dataset-schemas-and-manifest.md), [Production readiness audit receipt](../../raw/architecture/2027-01-01-production-readiness-audit.md), [Source stability and rate limits receipt](../../raw/datasets/2027-01-01-source-stability-and-rate-limits.md)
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

## Candidate source for unfinished projects

`bettergovph/dpwh-transparency-data` (Hugging Face, CC0) lists 248,220 DPWH contracts in every status. In categories containing "flood" it has 27,534 completed, 5,442 ongoing, 876 for procurement, 131 terminated, and 96 not yet started. All 9,698 ContractIDs in the current ledger are present. It is not ingested yet.

Ongoing contracts carry no overdue completion date, so the source can count unfinished work but not measure how late it is. It was last modified on 2026-01-22.

## See also

- [Milestone 1 DQ baseline](../warehouse/milestone-1-dq-baseline.md)
