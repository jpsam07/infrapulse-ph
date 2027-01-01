# ADR-0020: Compare ongoing contracts with their original due date

- **Status:** Accepted
- **Date:** 2027-01-01

## Context

The ledger lists only completed projects ([ADR-0017](0017-completion-window-and-project-grain.md)). A second public source, `bettergovph/dpwh-transparency-data`, lists contracts in every status. Its detailed file has an expiry date for all 6,723 ongoing flood-control contracts.

For contracts in both sources, that date is one day after the ledger's original due date in 9,680 of 9,694 cases. Contracts that finished late almost never have a later expiry date, so it does not include extensions.

The source is a snapshot. Its flood-control records did not change between November 2025 and January 2026, and the newest completion among them is 2025-10-27.

## Decision

- An ongoing contract is **past its original due date** when its expiry date is before `2025-10-27`. This reference date is stored with the pinned revision and changes only with it.
- The project never calls these contracts late or delayed. The count always appears with its date, and with the statement that extensions and suspensions are not in the source.
- Contracts that report 100% progress are counted apart.
- The published late rate covers completed projects only and does not change. No total combines the two sources.
- Each build checks that at least 99% of shared contracts still show the one-day relation. Otherwise it publishes nothing.

## Considered options

- **Publish no comparison:** Safe, but hides that 3,127 ongoing contracts below 100% progress are past the date in their contract.
- **Compare with today's date:** Rejected because the count would grow every day without any new information.
- **Compare with the upload date, January 2026:** Rejected because the source shows no flood-control completion after 2025-10-27, so finished work would be counted as unfinished.

## Consequences

The count can include contracts with an approved extension or suspension. If the publisher documents that expiry dates are revised, or adds extensions, review this decision.
