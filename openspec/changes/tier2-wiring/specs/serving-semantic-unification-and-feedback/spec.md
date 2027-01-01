## MODIFIED Requirements

### Requirement: Right-sized Tier 2 BI serving and observability profiles
The system SHALL let `Apache Superset` (`Apache-2.0`) in Tier 2 `--profile lakehouse` query the exported Gold data, SHALL run only services that the application uses during a normal pipeline run or request, and SHALL retain `PySpark` as opt-in `pytest -m spark`.

#### Scenario: Superset queries exported Gold data
- **WHEN** the pipeline has exported Gold data and a user opens the preconfigured database connection in `Apache Superset`
- **THEN** a query returns the same project count and exact contract cost total as the dbt Gold mart

#### Scenario: Every running service is used by the application
- **WHEN** the stack check runs the pipeline and calls the API in a fresh stack
- **THEN** it finds the review in PostgreSQL, the build's lineage in `Marquez`, the feature snapshot run in `MLflow`, the API target in `Prometheus`, and the exported totals in `Apache Superset`, without the check writing to those services directly

#### Scenario: Tier 2 compose configuration validates cleanly without unwired services
- **WHEN** both Compose profiles are validated, and offline CI runs without a Docker daemon
- **THEN** only services the application uses are listed, and the default tests pass
