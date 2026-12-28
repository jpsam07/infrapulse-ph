# Public dataset schemas and Milestone 1 provenance manifest

> Source: Local verification of `data/raw/manifest.json` and downloaded source files in `/Users/joaquinsamson/Dev/infrapulse-ph`
> Collected: 2026-12-28
> Published: 2026-12-28

## Provenance manifest summary

Fetched at UTC: 2026-12-28T07:33:08.549636+00:00

1. `bettergov_flood_control.csv`
   - URL: https://raw.githubusercontent.com/bettergovph/bettergov/main/src/pages/flood-control-projects/flood-control-projects.csv
   - License: MIT (bettergovph/bettergov; public DPWH / sumbongsapangulo.ph records)
   - SHA-256: `92a448910212d3046b7b810f35c6ade3236710e9570da343ff2003eb299a6d8b`
   - Size: 8,723,420 bytes
   - Records: 9,855

2. `psgc_regions.json`
   - URL: https://psgc.gitlab.io/api/regions/
   - License: Public Government Classification (PSA PSGC via psgc.gitlab.io)
   - SHA-256: `5a7e9191497cdeb936494dc820247f158becfd56049b9509ba7f5360df5bc35a`
   - Size: 2,232 bytes
   - Records: 17

3. `psgc_provinces.json`
   - URL: https://psgc.gitlab.io/api/provinces/
   - License: Public Government Classification (PSA PSGC via psgc.gitlab.io)
   - SHA-256: `8e8edfd4e8ccc12417088ae988a4961f5a64604910ec7a38b159e90f3ebebe11`
   - Size: 10,087 bytes
   - Records: 81

4. `open_meteo_daily.json`
   - URL: https://archive-api.open-meteo.com/v1/archive
   - License: CC BY 4.0 (Open-Meteo)
   - SHA-256: `8d4c26a11ec73bb181f8f28ce7b1cc1e2c30e5f921c5c28d3c5fff8ebb5369db`
   - Size: 2,046,765 bytes
   - Records: 11,688
   - Date range: 2021-01-01 to 2024-12-31
   - Regional hubs: 8 hubs (Manila, Vigan, San Fernando, Calamba, Puerto Princesa, Legazpi, Cebu City, Davao City)

## Observed schemas

### BetterGov DPWH flood-control CSV (35 columns)

`GlobalID`, `InfraYear`, `Region`, `Province`, `Municipality`, `ImplementingOffice`, `ProjectID`, `ProjectDescription`, `ProjectComponentID`, `ProjectComponentDescription`, `Program`, `TypeofWork`, `infra_type`, `Longitude`, `Latitude`, `ContractID`, `ABC`, `ContractCost`, `CompletionDateOriginal`, `CompletionYear`, `Contractor`, `ObjectId`, `CreationDate`, `Creator`, `EditDate`, `Editor`, `FundingYear`, `LegislativeDistrict`, `DistrictEngineeringOffice`, `ABC_String`, `ContractCost_String`, `CompletionDateActual`, `StartDate`, `type`, `slug`

Note: Milestone 1 Bronze ingestion loads 21 of the 35 CSV columns plus `batch_id` and `ingested_at`.

### PSA PSGC regions JSON (5 keys)

`code`, `name`, `regionName`, `islandGroupCode`, `psgc10DigitCode`

### PSA PSGC provinces JSON (5 keys)

`code`, `name`, `regionCode`, `islandGroupCode`, `psgc10DigitCode`

### Open-Meteo daily weather JSON (6 keys)

`region_key`, `hub_city`, `weather_date`, `precipitation_mm`, `rain_mm`, `temp_max_c`
