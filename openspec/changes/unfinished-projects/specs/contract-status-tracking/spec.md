## ADDED Requirements

### Requirement: Pinned status source
The system SHALL download the status source only at the revision named in its data contract, SHALL accept it only if its SHA-256 matches, and SHALL NOT contact the DPWH portal or its API.

#### Scenario: File already present
- **WHEN** `data/raw` already holds a file with the pinned SHA-256
- **THEN** the download sends no request for it

#### Scenario: Wrong content
- **WHEN** the downloaded file has a different SHA-256
- **THEN** the download fails, names the source, and leaves every existing raw file unchanged

#### Scenario: Newer revision exists
- **WHEN** the publisher's newest revision differs from the pinned one
- **THEN** the refresh records that revision and succeeds without loading it

#### Scenario: Revision check is unavailable
- **WHEN** the publisher's API does not answer
- **THEN** the refresh continues and records that the check did not run

### Requirement: Flood-control contracts in every status
The system SHALL select contracts whose `infraType` is `Flood Control and Drainage` and SHALL store them apart from ledger projects.

#### Scenario: Relabeled category
- **WHEN** a contract has the category `GAA 2025 SSP` and the `infraType` `Flood Control and Drainage`
- **THEN** it is included

#### Scenario: Ledger totals
- **WHEN** the status source is loaded
- **THEN** every ledger total, the late rate, and the exported ledger files are the same as in a build without it

### Requirement: Status contract quality rules
The system SHALL quarantine status rows with a missing or repeated contract ID, an unknown status, progress outside 0 to 100, contradicting dates, or an ongoing status without a contract cost or expiry date. It SHALL keep and flag contracts whose records disagree.

#### Scenario: Unknown status
- **WHEN** a row has a status that the data contract does not list
- **THEN** the row is quarantined with that rule, and it is not counted

#### Scenario: Terminated without a cost
- **WHEN** a terminated contract has no contract cost
- **THEN** it is counted, and its cost is shown as unknown instead of zero

#### Scenario: Sources disagree
- **WHEN** a contract is completed in the ledger and ongoing in the status source
- **THEN** it is kept in both, and flagged

### Requirement: Past the original due date
The system SHALL mark an ongoing contract as past its original due date when its expiry date is earlier than the reference date in the data contract, and SHALL count contracts at 100% progress separately.

#### Scenario: Past due and unfinished
- **WHEN** the reference date is 2025-10-27 and an ongoing contract at 72% progress expired on 2019-01-09
- **THEN** it counts as past its original due date

#### Scenario: Reported as fully done
- **WHEN** such a contract reports 100% progress
- **THEN** it is counted in its own group

#### Scenario: The calendar moves on
- **WHEN** the same pinned file is built on a later day
- **THEN** every count is the same

### Requirement: Due date meaning check
The system SHALL compare expiry dates with the ledger's original due dates for contracts in both sources, and SHALL publish nothing when fewer than 99% agree.

#### Scenario: Dates agree
- **WHEN** at least 99% of shared contracts expire one day after the ledger's original due date
- **THEN** the build continues and records the share

#### Scenario: Field changes its meaning
- **WHEN** a new revision moves expiry dates so that fewer than 99% agree
- **THEN** the build fails, and Silver and Gold are unchanged for both sources
