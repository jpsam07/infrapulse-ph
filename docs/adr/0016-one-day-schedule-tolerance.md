# ADR-0016: Count a one-day schedule variance as on time

- **Status:** Accepted
- **Date:** 2027-01-01

## Context

Schedule variance is the actual completion date minus the original target date. The first release counted any positive value as late and reported `55.66%` of contracts late. Of those `5,483` contracts, `4,269` are exactly `+1` day. Only `186` are `0` and `178` are `-1`, and the spike appears in every infrastructure year. The target date is a Unix timestamp at midnight UTC while the actual date is a calendar string, which suggests a recording or conversion convention. The source does not document either field, so this is an inference.

## Decision

- `0` and `+1` days count as on time. Late means `+2` days or more.
- Headlines use contracts more than `30` days late (`911`, `9.25%`), which does not depend on this rule.
- `schedule_variance_days` keeps the raw value. Every surface that shows lateness states how many contracts sit at `+1`.
- The delay model target (more than `90` days) does not change.

## Consequences

A real one-day delay now counts as on time. If the publisher documents the date fields and `+1` is a true delay, revert this rule.
