# Product Overview: InfraPulse PH

InfraPulse PH is a 100% original data engineering, data quality, and evaluated applied-AI platform built on real, publicly licensed Philippine open datasets.

## Problem

Public Philippine flood-control infrastructure records contain real-world data issues: mixed date formats (Unix epoch milliseconds, `MM/DD/YYYY`, and `YYYY-MM-DD`), spelling errors in project titles, missing municipalities (`N/A`), and geographic mismatches where a project's province conflicts with its assigned region. Analysts and engineers need a reproducible warehouse that isolates bad records, standardizes locations against official PSA PSGC codes, joins historical rainfall data, and evaluates AI-assisted project classification with human review.

## Real Public Data Sources

1. **BetterGov.PH Flood Control Projects CSV** (`bettergovph/bettergov`, MIT License; sourced from public DPWH / `sumbongsapangulo.ph` records)
2. **PSA PSGC Open API** (`psgc.gitlab.io/api`, Philippine Standard Geographic Code regions and provinces)
3. **Open-Meteo Historical Weather Archive API** (`archive-api.open-meteo.com`, CC BY 4.0, daily precipitation and temperature)
