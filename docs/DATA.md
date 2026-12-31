# Public datasets and provenance: InfraPulse PH

InfraPulse PH uses real, publicly licensed Philippine open datasets only. Zero synthetic records are used in core warehouse or evaluation artifacts. For a plain-English explanation of what these datasets mean and how one real contract moves through them, see [docs/GETTING-STARTED.md](GETTING-STARTED.md).

## Dataset inventory

| Dataset | Local raw file | Upstream source | License | Milestone 1 verified count |
|---|---|---|---|---|
| DPWH Flood-Control Projects | `data/raw/bettergov_flood_control.csv` | BetterGov.PH (`bettergovph/bettergov`, sourced from public DPWH / `sumbongsapangulo.ph`) | MIT | 9,855 projects (2018 to 2025) |
| PSA PSGC Regions | `data/raw/psgc_regions.json` | PSA PSGC Open API (`psgc.gitlab.io/api/regions/`) | Public Government Classification | 17 regions |
| PSA PSGC Provinces | `data/raw/psgc_provinces.json` | PSA PSGC Open API (`psgc.gitlab.io/api/provinces/`) | Public Government Classification | 81 provinces |
| Historical Daily Rainfall | `data/raw/open_meteo_daily.json` | Open-Meteo Historical Archive (`archive-api.open-meteo.com/v1/archive`) | CC BY 4.0 | 11,688 daily rows (2021-01-01 to 2024-12-31, 8 regional hubs) |

## Provenance verification

`uv run infrapulse fetch` writes `data/raw/manifest.json` containing the UTC fetch timestamp, source URL, license string, 64-character SHA-256 hex digest, byte count, and record count for each dataset. `src/infrapulse/contracts.py` validates this manifest with Pydantic v2 (`ProvenanceManifest`).

## Observed real-world data defects

The live Milestone 1 snapshot contains genuine public-sector data quality issues that motivate the DQ gate and Phase 4 AI taxonomy:

- **Mixed date encodings:** Each date column uses a different format: `StartDate` is `MM/DD/YYYY`, `CompletionDateOriginal` is Unix epoch milliseconds, and `CompletionDateActual` is `YYYY-MM-DD`.
- **Cost exceeds ABC (`WARN`):** 770 projects report `ContractCost > ABC`.
- **Missing municipality (`INFO`):** 666 projects contain blank or `N/A` municipality fields.
- **PSGC region/province mismatch (`WARN`):** 60 projects report a region that conflicts with the official PSA PSGC region of their reported province (for example, Region IV-B paired with Isabela or Rizal).
- **Generic work-type skew:** 6,352 of 9,855 projects (64.45%) carry the single catch-all label `Construction of Flood Mitigation Structure`.

## Star schema and governance model

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/medallion-star-schema-dark.svg">
  <img src="assets/diagrams/medallion-star-schema-light.svg" alt="Entity-relationship diagram of DuckDB dimensions dim_location_psgc, dim_contractor, and dim_date joined to fact_flood_projects and fact_weather_daily alongside meta_dq_runs, quarantine, and human_review_queue.">
</picture>

For an interactive table-and-key explorer, open [warehouse-erd.html](../web/public/diagrams/warehouse-erd.html). Column-level types and nullability rules live in [docs/DATA_DICTIONARY.md](DATA_DICTIONARY.md).

## Offline CI fixture policy

Full raw downloads (`data/raw/*`), DuckDB binaries (`data/warehouse/*.duckdb`), and BI exports (`data/exports/*`) stay gitignored. Automated tests use compact real-row fixtures under `tests/` so linting, typechecking, unit tests, dbt tests, and AI evaluation run 100% offline with zero network calls or API keys.
