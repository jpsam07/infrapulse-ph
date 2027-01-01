## ADDED Requirements

### Requirement: All-or-nothing source download
The system SHALL download every source to a temporary location and SHALL replace the current raw files and manifest only after all sources arrive, parse, and meet the data contract.

#### Scenario: One source fails
- **WHEN** the CSV downloads but a later source still fails after all retries
- **THEN** the command exits with an error that names the source, and every existing raw file and the manifest are unchanged

#### Scenario: A source returns an error page with a success status
- **WHEN** a JSON source returns HTML with HTTP 200
- **THEN** the download fails and the existing files are unchanged

### Requirement: Source comparison and no-op runs
The system SHALL record a source version when the publisher offers one, SHALL decide whether a source changed by its SHA-256 hash, and SHALL record a no-op run when no source changed.

#### Scenario: Nothing changed
- **WHEN** a scheduled run finds the same source hashes and code commit as the published site
- **THEN** it runs no warehouse, dbt, or web build, and the site shows a new check date with the same publish date and totals

#### Scenario: A source changed within limits
- **WHEN** at least one hash differs and every plausibility check passes
- **THEN** the full build, browser tests, and deployment run, and the run is recorded as published

#### Scenario: Code changed but sources did not
- **WHEN** the source hashes match but the published commit differs
- **THEN** the full build runs

#### Scenario: The previous site artifact is missing
- **WHEN** nothing changed but the previous artifact has expired or does not match the live site
- **THEN** the full build runs

#### Scenario: The source version is unavailable
- **WHEN** the publisher's version service does not answer
- **THEN** the download continues, the manifest records no version, and hashes still decide the outcome

### Requirement: Plausibility gate
The system SHALL compare new source files with the last published data before using them, with limits stored in the data contract, and SHALL stop when a limit is exceeded.

#### Scenario: Truncated source
- **WHEN** the new CSV has valid columns but more than 5% fewer projects than the published data
- **THEN** the refresh fails, reports the old and new values and the file's SHA-256, and the published site is unchanged

#### Scenario: Older source
- **WHEN** the newest edit date in the new CSV is earlier than the published one
- **THEN** the refresh fails

#### Scenario: A person accepts a change
- **WHEN** the refresh is started with the SHA-256 of a reviewed file and the downloaded file has that hash
- **THEN** the refresh continues, and the run record says that the change was accepted

#### Scenario: The accepted hash does not match
- **WHEN** the given SHA-256 differs from the downloaded file
- **THEN** the plausibility limits still apply

#### Scenario: Previous state cannot be read
- **WHEN** a scheduled run cannot read the published state after all retries
- **THEN** it fails without deploying

### Requirement: One issue for each refresh outage
The system SHALL keep at most one open GitHub issue about failed refreshes, and only the reporting job SHALL have permission to write issues.

#### Scenario: First failure
- **WHEN** any step of a scheduled or manual refresh fails and no refresh issue is open
- **THEN** one labeled issue opens with the failed step and a link to the run

#### Scenario: Repeated failure
- **WHEN** another refresh fails while that issue is open
- **THEN** the issue gets a comment, and no second issue opens

#### Scenario: Recovery
- **WHEN** a refresh succeeds while that issue is open
- **THEN** the issue gets a comment with a link to the run and closes

### Requirement: Idempotent reruns
The system SHALL give the same tables and totals when the same raw files are built again in the same database.

#### Scenario: Same files built twice
- **WHEN** unchanged raw files are built twice without an explicit batch ID
- **THEN** the row counts of Bronze, quarantine, findings, snapshots, Silver, and Gold are the same after both builds

#### Scenario: Source changes and then changes back
- **WHEN** three downloads contain version A, then B, then A again
- **THEN** project history keeps all three periods in order
