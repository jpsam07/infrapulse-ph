## ADDED Requirements

### Requirement: Versioned PostgreSQL schema on start
The system SHALL create and upgrade the Tier 2 PostgreSQL schema through recorded migrations before the API accepts requests, and SHALL adopt databases created by earlier versions without losing rows.

#### Scenario: Empty database
- **WHEN** the API starts with an empty PostgreSQL database
- **THEN** all tables, indexes, and the vector column exist, and the applied migration is recorded

#### Scenario: Database from an earlier version
- **WHEN** the API starts with a database that has review rows but no migration record and no vector column
- **THEN** the rows are unchanged, the vector column and index exist, and the applied migration is recorded

#### Scenario: Migration failure
- **WHEN** a migration fails
- **THEN** the API does not start, and the container reports an unhealthy or exited state

### Requirement: Container runs reach experiment tracking
The system SHALL record feature snapshot runs from the Tier 2 pipeline in the `MLflow` service.

#### Scenario: Feature snapshot logged by the pipeline
- **WHEN** the Tier 2 pipeline exports a feature snapshot while `MLflow` is running
- **THEN** `MLflow` lists a finished run that carries the snapshot's Delta table version
