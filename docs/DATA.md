# Public datasets and provenance: InfraPulse PH

InfraPulse PH uses real, publicly licensed Philippine open datasets only. Zero synthetic records are used in core warehouse or evaluation artifacts. For a plain-English explanation of what these datasets mean and how one real contract moves through them, see [docs/GETTING-STARTED.md](GETTING-STARTED.md).

## Dataset inventory

| Dataset | Local raw file | Upstream source | License | Milestone 1 verified count |
|---|---|---|---|---|
| DPWH Flood-Control Projects | `data/raw/bettergov_flood_control.csv` | BetterGov.PH (`bettergovph/bettergov`, sourced from public DPWH / `sumbongsapangulo.ph`) | MIT | 9,855 projects under 9,698 contracts, completed 2022-07-01 to 2025-05-30, last edited 2025-08-04 |
| DPWH contracts in every status | `data/raw/dpwh_transparency_details.parquet` | `bettergovph/dpwh-transparency-data` on Hugging Face, pinned revision `648ea96a` | CC0-1.0 | 35,747 flood-control contracts out of 248,421, as of 2025-10-27 |
| PSA PSGC Regions | `data/raw/psgc_regions.json` | PSA PSGC Open API (`psgc.gitlab.io/api/regions/`) | Public Government Classification | 17 regions |
| PSA PSGC Provinces | `data/raw/psgc_provinces.json` | PSA PSGC Open API (`psgc.gitlab.io/api/provinces/`) | Public Government Classification | 81 provinces |
| Historical Daily Rainfall | `data/raw/open_meteo_daily.json` | Open-Meteo Historical Archive (`archive-api.open-meteo.com/v1/archive`) | CC BY 4.0 | 11,688 daily rows (2021-01-01 to 2024-12-31, 8 regional hubs) |

The web map also uses region boundaries from [geoBoundaries](https://www.geoboundaries.org/) PHL ADM1 (NAMRIA, PSA, and OCHA, 2020, CC BY 3.0 IGO). `tool/build_region_boundaries.py` simplifies them into `web/public/geo/ph_regions.geojson`.

**What the ledger file leaves out:** It lists only projects completed inside that window. Unfinished, stalled, and terminated projects are absent, and older projects appear only if they finished after July 2022 ([ADR-0017](adr/0017-completion-window-and-project-grain.md)).

**What the status file adds and leaves out:** It lists contracts in every status, and the site uses it only for the Unfinished view. Every ongoing contract has an expiry date, which is the ledger's original due date plus one day. Extensions, suspensions, and payments are not recorded, and its flood-control records stopped changing in late 2025 ([ADR-0020](adr/0020-compare-ongoing-contracts-with-their-original-due-date.md)). Its publisher collected it from the DPWH transparency portal with a scraper that varied its browser fingerprint. This project downloads only the published file.

The two sources do not fully agree. The status file lists 1,480 flood-control contracts, worth PHP 113.00B, as completed inside the ledger's window that the ledger does not have. The cause is unknown.

## Provenance verification

`uv run infrapulse fetch` writes `data/raw/manifest.json` containing the UTC fetch timestamp, source URL, license string, 64-character SHA-256 hex digest, byte count, and record count for each dataset. For the DPWH file it also records the source commit, the total contract cost, and the newest edit date. `src/infrapulse/contracts.py` validates this manifest with Pydantic v2 (`ProvenanceManifest`).

## How a download is checked

`infrapulse fetch` replaces the files in `data/raw` only when every source passed every check. Otherwise it changes nothing and names the source that failed.

| Check | What stops the download |
|---|---|
| Arrival | An error that remains after the retries, or a server that asks for a wait of more than 120 seconds |
| Content | Missing columns or rows, an error page instead of data, or a rainfall day that is missing, empty, or wrongly dated |
| Pinned file | The status file has another SHA-256 than the one in `contracts/dpwh_contract_status.odcs.yaml`. It is downloaded only when a build needs it and `data/raw` does not hold it |
| Plausibility, compared with the last published data | More than 5% more or fewer projects, more than 10% more or less total cost, fewer regions, provinces, or rainfall records, or an older newest edit date |

The plausibility limits are in `contracts/bettergov_flood_control.odcs.yaml`. They are starting values, because the source has not changed since monitoring began. The [runbook](RUNBOOK.md#accept-a-large-source-change) explains how to accept a real change.

`data/raw/refresh.json` records up to 52 runs, with the last check and the last publish. The site shows both dates.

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
