## ADDED Requirements

### Requirement: Full pipeline runs inside the container
The system SHALL run the complete pipeline from the Dagster container, using only files in the image and the mounted data folder: ingestion, warehouse build, dbt models and tests, Delta and Iceberg export, BI export, and feature snapshot.

#### Scenario: Container build from real fixture rows
- **WHEN** raw files made from real fixture rows are placed in an empty data folder and all unpartitioned assets are materialized in the Dagster container
- **THEN** every asset succeeds, and the Gold contract cost total equals the source total with `0.00` PHP drift

#### Scenario: Rerun gives the same result
- **WHEN** the same assets are materialized again with unchanged raw files
- **THEN** row counts and totals do not change

#### Scenario: Optional services are down
- **WHEN** lineage and experiment tracking are configured but cannot be reached
- **THEN** the build succeeds, and the log has a warning that names each unreachable service without credentials
