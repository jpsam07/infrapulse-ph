# Comprehensive Phase 8 statistical EDA audit receipts

> Source: `src/infrapulse/eda.py` (`compute_eda_report`) executed against `data/warehouse/infrapulse.duckdb` (`web/public/data/eda.json`)
> Collected: 2026-12-29
> Published: 2026-12-29

## Inventory, batch lineage, and raw format audit

- Bronze total rows across all runs: `29,565` across `3` historical batches; latest batch `batch-20261228T143344Z` contains `9,855` rows.
- Silver validated rows: `9,855` (`2018` to `2025`, `2,409` unique normalized contractors, PHP `547.60B` total contract spend).
- Quarantine rows on live snapshot: `0`; latest-batch non-blocking `dq_findings` rows: `1,496`.
- Bronze missingness in latest batch (only 2 of 21 raw columns have missing values):
  - `municipality`: `666` (`6.76%`)
  - `completion_date_original_raw`: `4` (`0.04%`)
- Raw date encoding mix in latest batch (`9,855` rows):
  - `start_date_raw`: `9,855` US `MM/DD/YYYY` (`100%`)
  - `completion_date_original_raw`: `9,851` 13-digit Unix epoch milliseconds (`99.96%`), `4` blank
  - `completion_date_actual_raw`: `9,855` ISO `YYYY-MM-DD` (`100%`)

## Contract cost distribution and outlier sensitivity (PHP millions)

- `min`: `1.15`, `Q25`: `24.5`, `median`: `48.99`, `mean`: `55.57`, `SD`: `39.55`, `Q75`: `85.3`, `P90`: `96.5`, `P95`: `113.87`, `max`: `289.5`.
- Robust spread and trimmed estimate: `IQR`: `60.8`, `MAD`: `28.21`, `5% trimmed mean`: `52.56`.
- Bimodal cost histogram buckets (`9,855` contracts, PHP `547.60B`):
  - `< 10M`: `1,304` (`13.23%`, PHP `8.65B`)
  - `10M-25M`: `1,203` (`12.21%`, PHP `23.07B`)
  - `25M-50M`: `3,365` (`34.15%`, PHP `143.76B`)
  - `50M-75M`: `1,089` (`11.05%`, PHP `70.49B`)
  - `75M-100M`: `2,295` (`23.29%`, PHP `211.11B`)
  - `100M-150M`: `433` (`4.39%`, PHP `55.67B`)
  - `150M+`: `166` (`1.68%`, PHP `34.86B`)

## Budget variance vs legal ABC ceiling

- Range: `-97.52%` to `+7.72%`; median `-0.01%`; mean `-2.33%`.
- Exact centavo equality (`contract_cost_php = abc_php`): `1,777` contracts (`18.03%`).
- Over-ABC contracts (`contract_cost_php > abc_php`): `770` total (`7.81%`), broken down into `509` near-zero centavo/rounding overages (where variance rounds to `0.00%`), `145` between `0.005%` and `+1%` (`654` combined in `Over ABC (<= +1%)` worth PHP `39.88B`), and `116` strictly above `+1%` (`1.18%`, PHP `6.07B`).
- Multi-component contracts: `109` ContractIDs span multiple sub-project rows repeating the parent contract ABC. Example `23FA0034` (Albay, Region V) has three sub-rows (`PHP 2.94M`, `PHP 19.30M`, `PHP 96.50M`) that sum to the exact parent ABC of `PHP 118.74M` (`-97.52%` on the smallest sub-row `Rehabilitation of Baybay Seawall, Malinao, Albay`).
- Highest over-ABC examples: `22JA0038` (`+7.72%`, PHP `4.80M` vs `4.46M` ABC, Zamboanga del Sur), `22JA0040` (`+4.48%`, PHP `4.95M` vs `4.74M` ABC), `23I00087` (`+3.26%`, PHP `110.97M` vs `107.47M` ABC, Leyte).

## Schedule variance (actual vs original target completion)

