# Philippine public data sources

> Sources: InfraPulse PH Milestone 1 manifest verification, 2026-12-28
> Raw: [Public dataset schemas and Milestone 1 provenance manifest](../../raw/datasets/2026-12-28-public-dataset-schemas-and-manifest.md)
> Updated: 2026-12-28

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

## See also

- [Milestone 1 DQ baseline](../warehouse/milestone-1-dq-baseline.md)
