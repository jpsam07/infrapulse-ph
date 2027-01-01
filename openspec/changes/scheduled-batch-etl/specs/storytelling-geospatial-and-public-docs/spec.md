## ADDED Requirements

### Requirement: Visible data age
The site SHALL show when the publisher last edited the source, when the project last checked it, and when the site last published new data. It SHALL warn the visitor when the last check is more than 14 days old.

#### Scenario: Recent check
- **WHEN** a visitor opens the site 3 days after the last check
- **THEN** the three dates are visible and labeled, and there is no warning

#### Scenario: Checks have stopped
- **WHEN** a visitor opens the site 15 days after the last check
- **THEN** a warning says that the data may be out of date, and it passes the WCAG 2.2 AA checks in light and dark themes

#### Scenario: Run record is missing
- **WHEN** `data/refresh.json` cannot be loaded
- **THEN** the rest of the site works, and the check date is shown as unknown

### Requirement: Totals come from published data
Pages, chart labels, and the notebook SHALL read totals that depend on the source from the published data files, and browser tests SHALL read their expected values from the same files. A named example that is not recalculated SHALL show the date of its source data.

#### Scenario: Source totals change
- **WHEN** the site is built from a subset of real source rows with different totals
- **THEN** the unmodified browser tests pass, and no page shows a total from the full dataset as current

#### Scenario: Display error
- **WHEN** a page shows a project count that differs from `data/summary.json`
- **THEN** a browser test fails
