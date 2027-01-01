## ADDED Requirements

### Requirement: Optional weekly Dagster refresh
The system SHALL provide a weekly `Dagster` schedule that uses the same download, comparison, and plausibility code as the command line and GitHub Actions. The schedule SHALL be off unless the operator enables it in `.env`.

#### Scenario: Default stack
- **WHEN** the stack starts without the setting
- **THEN** the schedule is listed as stopped, and nothing is downloaded

#### Scenario: Enabled schedule survives a new container
- **WHEN** the setting is on and the `Dagster` container is recreated
- **THEN** the schedule is running

#### Scenario: Scheduled run with changed sources
- **WHEN** the scheduled job runs and a source changed within limits
- **THEN** every pipeline asset runs on the new files

#### Scenario: Scheduled run without changes
- **WHEN** the scheduled job runs and no source changed since the last successful build
- **THEN** the job succeeds, records a no-op run, and skips the pipeline assets

#### Scenario: Retry after a failed build
- **WHEN** the files were downloaded but the build then failed, and the scheduled job runs again with unchanged sources
- **THEN** the pipeline assets run