- Dated rows: `9,851`; missing original target date: `4`.
- Outcome split: `5,483` late (`55.66%` of dated rows), `4,182` early (`42.45%`), `186` on time (`0` days).
- Distribution (days): `min = -327`, `Q25 = -32.0`, `median = 1.0`, `mean = -10.3`, `Q75 = 1.0`, `max = 1628`.
- Buckets: `Early (> 30d)`: `2,531` (`25.68%`, PHP `181.12B`); `Early (1-30d)`: `1,651` (`16.75%`, PHP `87.06B`); `On time (0d)`: `186` (`1.89%`, PHP `9.24B`); `Late (1-30d)`: `4,572` (`46.39%`, PHP `233.30B`); `Late (31-180d)`: `620` (`6.29%`, PHP `24.21B`); `Late (> 180d)`: `291` (`2.95%`, PHP `12.44B`); `Missing target date`: `4` (`0.04%`, PHP `0.24B`).
- Longest recorded delays (all 4 started `2018-04-20` in Occidental Mindoro, Region IV-B): `18EB0118` (`+1,628` days, PHP `24.65M`), `18EB0112` (`+1,503` days, PHP `52.44M`), `18EB0114` (`+1,485` days, PHP `92.74M`), `18EB0117` (`+1,479` days, PHP `47.09M`), followed by `21JB0085` (`+1,065` days, Zamboanga del Norte).

## Coverage over time and funding-year alignment

- Year-by-year counts and spend:
  - `2018` (partial): `7` (`0.07%`, PHP `0.73B`)
  - `2019` (partial): `3` (`0.03%`, PHP `0.34B`)
  - `2020` (partial): `36` (`0.37%`, PHP `2.51B`)
  - `2021`: `620` (`6.29%`, PHP `30.45B`)
  - `2022`: `3,334` (`33.83%`, PHP `164.26B`)
  - `2023`: `3,466` (`35.17%`, PHP `203.22B`)
  - `2024`: `2,354` (`23.89%`, PHP `144.65B`)
  - `2025` (partial): `35` (`0.36%`, PHP `1.45B`)
- `9,852` contracts share identical `infra_year` and `funding_year`; only `3` differ.

## Coordinate sanity, joint ventures, local HHI, and PSGC patterns

- Coordinates: `9,855` of `9,855` (`100%`) fall inside the Philippines bounding box (`lat` `5.767601` to `20.455773`, `lon` `117.061736` to `126.569467`), `0` missing, `0` outside. Multiple contracts share exact site reference pins (up to `10` contracts at `9.56847, 123.3206` in Cebu, and `7` each at points in City of Manila, Quezon City, and Pampanga).
- Joint ventures vs solo contractors:
  - Joint ventures: `1,347` contracts (`19.34%` of spend, PHP `105.93B`), median PHP `77.16M`, mean PHP `78.64M`, `8.76%` over ABC.
  - Solo contractors: `8,508` contracts (`80.66%` of spend, PHP `441.68B`), median PHP `48.25M`, mean PHP `51.91M`, `7.66%` over ABC.
- Local province HHI (`>= 20` projects) vs national HHI (`28.99`):
  - Four provinces/cities cross the `2,500` highly concentrated threshold: `MUNTINLUPA CITY` (`3055.6`, `21` projects, PHP `1.13B`, top contractor `52.51%`), `APAYAO` (`2834.0`, `34` projects, PHP `1.95B`, top `50.33%`), `IFUGAO` (`2570.1`, `27` projects, PHP `1.44B`, top `46.86%`), and `LAS PIÑAS CITY` (`2530.8`, `30` projects, PHP `1.17B`, top `46.2%`).
  - Large moderately concentrated provinces (`1,500` to `2,499`) include `ABRA` (`2399.6`, `105` projects, PHP `7.65B`, `12` unique contractors, top `38.5%`) and `BUKIDNON` (`1939.2`, `110` projects, PHP `7.7B`, top `38.89%`).
- PSGC mismatch breakdown (`60` total): `26` involve BARMM provinces reported under `Region IX` (`13`) or `Region X` (`13`); `33` are reported under `Region IV-B` pointing to provinces in other regions (including `Region XIII` `9`, `Region XI` `5`, `Region II` `4`, `Region IV-A` `4`).

## Full-ledger AI triage distribution (`9,855` contracts)

- Generic raw label `Construction of Flood Mitigation Structure`: `6,352` (`64.45%`).
- Full-ledger 6-class counts and spend:
  - `multi_scope_unclear`: `5,781` (`58.66%`, PHP `337.69B`)
  - `floodwall_revetment`: `1,392` (`14.12%`, PHP `83.78B`)
  - `drainage_pumping`: `1,235` (`12.53%`, PHP `35.94B`)
  - `slope_protection`: `925` (`9.39%`, PHP `50.38B`)
  - `dike_levee`: `404` (`4.1%`, PHP `31.71B`)
  - `dredging_desilting`: `118` (`1.2%`, PHP `8.11B`)
- Full-ledger human-review escalation: `6,265` escalated (`63.57%`) vs `3,590` auto-approved (`36.43%`), driven by `low_confidence (< 0.80)` (`5,781`), `cost_exceeds_abc` (`770`), `high_value_contract (>= PHP 100M)` (`599`), and `psgc_region_mismatch` (`60`).
