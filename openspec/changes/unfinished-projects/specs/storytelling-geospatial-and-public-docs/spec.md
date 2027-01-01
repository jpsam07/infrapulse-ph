## ADDED Requirements

### Requirement: Unfinished contracts view
The site SHALL show flood-control contracts that are not completed, by status and region, with the source name and its reference date. It SHALL state beside the past-due count that extensions and suspensions are not in the source, and SHALL NOT call these contracts late.

#### Scenario: Reading the past-due count
- **WHEN** a visitor opens the view
- **THEN** the count of ongoing contracts past their original due date, the reference date, and the limits are visible without opening anything else

#### Scenario: Separate from the ledger
- **WHEN** a visitor compares the view with the ledger pages
- **THEN** no page shows a total that combines both sources, and the published late rate is unchanged

#### Scenario: Loading
- **WHEN** a visitor opens the site on another view
- **THEN** the file of unfinished contracts is not requested

#### Scenario: File missing
- **WHEN** that file cannot be loaded
- **THEN** the view says so, and every other view works

#### Scenario: Accessibility
- **WHEN** the view is checked in light and dark themes on desktop and mobile
- **THEN** it has no WCAG 2.2 AA violations
